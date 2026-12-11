/* ============================================================
   Game Net Panel — Panel Script
   ============================================================
   این فایل مسئول تمام رفتارهای تعاملی پنل است:
   تب‌ها، منوی موبایل، تم روشن/تاریک، اتصال به APIها،
   مودال نشست، مودال ویرایش، آپدیت درآمد و پشتیبانی آفلاین.
   ============================================================ */

(function () {
    'use strict';

    /* ------------------------------------------------------------
       1. ابزارهای کمکی
       ------------------------------------------------------------ */
    const $ = (id) => document.getElementById(id);   // کوتاه‌نویس getElementById

    // خواندن CSRF از متا تگ یا فرم مخفی
    const csrfToken =
        document.querySelector('meta[name="csrf-token"]')?.content ||
        document.querySelector('[name="csrfmiddlewaretoken"]')?.value ||
        '';

    let currentSessionId = null;                     // شناسه نشست باز فعلی
    let toastTimer = null;                           // تایمر پیام شناور

    /* نمایش پیام شناور */
    function toast(message, isError = false) {       // تابع پیام
        const el = $('toast');                       // المان toast
        if (!el) return;                             // اگر نبود، خروج

        el.textContent = message;                    // متن پیام
        el.className = 'toast show' + (isError ? ' err' : '');  // کلاس

        clearTimeout(toastTimer);                    // پاک کردن تایمر قبلی
        toastTimer = setTimeout(() => {              // تایمر جدید
            el.className = 'toast';                  // مخفی کردن
        }, 2800);                                    // بعد از ۲.۸ ثانیه
    }

    /* ------------------------------------------------------------
       1.5. فرمت سه‌رقمی اعداد
       ------------------------------------------------------------ */
    function formatThousands(value) {                // فرمت یک عدد
        const num = Number(String(value).replace(/,/g, ''));  // حذف کاماهای قبلی
        if (isNaN(num)) return value;                // اگر عدد نبود، برگردان
        return num.toLocaleString('en-US');          // 120000 → 120,000
    }

    function formatAllNumbers(root = document) {     // فرمت همه اعداد
        root.querySelectorAll('[data-thousand]').forEach((el) => {  // همه المان‌ها
            el.textContent = formatThousands(el.textContent);  // فرمت
        });
    }

    /* ------------------------------------------------------------
       2. ارسال درخواست POST
       ------------------------------------------------------------ */
    async function post(url, data = {}) {            // تابع POST
        // --- حالت آفلاین ---
        if (!navigator.onLine) {                     // اگر آفلاین
            if ('serviceWorker' in navigator && navigator.serviceWorker.controller) {  // اگر SW فعال
                navigator.serviceWorker.controller.postMessage({  // ارسال به SW
                    type: 'QUEUE_REQUEST',           // نوع پیام
                    url: url,                        // آدرس
                    body: data,                      // بدنه
                    headers: {                       // هدرها
                        'X-CSRFToken': csrfToken,    // توکن
                    },
                });
                toast('📥 آفلاین — درخواست ذخیره شد');  // پیام
                return {ok: true, queued: true}; // پاسخ موفق
            }
            return {ok: false, error: 'اتصال اینترنت برقرار نیست.'};  // خطا
        }

        // --- حالت آنلاین ---
        try {
            const fd = new FormData();               // ساخت FormData
            Object.entries(data).forEach(([key, value]) => {  // برای هر کلید
                if (value !== undefined && value !== null) {  // اگر خالی نبود
                    fd.append(key, value);           // اضافه کن
                }
            });
            fd.append('csrfmiddlewaretoken', csrfToken);  // توکن CSRF

            const res = await fetch(url, {           // درخواست
                method: 'POST',
                body: fd,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                },
                credentials: 'same-origin',          // ارسال کوکی
            });

            return await res.json();                 // پاسخ JSON
        } catch (err) {
            console.error('POST error:', err);       // لاگ خطا
            return {ok: false, error: 'خطا در ارتباط با سرور'};  // پاسخ خطا
        }
    }

    /* ------------------------------------------------------------
       3. منوی کناری موبایل
       ------------------------------------------------------------ */
    const sidebar = $('sidebar');                    // سایدبار
    const overlay = $('sidebarOverlay');             // لایه تیره
    const menuBtn = $('menuToggle');                 // دکمه منو

    function isMobile() {                            // آیا موبایل است؟
        return window.matchMedia('(max-width: 760px)').matches;
    }

    function openSidebar() {                         // باز کردن سایدبار
        if (!isMobile() || !sidebar) return;         // فقط در موبایل
        sidebar.classList.add('mobile-open');        // کلاس باز
        overlay?.classList.add('show');              // لایه تیره
        document.body.classList.add('menu-open');    // قفل اسکرول
        menuBtn?.setAttribute('aria-expanded', 'true');  // وضعیت باز
    }

    function closeSidebar() {                        // بستن سایدبار
        sidebar?.classList.remove('mobile-open');    // حذف کلاس
        overlay?.classList.remove('show');           // حذف لایه
        document.body.classList.remove('menu-open'); // باز کردن اسکرول
        menuBtn?.setAttribute('aria-expanded', 'false');  // وضعیت بسته
    }

    menuBtn?.addEventListener('click', () => {       // کلیک منو
        if (sidebar?.classList.contains('mobile-open')) {  // اگر باز است
            closeSidebar();                          // ببند
        } else {
            openSidebar();                           // باز کن
        }
    });

    overlay?.addEventListener('click', closeSidebar); // کلیک لایه = بستن

    document.addEventListener('keydown', (e) => {    // کلید Escape
        if (e.key === 'Escape') {
            closeSidebar();                          // بستن منو
            closeModal();                            // بستن مودال
        }
    });

    /* ------------------------------------------------------------
       4. تب‌ها (جابه‌جایی بین بخش‌ها)
       ------------------------------------------------------------ */
    const tabTitles = {                              // عنوان هر تب
        dash: 'داشبورد مدیریتی',
        dev: 'مدیریت دستگاه‌ها',
        cat: 'دسته‌بندی‌ها',
        prod: 'کافه و فروشگاه',
        sess: 'مدیریت نشست‌ها',
        hist: 'گزارش مالی',
    };

    function switchTab(tab) {                        // تابع تغییر تب
        document.querySelectorAll('.panel-pane').forEach((pane) => {  // همه پنل‌ها
            pane.classList.toggle('active', pane.id === 'pane-' + tab);  // فعال/غیرفعال
        });

        document.querySelectorAll('.panel-nav__item[data-tab]').forEach((btn) => {  // دکمه‌ها
            btn.classList.toggle('active', btn.dataset.tab === tab);  // فعال/غیرفعال
        });

        const titleEl = $('pageTitle');              // عنوان صفحه
        if (titleEl) {
            titleEl.textContent = tabTitles[tab] || 'پنل مدیریت';  // تنظیم
        }

        closeSidebar();                              // بستن منو در موبایل

        window.scrollTo({top: 0, behavior: 'smooth'});  // اسکرول به بالا
    }

    document.querySelectorAll('.panel-nav__item[data-tab]').forEach((btn) => {  // هر دکمه تب
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));  // کلیک
    });

    window.switchTab = switchTab;                    // در دسترس برای HTML

    /* ------------------------------------------------------------
       5. جستجوی زنده در جدول‌ها
       ------------------------------------------------------------ */
    function filterRows(inputId, containerId) {      // تابع جستجو
        const input = $(inputId);                    // ورودی
        const container = $(containerId);            // ظرف
        if (!input || !container) return;            // اگر نبود، خروج

        const query = input.value.trim().toLowerCase();  // جستجو

        container.querySelectorAll('[data-name]').forEach((row) => {  // هر ردیف
            const name = (row.dataset.name || '').toLowerCase();  // نام
            row.style.display = name.includes(query) ? '' : 'none';  // نمایش/مخفی
        });
    }

    window.filterRows = filterRows;                  // در دسترس برای HTML

    /* ------------------------------------------------------------
       6. مغازه — باز/بسته کردن
       ------------------------------------------------------------ */
    window.toggleShop = async function () {          // تابع تغییر وضعیت
        const result = await post('/panel/api/shop/toggle/');  // درخواست
        if (!result.ok) {
            return toast(result.error || 'عملیات ناموفق بود', true);  // خطا
        }
        toast(result.is_open ? '✅ مغازه باز شد' : '🔒 مغازه بسته شد');  // موفق
        setTimeout(() => location.reload(), 650);    // رفرش بعد از ۰.۶۵ ثانیه
    };

    /* ------------------------------------------------------------
       7. درآمد — صفر کردن
       ------------------------------------------------------------ */
    window.resetIncome = async function () {         // تابع ریست
        if (!confirm('درآمد امروز صفر شود؟')) return;  // تایید

        const result = await post('/panel/api/income/reset/');  // درخواست
        if (!result.ok) {
            return toast(result.error || 'عملیات ناموفق بود', true);  // خطا
        }

        const el = $('todayIncome');                 // المان درآمد
        if (el) el.textContent = '0';                // صفر

        toast('✅ درآمد امروز صفر شد');              // پیام
        setTimeout(() => location.reload(), 650);    // رفرش
    };

    /* ------------------------------------------------------------
       8. دسته‌بندی‌ها
       ------------------------------------------------------------ */

    window.addCategory = async function () {         // افزودن دسته
        const name = $('catName')?.value.trim();     // نام
        if (!name) return toast('نام دسته‌بندی را وارد کنید', true);  // اعتبارسنجی

        const result = await post('/panel/api/category/add/', {name});  // درخواست
        if (!result.ok) {
            return toast(result.error || 'افزودن دسته‌بندی ناموفق بود', true);
        }

        toast('✅ دسته‌بندی اضافه شد');              // پیام
        setTimeout(() => location.reload(), 550);    // رفرش
    };

    window.delCategory = async function (id) {       // حذف دسته
        if (!confirm('این دسته‌بندی حذف شود؟')) return;  // تایید

        const result = await post(`/panel/api/category/${id}/delete/`);  // درخواست
        if (!result.ok) {
            return toast(result.error || 'حذف انجام نشد', true);  // خطا
        }

        toast('✅ دسته‌بندی حذف شد');                 // پیام
        setTimeout(() => location.reload(), 550);    // رفرش
    };

    window.editCategory = function (id, name) {      // باز کردن مودال ویرایش
        const contentEl = $('modalContent');         // محتوای مودال
        const titleEl = $('modalTitle');             // عنوان مودال
        const modal = $('modal');                    // خود مودال

        if (titleEl) titleEl.textContent = 'ویرایش دسته‌بندی';  // عنوان

        if (contentEl) {
            contentEl.innerHTML = `
                <div class="panel-field">
                    <label>نام دسته‌بندی</label>
                    <input id="editCatName" value="${name}">
                </div>
                <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:16px">
                    <button class="btn btn--outline" type="button" onclick="closeModal()">انصراف</button>
                    <button class="btn btn--primary" type="button" onclick="saveEditCategory(${id})">ذخیره</button>
                </div>
            `;
        }

        modal?.classList.add('open');                // باز کردن
        document.body.style.overflow = 'hidden';     // قفل اسکرول
    };

    window.saveEditCategory = async function (id) {  // ذخیره ویرایش
        const name = $('editCatName')?.value.trim(); // نام جدید
        if (!name) return toast('نام دسته‌بندی الزامی است', true);

        const result = await post(`/panel/api/category/${id}/edit/`, {name});  // درخواست
        if (!result.ok) return toast(result.error || 'ویرایش ناموفق بود', true);

        toast('✅ دسته‌بندی ویرایش شد');
        setTimeout(() => location.reload(), 550);
    };

    /* ------------------------------------------------------------
       9. دستگاه‌ها
       ------------------------------------------------------------ */

    window.addDevice = async function () {           // افزودن دستگاه
        const name = $('devName')?.value.trim();     // نام
        const hourly_price = $('devPrice')?.value;   // قیمت
        const category_id = $('devCat')?.value;      // دسته
        const seat_count = $('devSeats')?.value || 1;  // ظرفیت
        const price_base_hours = $('devBaseHours')?.value || 1;  // ساعت پایه جدید
        const price_base_minutes = $('devBaseMinutes')?.value || 0;  // دقیقه پایه جدید

        if (!name) return toast('نام دستگاه را وارد کنید', true);
        if (hourly_price === '' || Number(hourly_price) < 0) {
            return toast('تعرفه معتبر نیست', true);
        }
        if (!Number.isInteger(Number(seat_count)) || Number(seat_count) < 1) {
            return toast('ظرفیت دستگاه باید حداقل یک نفر باشد', true);
        }
        if (Number(price_base_minutes) > 59) {
            return toast('دقیقه پایه باید بین ۰ تا ۵۹ باشد', true);
        }
        if (Number(price_base_hours) * 60 + Number(price_base_minutes) <= 0) {
            return toast('مدت پایه باید بیشتر از صفر باشد', true);
        }

        const result = await post('/panel/api/device/add/', {  // درخواست
            name,
            hourly_price,
            category_id,
            seat_count,
            price_base_hours,                       // فیلد جدید
            price_base_minutes,                     // فیلد جدید
        });

        if (!result.ok) {
            return toast(result.error || 'ثبت دستگاه انجام نشد', true);
        }

        toast('✅ دستگاه ثبت شد');
        setTimeout(() => location.reload(), 550);
    };

    window.delDevice = async function (id) {         // حذف دستگاه
        if (!confirm('دستگاه حذف شود؟')) return;

        const result = await post(`/panel/api/device/${id}/delete/`);
        if (!result.ok) {
            return toast(result.error || 'حذف انجام نشد', true);
        }

        toast('✅ دستگاه حذف شد');
        setTimeout(() => location.reload(), 550);
    };

    /* باز کردن مودال ویرایش دستگاه */
    window.editDevice = function (
        id, name, price, categoryId, seats,
        baseHours, baseMinutes, isActive       // دو پارامتر جدید
    ) {
        const contentEl = $('modalContent');
        const titleEl = $('modalTitle');
        const modal = $('modal');

        if (titleEl) titleEl.textContent = 'ویرایش دستگاه';

        let catOptions = '<option value="">بدون دسته</option>';  // گزینه‌های دسته
        document.querySelectorAll('#devCat option').forEach((opt) => {  // هر گزینه
            if (opt.value) {
                const selected = String(opt.value) === String(categoryId) ? 'selected' : '';
                catOptions += `<option value="${opt.value}" ${selected}>${opt.textContent}</option>`;
            }
        });

        if (contentEl) {
            contentEl.innerHTML = `
                <div class="panel-form-grid" style="grid-template-columns:1fr 1fr">
                    <div class="panel-field">
                        <label>نام دستگاه</label>
                        <input id="editDevName" value="${name}">
                    </div>
                    <div class="panel-field">
                        <label>دسته</label>
                        <select id="editDevCat">${catOptions}</select>
                    </div>
                    <div class="panel-field">
                        <label>قیمت (تومان)</label>
                        <input id="editDevPrice" type="number" min="0" value="${price}">
                    </div>
                    <div class="panel-field">
                        <label>ساعت پایه</label>
                        <input id="editDevBaseHours" type="number" min="0" value="${baseHours}">
                    </div>
                    <div class="panel-field">
                        <label>دقیقه پایه</label>
                        <input id="editDevBaseMinutes" type="number" min="0" max="59" value="${baseMinutes}">
                    </div>
                    <div class="panel-field">
                        <label>ظرفیت</label>
                        <input id="editDevSeats" type="number" min="1" value="${seats}">
                    </div>
                    <div class="panel-field" style="grid-column:1/-1">
                        <label style="display:flex;align-items:center;gap:8px;cursor:pointer">
                            <input id="editDevActive" type="checkbox" ${isActive ? 'checked' : ''}
                                   style="width:auto;min-height:auto">
                            فعال باشد
                        </label>
                    </div>
                </div>
                <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:16px">
                    <button class="btn btn--outline" type="button" onclick="closeModal()">انصراف</button>
                    <button class="btn btn--primary" type="button" onclick="saveEditDevice(${id})">ذخیره</button>
                </div>
            `;
        }

        modal?.classList.add('open');
        document.body.style.overflow = 'hidden';
    };

    /* ذخیره ویرایش دستگاه */
    window.saveEditDevice = async function (id) {
        const name = $('editDevName')?.value.trim();
        const category_id = $('editDevCat')?.value;
        const hourly_price = $('editDevPrice')?.value;
        const seat_count = $('editDevSeats')?.value;
        const price_base_hours = $('editDevBaseHours')?.value;  // جدید
        const price_base_minutes = $('editDevBaseMinutes')?.value;  // جدید
        const is_active = $('editDevActive')?.checked ? '1' : '0';

        if (!name) return toast('نام دستگاه الزامی است', true);
        if (Number(price_base_minutes) > 59) {
            return toast('دقیقه پایه باید بین ۰ تا ۵۹ باشد', true);
        }
        if (Number(price_base_hours) * 60 + Number(price_base_minutes) <= 0) {
            return toast('مدت پایه باید بیشتر از صفر باشد', true);
        }

        const result = await post(`/panel/api/device/${id}/edit/`, {
            name,
            category_id,
            hourly_price,
            seat_count,
            price_base_hours,                       // فیلد جدید
            price_base_minutes,                     // فیلد جدید
            is_active,
        });

        if (!result.ok) return toast(result.error || 'ویرایش ناموفق بود', true);

        toast('✅ دستگاه ویرایش شد');
        setTimeout(() => location.reload(), 550);
    };

    /* ------------------------------------------------------------
       10. محصولات بوفه
       ------------------------------------------------------------ */

    window.addProduct = async function () {          // افزودن محصول
        const name = $('prodName')?.value.trim();
        const product_type = $('prodType')?.value;
        const price = $('prodPrice')?.value;
        const stock = $('prodStock')?.value;

        if (!name) return toast('نام محصول را وارد کنید', true);

        const result = await post('/panel/api/product/add/', {
            name, product_type, price, stock,
        });

        if (!result.ok) {
            return toast(result.error || 'افزودن محصول ناموفق بود', true);
        }

        toast('✅ محصول اضافه شد');
        setTimeout(() => location.reload(), 550);
    };

    window.delProduct = async function (id) {        // حذف محصول
        if (!confirm('محصول حذف شود؟')) return;

        const result = await post(`/panel/api/product/${id}/delete/`);
        if (!result.ok) {
            return toast(result.error || 'حذف انجام نشد', true);
        }

        toast('✅ محصول حذف شد');
        setTimeout(() => location.reload(), 550);
    };

    window.changeStock = async function (id, delta) {  // تغییر موجودی
        const result = await post(`/panel/api/product/${id}/stock/`, {delta});
        if (!result.ok) {
            return toast(result.error || 'تغییر موجودی ناموفق بود', true);
        }

        const stockEl = $('stock-' + id);            // المان موجودی
        if (stockEl) {
            stockEl.textContent = result.stock;      // مقدار جدید
            stockEl.setAttribute('data-thousand', '');  // علامت فرمت
            formatAllNumbers(stockEl.parentElement);  // فرمت مجدد
        }

        toast('✅ موجودی به‌روزرسانی شد');
    };

    window.editProduct = function (id, name, price, stock, type, isActive) {  // ویرایش
        const contentEl = $('modalContent');
        const titleEl = $('modalTitle');
        const modal = $('modal');

        if (titleEl) titleEl.textContent = 'ویرایش محصول';

        if (contentEl) {
            contentEl.innerHTML = `
                <div class="panel-form-grid" style="grid-template-columns:1fr 1fr">
                    <div class="panel-field">
                        <label>نام محصول</label>
                        <input id="editProdName" value="${name}">
                    </div>
                    <div class="panel-field">
                        <label>نوع</label>
                        <select id="editProdType">
                            <option value="cafe" ${type === 'cafe' ? 'selected' : ''}>کافه</option>
                            <option value="grocery" ${type === 'grocery' ? 'selected' : ''}>فروشگاه</option>
                        </select>
                    </div>
                    <div class="panel-field">
                        <label>قیمت (تومان)</label>
                        <input id="editProdPrice" type="number" min="0" value="${price}">
                    </div>
                    <div class="panel-field">
                        <label>موجودی</label>
                        <input id="editProdStock" type="number" min="0" value="${stock}">
                    </div>
                    <div class="panel-field" style="grid-column:1/-1">
                        <label style="display:flex;align-items:center;gap:8px;cursor:pointer">
                            <input id="editProdActive" type="checkbox" ${isActive ? 'checked' : ''}
                                   style="width:auto;min-height:auto">
                            فعال باشد
                        </label>
                    </div>
                </div>
                <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:16px">
                    <button class="btn btn--outline" type="button" onclick="closeModal()">انصراف</button>
                    <button class="btn btn--primary" type="button" onclick="saveEditProduct(${id})">ذخیره</button>
                </div>
            `;
        }

        modal?.classList.add('open');
        document.body.style.overflow = 'hidden';
    };

    window.saveEditProduct = async function (id) {
        const name = $('editProdName')?.value.trim();
        const product_type = $('editProdType')?.value;
        const price = $('editProdPrice')?.value;
        const stock = $('editProdStock')?.value;
        const is_active = $('editProdActive')?.checked ? '1' : '0';

        if (!name) return toast('نام محصول الزامی است', true);

        const result = await post(`/panel/api/product/${id}/edit/`, {
            name, product_type, price, stock, is_active,
        });

        if (!result.ok) return toast(result.error || 'ویرایش ناموفق بود', true);

        toast('✅ محصول ویرایش شد');
        setTimeout(() => location.reload(), 550);
    };

    /* ------------------------------------------------------------
       11. نشست‌ها
       ------------------------------------------------------------ */

    window.startSession = async function () {        // شروع نشست از فرم
        const device_id = $('sessDev')?.value;
        const hourly_price = $('sessPrice')?.value;
        const player_count = $('sessPlayers')?.value;
        const planned_hours = $('sessHours')?.value;

        if (!device_id) return toast('دستگاه را انتخاب کنید', true);

        const result = await post('/panel/api/session/start/', {
            device_id, hourly_price, player_count, planned_hours,
        });

        if (!result.ok) {
            return toast(result.error || 'شروع نشست ناموفق بود', true);
        }

        toast('✅ نشست شروع شد');
        setTimeout(() => location.reload(), 550);
    };

    window.quickStartSession = async function (deviceId) {  // شروع سریع از ستون آزاد
        const result = await post('/panel/api/session/start/', {
            device_id: deviceId,
        });

        if (!result.ok) {
            return toast(result.error || 'شروع نشست ناموفق بود', true);
        }

        toast('✅ نشست شروع شد');
        setTimeout(() => location.reload(), 550);
    };

    window.endSession = async function (id) {        // پایان نشست
        if (!confirm('نشست پایان یابد؟')) return;

        const result = await post(`/panel/api/session/${id}/end/`);
        if (!result.ok) {
            return toast(result.error || 'پایان نشست ناموفق بود', true);
        }

        toast('✅ نشست پایان یافت');
        setTimeout(() => location.reload(), 550);
    };

    window.paySession = async function (id) {        // تسویه
        if (!confirm('نشست تسویه شود؟')) return;

        const result = await post(`/panel/api/session/${id}/pay/`);
        if (!result.ok) {
            return toast(result.error || 'تسویه ناموفق بود', true);
        }

        toast(`✅ تسویه شد — ${formatThousands(result.total_cost)} تومان`);
        setTimeout(() => location.reload(), 650);
    };

    /* ------------------------------------------------------------
       12. مودال نشست
       ------------------------------------------------------------ */
    window.openSession = async function (id) {       // باز کردن مودال
        const contentEl = $('modalContent');
        const titleEl = $('modalTitle');
        const modal = $('modal');

        if (titleEl) titleEl.textContent = 'جزئیات نشست';
        if (contentEl) contentEl.innerHTML = '<div class="panel-empty">در حال بارگذاری...</div>';
        modal?.classList.add('open');
        document.body.style.overflow = 'hidden';

        // در اینجا باید از API اطلاعات نشست را بگیرید.
        // برای سادگی، از داده‌های ردیف فعلی استفاده می‌کنیم.
        currentSessionId = id;

        // --- ساخت گزینه‌های محصول از منبع مخفی ---
        let productOptions = '<option value="">انتخاب محصول</option>';
        document.querySelectorAll('#modalProductSource option').forEach((opt) => {
            productOptions += `<option value="${opt.value}">${opt.textContent.trim()}</option>`;
        });

        if (contentEl) {
            contentEl.innerHTML = `
                <div class="panel-field">
                    <label>افزودن محصول به صورت‌حساب</label>
                    <select id="sessProductSel">${productOptions}</select>
                </div>
                <div class="panel-field">
                    <label>تعداد</label>
                    <input id="sessProductQty" type="number" min="1" value="1">
                </div>
                <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:16px;flex-wrap:wrap">
                    <button class="btn btn--outline" type="button" onclick="closeModal()">بستن</button>
                    <button class="btn btn--primary" type="button" onclick="addItemToSession()">افزودن</button>
                    <button class="btn btn--outline" type="button" onclick="endSession(${id})">پایان</button>
                    <button class="btn btn--primary" type="button" onclick="paySession(${id})">تسویه</button>
                </div>
            `;
        }
    };

    window.addItemToSession = async function () {    // افزودن محصول از مودال
        const product_id = $('sessProductSel')?.value;
        const quantity = $('sessProductQty')?.value || 1;
        if (!product_id) return toast('محصول را انتخاب کنید', true);
        if (!currentSessionId) return toast('نشست انتخاب نشده', true);

        const result = await post(`/panel/api/session/${currentSessionId}/add-item/`, {
            product_id, quantity,
        });

        if (!result.ok) {
            return toast(result.error || 'افزودن ناموفق بود', true);
        }

        toast('✅ محصول اضافه شد');
        setTimeout(() => location.reload(), 550);
    };

    window.closeModal = function () {                // بستن مودال
        const modal = $('modal');
        modal?.classList.remove('open');
        document.body.style.overflow = '';
        currentSessionId = null;
    };

    /* ------------------------------------------------------------
       13. تم روشن/تاریک
       ------------------------------------------------------------ */
    (function initTheme() {
        const html = document.documentElement;
        const saved = localStorage.getItem('theme') || 'light';
        html.setAttribute('data-theme', saved);

        function toggleTheme() {                     // تغییر تم
            const current = html.getAttribute('data-theme');
            const next = current === 'dark' ? 'light' : 'dark';
            html.setAttribute('data-theme', next);
            localStorage.setItem('theme', next);
            document.querySelectorAll('[data-theme-icon]').forEach((el) => {
                el.textContent = next === 'dark' ? '☀' : '☾';
            });
        }

        $('themeTop')?.addEventListener('click', toggleTheme);
        $('themeSide')?.addEventListener('click', toggleTheme);

        document.querySelectorAll('[data-theme-icon]').forEach((el) => {
            el.textContent = saved === 'dark' ? '☀' : '☾';
        });
    })();

    /* ------------------------------------------------------------
       14. اجرای اولیه و رخدادها
       ------------------------------------------------------------ */
    document.addEventListener('DOMContentLoaded', () => {
        formatAllNumbers();                          // فرمت همه اعداد

        // --- منوی کشویی دستگاه آزاد → پر کردن قیمت ---
        const sessDev = $('sessDev');                // انتخاب دستگاه
        const sessPrice = $('sessPrice');            // قیمت
        if (sessDev && sessPrice) {
            sessDev.addEventListener('change', () => {  // تغییر دستگاه
                const opt = sessDev.selectedOptions[0];  // گزینه فعلی
                if (opt?.dataset.price) {
                    sessPrice.value = opt.dataset.price;  // پر کردن قیمت
                }
            });
        }
    });

})();