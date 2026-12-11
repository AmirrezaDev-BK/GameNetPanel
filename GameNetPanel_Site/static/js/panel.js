/* ============================================================
   Game Net Panel — Panel Script
   ============================================================ */

(function () {
    'use strict';

    /* ------------------------------------------------------------
       1. ابزارهای کمکی
       ------------------------------------------------------------ */
    const $ = (id) => document.getElementById(id);   // کوتاه‌نویس getElementById

    const csrfToken =
        document.querySelector('meta[name="csrf-token"]')?.content ||
        document.querySelector('[name="csrfmiddlewaretoken"]')?.value ||
        '';

    let currentSessionId = null;                     // شناسه نشست باز
    let sessionTimer = null;                         // تایمر تیک
    let sessionData = null;                          // داده‌های نشست جاری
    let toastTimer = null;                           // تایمر پیام
    let paySessionId = null;                         // شناسه نشست در حال تسویه

    /* نمایش پیام شناور */
    function toast(message, isError = false) {
        const el = $('toast');
        if (!el) return;
        el.textContent = message;
        el.className = 'toast show' + (isError ? ' err' : '');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => { el.className = 'toast'; }, 2800);
    }

    /* فرمت اعداد */
    function fmt(n) {
        return (window.toThousands ? window.toThousands(n) : String(n));
    }

    /* فرمت زمان به HH:MM:SS */
    function fmtTime(seconds) {
        seconds = Math.max(0, Math.floor(seconds));
        const h = Math.floor(seconds / 3600);
        const m = Math.floor((seconds % 3600) / 60);
        const s = seconds % 60;
        return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
    }

    /* ------------------------------------------------------------
       2. POST با حذف کاما
       ------------------------------------------------------------ */
    async function post(url, data = {}) {
        // پاک کردن کاما از مقادیر رشته‌ای
        const cleaned = {};
        Object.entries(data).forEach(([k, v]) => {
            cleaned[k] = (typeof v === 'string') ? v.replace(/,/g, '') : v;
        });
        data = cleaned;

        if (!navigator.onLine) {
            if ('serviceWorker' in navigator && navigator.serviceWorker.controller) {
                navigator.serviceWorker.controller.postMessage({
                    type: 'QUEUE_REQUEST',
                    url: url,
                    body: data,
                    headers: { 'X-CSRFToken': csrfToken },
                });
                toast('📥 آفلاین — درخواست ذخیره شد');
                return { ok: true, queued: true };
            }
            return { ok: false, error: 'اتصال اینترنت برقرار نیست.' };
        }

        try {
            const fd = new FormData();
            Object.entries(data).forEach(([key, value]) => {
                if (value !== undefined && value !== null) fd.append(key, value);
            });
            fd.append('csrfmiddlewaretoken', csrfToken);

            const res = await fetch(url, {
                method: 'POST',
                body: fd,
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                credentials: 'same-origin',
            });
            return await res.json();
        } catch (err) {
            console.error('POST error:', err);
            return { ok: false, error: 'خطا در ارتباط با سرور' };
        }
    }

    /* ------------------------------------------------------------
       3. منوی کناری موبایل
       ------------------------------------------------------------ */
    const sidebar = $('sidebar');
    const overlay = $('sidebarOverlay');
    const menuBtn = $('menuToggle');

    function isMobile() {
        return window.matchMedia('(max-width: 760px)').matches;
    }

    function openSidebar() {
        if (!isMobile() || !sidebar) return;
        sidebar.classList.add('mobile-open');
        overlay?.classList.add('show');
        document.body.classList.add('menu-open');
        menuBtn?.setAttribute('aria-expanded', 'true');
    }

    function closeSidebar() {
        sidebar?.classList.remove('mobile-open');
        overlay?.classList.remove('show');
        document.body.classList.remove('menu-open');
        menuBtn?.setAttribute('aria-expanded', 'false');
    }

    menuBtn?.addEventListener('click', () => {
        if (sidebar?.classList.contains('mobile-open')) closeSidebar();
        else openSidebar();
    });

    overlay?.addEventListener('click', closeSidebar);

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeSidebar();
            closePayModal();
            closeModal();
        }
    });

    /* ------------------------------------------------------------
       4. تب‌ها
       ------------------------------------------------------------ */
    const tabTitles = {
        dash: 'داشبورد مدیریتی',
        dev: 'مدیریت دستگاه‌ها',
        cat: 'دسته‌بندی‌ها',
        prod: 'کافه و فروشگاه',
        sess: 'مدیریت نشست‌ها',
        hist: 'گزارش مالی',
    };

    function switchTab(tab) {
        document.querySelectorAll('.panel-pane').forEach((pane) => {
            pane.classList.toggle('active', pane.id === 'pane-' + tab);
        });
        document.querySelectorAll('.panel-nav__item[data-tab]').forEach((btn) => {
            btn.classList.toggle('active', btn.dataset.tab === tab);
        });
        const titleEl = $('pageTitle');
        if (titleEl) titleEl.textContent = tabTitles[tab] || 'پنل مدیریت';
        closeSidebar();
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    document.querySelectorAll('.panel-nav__item[data-tab]').forEach((btn) => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    window.switchTab = switchTab;

    /* ------------------------------------------------------------
       5. جستجو
       ------------------------------------------------------------ */
    function filterRows(inputId, containerId) {
        const input = $(inputId);
        const container = $(containerId);
        if (!input || !container) return;
        const query = input.value.trim().toLowerCase();
        container.querySelectorAll('[data-name]').forEach((row) => {
            const name = (row.dataset.name || '').toLowerCase();
            row.style.display = name.includes(query) ? '' : 'none';
        });
    }

    window.filterRows = filterRows;

    /* ------------------------------------------------------------
       6. مغازه
       ------------------------------------------------------------ */
    window.toggleShop = async function () {
        const result = await post('/panel/api/shop/toggle/');
        if (!result.ok) return toast(result.error || 'عملیات ناموفق بود', true);
        toast(result.is_open ? '✅ مغازه باز شد' : '🔒 مغازه بسته شد');
        setTimeout(() => location.reload(), 650);
    };

    /* ------------------------------------------------------------
       7. درآمد
       ------------------------------------------------------------ */
    window.resetIncome = async function () {
        if (!confirm('درآمد امروز صفر شود؟')) return;
        const result = await post('/panel/api/income/reset/');
        if (!result.ok) return toast(result.error || 'عملیات ناموفق بود', true);
        const el = $('todayIncome');
        if (el) el.textContent = '0';
        toast('✅ درآمد امروز صفر شد');
        setTimeout(() => location.reload(), 650);
    };

    /* ------------------------------------------------------------
       8. دسته‌بندی‌ها
       ------------------------------------------------------------ */
    window.addCategory = async function () {
        const name = $('catName')?.value.trim();
        if (!name) return toast('نام دسته‌بندی را وارد کنید', true);
        const result = await post('/panel/api/category/add/', { name });
        if (!result.ok) return toast(result.error || 'افزودن دسته‌بندی ناموفق بود', true);
        toast('✅ دسته‌بندی اضافه شد');
        setTimeout(() => location.reload(), 550);
    };

    window.delCategory = async function (id) {
        if (!confirm('این دسته‌بندی حذف شود؟')) return;
        const result = await post(`/panel/api/category/${id}/delete/`);
        if (!result.ok) return toast(result.error || 'حذف انجام نشد', true);
        toast('✅ دسته‌بندی حذف شد');
        setTimeout(() => location.reload(), 550);
    };

    window.editCategory = function (id, name) {
        const contentEl = $('modalContent');
        const titleEl = $('modalTitle');
        const modal = $('modal');
        if (titleEl) titleEl.textContent = 'ویرایش دسته‌بندی';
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
        modal?.classList.add('open');
        document.body.style.overflow = 'hidden';
    };

    window.saveEditCategory = async function (id) {
        const name = $('editCatName')?.value.trim();
        if (!name) return toast('نام دسته‌بندی الزامی است', true);
        const result = await post(`/panel/api/category/${id}/edit/`, { name });
        if (!result.ok) return toast(result.error || 'ویرایش ناموفق بود', true);
        toast('✅ دسته‌بندی ویرایش شد');
        setTimeout(() => location.reload(), 550);
    };

    /* ------------------------------------------------------------
       9. دستگاه‌ها
       ------------------------------------------------------------ */
    window.addDevice = async function () {
        const name = $('devName')?.value.trim();
        const hourly_price = $('devPrice')?.value;
        const category_id = $('devCat')?.value;
        const seat_count = $('devSeats')?.value || 1;
        const price_base_hours = $('devBaseHours')?.value || 1;
        const price_base_minutes = $('devBaseMinutes')?.value || 0;

        if (!name) return toast('نام دستگاه را وارد کنید', true);
        if (hourly_price === '' || Number(hourly_price.replace(/,/g, '')) < 0) {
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

        const result = await post('/panel/api/device/add/', {
            name, hourly_price, category_id, seat_count,
            price_base_hours, price_base_minutes,
        });
        if (!result.ok) return toast(result.error || 'ثبت دستگاه انجام نشد', true);
        toast('✅ دستگاه ثبت شد');
        setTimeout(() => location.reload(), 550);
    };

    window.delDevice = async function (id) {
        if (!confirm('دستگاه حذف شود؟')) return;
        const result = await post(`/panel/api/device/${id}/delete/`);
        if (!result.ok) return toast(result.error || 'حذف انجام نشد', true);
        toast('✅ دستگاه حذف شد');
        setTimeout(() => location.reload(), 550);
    };

    window.editDevice = function (id, name, price, categoryId, seats, baseHours, baseMinutes, isActive) {
        const contentEl = $('modalContent');
        const titleEl = $('modalTitle');
        const modal = $('modal');
        if (titleEl) titleEl.textContent = 'ویرایش دستگاه';

        let catOptions = '<option value="">بدون دسته</option>';
        document.querySelectorAll('#devCat option').forEach((opt) => {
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
                        <input id="editDevPrice" type="number" min="0" value="${price}" data-thousand>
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

    window.saveEditDevice = async function (id) {
        const name = $('editDevName')?.value.trim();
        const category_id = $('editDevCat')?.value;
        const hourly_price = $('editDevPrice')?.value;
        const seat_count = $('editDevSeats')?.value;
        const price_base_hours = $('editDevBaseHours')?.value;
        const price_base_minutes = $('editDevBaseMinutes')?.value;
        const is_active = $('editDevActive')?.checked ? '1' : '0';

        if (!name) return toast('نام دستگاه الزامی است', true);
        if (Number(price_base_minutes) > 59) {
            return toast('دقیقه پایه باید بین ۰ تا ۵۹ باشد', true);
        }
        if (Number(price_base_hours) * 60 + Number(price_base_minutes) <= 0) {
            return toast('مدت پایه باید بیشتر از صفر باشد', true);
        }

        const result = await post(`/panel/api/device/${id}/edit/`, {
            name, category_id, hourly_price, seat_count,
            price_base_hours, price_base_minutes, is_active,
        });
        if (!result.ok) return toast(result.error || 'ویرایش ناموفق بود', true);
        toast('✅ دستگاه ویرایش شد');
        setTimeout(() => location.reload(), 550);
    };

    /* ------------------------------------------------------------
       10. محصولات
       ------------------------------------------------------------ */
    window.addProduct = async function () {
        const name = $('prodName')?.value.trim();
        const product_type = $('prodType')?.value;
        const price = $('prodPrice')?.value;
        const stock = $('prodStock')?.value;
        if (!name) return toast('نام محصول را وارد کنید', true);

        const result = await post('/panel/api/product/add/', {
            name, product_type, price, stock,
        });
        if (!result.ok) return toast(result.error || 'افزودن محصول ناموفق بود', true);
        toast('✅ محصول اضافه شد');
        setTimeout(() => location.reload(), 550);
    };

    window.delProduct = async function (id) {
        if (!confirm('محصول حذف شود؟')) return;
        const result = await post(`/panel/api/product/${id}/delete/`);
        if (!result.ok) return toast(result.error || 'حذف انجام نشد', true);
        toast('✅ محصول حذف شد');
        setTimeout(() => location.reload(), 550);
    };

    window.changeStock = async function (id, delta) {
        const result = await post(`/panel/api/product/${id}/stock/`, { delta });
        if (!result.ok) return toast(result.error || 'تغییر موجودی ناموفق بود', true);
        const stockEl = $('stock-' + id);
        if (stockEl) {
            stockEl.textContent = result.stock;
            if (window.formatAllTextNumbers) window.formatAllTextNumbers(stockEl.parentElement);
        }
        toast('✅ موجودی به‌روزرسانی شد');
    };

    window.editProduct = function (id, name, price, stock, type, isActive) {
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
                        <input id="editProdPrice" type="number" min="0" value="${price}" data-thousand>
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
       11. نشست‌ها (شروع / پایان)
       ------------------------------------------------------------ */
    window.startSession = async function () {
        const device_id = $('sessDev')?.value;
        const hourly_price = $('sessPrice')?.value;
        const player_count = $('sessPlayers')?.value;
        const planned_hours = $('sessHours')?.value;
        if (!device_id) return toast('دستگاه را انتخاب کنید', true);

        const result = await post('/panel/api/session/start/', {
            device_id, hourly_price, player_count, planned_hours,
        });
        if (!result.ok) return toast(result.error || 'شروع نشست ناموفق بود', true);
        toast('✅ نشست شروع شد');
        setTimeout(() => location.reload(), 550);
    };

    window.quickStartSession = async function (deviceId) {
        const result = await post('/panel/api/session/start/', { device_id: deviceId });
        if (!result.ok) return toast(result.error || 'شروع نشست ناموفق بود', true);
        toast('✅ نشست شروع شد');
        setTimeout(() => location.reload(), 550);
    };

    window.endSession = async function (id) {
        if (!confirm('نشست پایان یابد؟')) return;
        const result = await post(`/panel/api/session/${id}/end/`);
        if (!result.ok) return toast(result.error || 'پایان نشست ناموفق بود', true);
        toast('✅ نشست پایان یافت');
        setTimeout(() => location.reload(), 550);
    };

    /* ------------------------------------------------------------
       12. مودال نشست — بازنویسی کامل
       ------------------------------------------------------------ */
    window.openSession = async function (id) {
        const contentEl = $('modalContent');
        const titleEl = $('modalTitle');
        const modal = $('modal');

        if (titleEl) titleEl.textContent = 'جزئیات نشست';
        if (contentEl) contentEl.innerHTML = '<div class="panel-empty">در حال بارگذاری...</div>';
        modal?.classList.add('open');
        document.body.style.overflow = 'hidden';

        currentSessionId = id;

        try {
            const res = await fetch(`/panel/api/session/${id}/detail/`, {
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                credentials: 'same-origin',
            });
            const data = await res.json();

            if (!data.ok) {
                contentEl.innerHTML = `<div class="panel-empty">${data.error || 'خطا در بارگذاری'}</div>`;
                return;
            }

            sessionData = data;
            renderSessionModal(data);

            // تایمر
            if (!data.ended_at) {
                startSessionTimer(data.started_at_ts || null, data.duration_seconds);
            }

        } catch (err) {
            console.error(err);
            contentEl.innerHTML = '<div class="panel-empty">خطا در بارگذاری اطلاعات</div>';
        }
    };

    /* --- رندر محتوای مودال --- */
    function renderSessionModal(data) {
        const contentEl = $('modalContent');
        if (!contentEl) return;

        const timerHTML = data.ended_at
            ? `<span class="session-timer stopped">${fmtTime(data.duration_seconds)}</span>`
            : `<span class="session-timer" id="sessionTimer">${fmtTime(data.duration_seconds)}</span>`;

        // لیست سفارش‌ها
        let itemsHTML = '';
        if (data.items.length === 0) {
            itemsHTML = '<div class="panel-empty" style="padding:12px">سفارشی ثبت نشده است.</div>';
        } else {
            itemsHTML = data.items.map(item => `
                <div class="session-item-row" data-item-id="${item.id}">
                    <div class="session-item-info">
                        <strong>${item.product_name}</strong>
                        <small>${fmt(item.unit_price)} تومان × ${item.quantity}</small>
                    </div>
                    <div class="session-item-qty">
                        <button class="qty-btn" type="button"
                                onclick="updateItemQuantity(${item.id}, ${item.quantity - 1})">－</button>
                        <input type="number" min="1" value="${item.quantity}"
                               onchange="updateItemQuantity(${item.id}, this.value)">
                        <button class="qty-btn" type="button"
                                onclick="updateItemQuantity(${item.id}, ${item.quantity + 1})">＋</button>
                    </div>
                    <div class="session-item-total">${fmt(item.total_price)} تومان</div>
                    <button class="btn btn--outline btn--sm" type="button"
                            onclick="deleteSessionItem(${item.id})" title="حذف">✕</button>
                </div>
            `).join('');
        }

        // گزینه‌های محصولات
        let productOptions = '<option value="">انتخاب محصول</option>';
        document.querySelectorAll('#modalProductSource option').forEach((opt) => {
            productOptions += `<option value="${opt.value}"
                data-price="${opt.dataset.price}"
                data-stock="${opt.dataset.stock}">${opt.textContent.trim()}</option>`;
        });

        // دکمه‌های اقدام
        const actionButtons = data.ended_at
            ? `<button class="btn btn--outline" type="button" onclick="closeModal()">بستن</button>
               ${!data.is_paid ? `<button class="btn btn--primary" type="button" onclick="openPayModal(${data.id})">تسویه</button>` : ''}`
            : `<button class="btn btn--outline" type="button" onclick="closeModal()">بستن</button>
               <button class="btn btn--outline" type="button" onclick="endSession(${data.id}); closeModal();">پایان نشست</button>
               <button class="btn btn--primary" type="button" onclick="openPayModal(${data.id})">تسویه</button>`;

        contentEl.innerHTML = `
            <div class="session-info-row">
                <div>
                    <strong>${data.device_name}</strong>
                    <small>شروع: ${data.started_at} — ${data.player_count} بازیکن</small>
                    <small>تعرفه: ${fmt(data.hourly_price)} تومان / ${data.base_label}</small>
                </div>
            </div>

            <div class="session-timer-row">
                <div>
                    <small style="display:block;color:var(--color-text-muted)">مدت بازی</small>
                    ${timerHTML}
                </div>
                <div style="text-align:left">
                    <small style="display:block;color:var(--color-text-muted)">هزینه تا این لحظه</small>
                    <span class="session-live-price" id="sessionLivePrice">${fmt(data.device_cost)} تومان</span>
                </div>
            </div>

            <div class="panel-field" style="margin-top:16px">
                <label>افزودن محصول به صورت‌حساب</label>
                <div style="display:flex;gap:8px">
                    <select id="sessProductSel" style="flex:1">${productOptions}</select>
                    <input id="sessProductQty" type="number" min="1" value="1" style="width:80px">
                    <button class="btn btn--primary btn--sm" type="button" onclick="addItemToSession()">افزودن</button>
                </div>
            </div>

            <div class="session-items-title">
                سفارش‌ها <span>(${data.items.length})</span>
            </div>
            <div class="session-items-list">${itemsHTML}</div>

            <div class="session-totals">
                <div><span>هزینه دستگاه:</span><strong>${fmt(data.device_cost)} تومان</strong></div>
                <div><span>هزینه بوفه:</span><strong>${fmt(data.cafe_cost)} تومان</strong></div>
                <div class="session-total-final"><span>مجموع:</span><strong>${fmt(data.total_cost)} تومان</strong></div>
            </div>

            <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:18px;flex-wrap:wrap">
                ${actionButtons}
            </div>
        `;
    }

    /* --- تایمر زنده --- */
    function startSessionTimer(_startedAtTs, initialSeconds) {
        stopSessionTimer();
        let seconds = initialSeconds || 0;
        const timerEl = $('sessionTimer');
        const priceEl = $('sessionLivePrice');

        function tick() {
            seconds++;
            if (timerEl) timerEl.textContent = fmtTime(seconds);
            if (priceEl && sessionData) {
                // محاسبه قیمت لحظه‌ای
                const baseMinutes = sessionData.hourly_price;  // قیمت پایه
                const baseLabel = sessionData.base_label;
                let baseMinutesNum = 60;
                if (baseLabel.includes('دقیقه')) {
                    const m = baseLabel.match(/(\d+)\s*دقیقه/);
                    if (m) baseMinutesNum = parseInt(m[1]);
                } else if (baseLabel.includes('ساعت')) {
                    const h = baseLabel.match(/(\d+)\s*ساعت/);
                    if (h) baseMinutesNum = parseInt(h[1]) * 60;
                }
                const perMinute = baseMinutes / (baseMinutesNum || 60);
                const cost = Math.floor(perMinute * (seconds / 60));
                priceEl.textContent = fmt(cost) + ' تومان';
            }
        }

        sessionTimer = setInterval(tick, 1000);
    }

    function stopSessionTimer() {
        if (sessionTimer) {
            clearInterval(sessionTimer);
            sessionTimer = null;
        }
    }

    /* --- ویرایش تعداد سفارش --- */
    window.updateItemQuantity = async function (itemId, qty) {
        const quantity = parseInt(qty);
        if (!quantity || quantity < 1) return toast('تعداد باید حداقل ۱ باشد', true);

        const result = await post(`/panel/api/item/${itemId}/quantity/`, { quantity });
        if (!result.ok) return toast(result.error || 'ویرایش ناموفق بود', true);

        // رفرش مودال
        await window.openSession(currentSessionId);
    };

    /* --- حذف سفارش --- */
    window.deleteSessionItem = async function (itemId) {
        if (!confirm('این سفارش حذف شود؟')) return;
        const result = await post(`/panel/api/item/${itemId}/delete/`);
        if (!result.ok) return toast(result.error || 'حذف ناموفق بود', true);
        toast('✅ سفارش حذف شد');
        await window.openSession(currentSessionId);
    };

    /* --- افزودن محصول --- */
    window.addItemToSession = async function () {
        const product_id = $('sessProductSel')?.value;
        const quantity = $('sessProductQty')?.value || 1;
        if (!product_id) return toast('محصول را انتخاب کنید', true);
        if (!currentSessionId) return toast('نشست انتخاب نشده', true);

        const result = await post(`/panel/api/session/${currentSessionId}/add-item/`, {
            product_id, quantity,
        });
        if (!result.ok) return toast(result.error || 'افزودن ناموفق بود', true);
        toast('✅ محصول اضافه شد');
        await window.openSession(currentSessionId);
    };

    /* ------------------------------------------------------------
       13. مودال تسویه
       ------------------------------------------------------------ */
    window.openPayModal = async function (sessionId) {
        paySessionId = sessionId;
        const contentEl = $('payModalContent');
        const payModal = $('payModal');
        if (!contentEl || !payModal) return;

        contentEl.innerHTML = '<div class="panel-empty">در حال بارگذاری...</div>';
        payModal.classList.add('open');
        document.body.style.overflow = 'hidden';

        try {
            const res = await fetch(`/panel/api/session/${sessionId}/detail/`, {
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                credentials: 'same-origin',
            });
            const data = await res.json();
            if (!data.ok) {
                contentEl.innerHTML = `<div class="panel-empty">${data.error || 'خطا'}</div>`;
                return;
            }

            renderPayModal(data);
        } catch (err) {
            console.error(err);
            contentEl.innerHTML = '<div class="panel-empty">خطا در بارگذاری</div>';
        }
    };

    function renderPayModal(data) {
        const contentEl = $('payModalContent');
        if (!contentEl) return;

        const total = data.total_cost;

        contentEl.innerHTML = `
            <div class="pay-summary">
                <div class="pay-row">
                    <span>هزینه دستگاه:</span>
                    <strong>${fmt(data.device_cost)} تومان</strong>
                </div>
                <div class="pay-row">
                    <span>هزینه بوفه:</span>
                    <strong>${fmt(data.cafe_cost)} تومان</strong>
                </div>
                <div class="pay-row pay-total">
                    <span>مجموع:</span>
                    <strong>${fmt(total)} تومان</strong>
                </div>
            </div>

            <div class="discount-section">
                <label>نوع تخفیف</label>
                <select id="discountType" onchange="applyDiscount(${total})">
                    <option value="none">بدون تخفیف</option>
                    <option value="amount">مبلغ (تومان)</option>
                    <option value="percent">درصد (%)</option>
                </select>

                <div id="discountValueWrap" style="display:none;margin-top:8px">
                    <label id="discountValueLabel">مقدار</label>
                    <input id="discountValue" type="text" inputmode="numeric" value="0"
                           oninput="applyDiscount(${total})">
                </div>
            </div>

            <div class="pay-final-section">
                <label>مبلغ نهایی قابل پرداخت (تومان)</label>
                <input id="finalAmount" type="text" inputmode="numeric"
                       value="${total}" data-thousand
                       oninput="updatePayable()">
                <small id="payableHint" style="display:block;margin-top:6px;color:var(--color-text-muted)">
                </small>
            </div>

            <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:18px">
                <button class="btn btn--outline" type="button" onclick="closePayModal()">انصراف</button>
                <button class="btn btn--primary" type="button" onclick="confirmPay()">ثبت تسویه</button>
            </div>
        `;

        // فعال‌سازی فرمت روی input جدید
        if (window.formatAllTextNumbers) {
            const fa = $('finalAmount');
            if (fa) {
                fa.value = window.toThousands ? window.toThousands(total) : total;
            }
        }
    }

    window.applyDiscount = function (total) {
        const type = $('discountType')?.value;
        const wrap = $('discountValueWrap');
        const label = $('discountValueLabel');
        const valueInput = $('discountValue');
        const finalInput = $('finalAmount');
        const hint = $('payableHint');

        if (!wrap || !valueInput || !finalInput) return;

        if (type === 'none') {
            wrap.style.display = 'none';
            const v = window.toThousands ? window.toThousands(total) : total;
            finalInput.value = v;
            updatePayable();
            return;
        }

        wrap.style.display = 'block';
        if (label) label.textContent = type === 'percent' ? 'درصد تخفیف (%)' : 'مبلغ تخفیف (تومان)';
        if (valueInput) valueInput.value = '0';

        updatePayable();
    };

    window.updatePayable = function () {
        const type = $('discountType')?.value || 'none';
        const rawDiscount = $('discountValue')?.value || '0';
        const discountVal = parseInt(String(rawDiscount).replace(/,/g, '')) || 0;
        const finalInput = $('finalAmount');
        const hint = $('payableHint');
        if (!finalInput) return;

        // محاسبه مجموع اصلی از hint یا از sessionData
        // باید total را داشته باشیم — از DOM می‌خوانیم
        const totalStr = $('finalAmount')?.dataset?.total;
        // بهتر: از paySessionData
        if (!window._payTotal) return;
        const total = window._payTotal;

        let discount = 0;
        if (type === 'amount') {
            discount = Math.min(discountVal, total);
        } else if (type === 'percent') {
            discount = Math.min(Math.floor(total * discountVal / 100), total);
        }

        // اگر کاربر مبلغ نهایی را دستی تغییر داده، از همان استفاده کن
        // ولی اگر تخفیف تغییر کرد، بازمحاسبه کن
        const payable = Math.max(0, total - discount);
        const v = window.toThousands ? window.toThousands(payable) : payable;
        finalInput.value = v;

        if (hint) {
            if (discount > 0) {
                hint.textContent = `تخفیف: ${fmt(discount)} تومان — مبلغ نهایی: ${fmt(payable)} تومان`;
            } else {
                hint.textContent = '';
            }
        }
    };

    window.confirmPay = async function () {
        if (!paySessionId) return;

        const type = $('discountType')?.value || 'none';
        const discountValue = $('discountValue')?.value || '0';
        const finalAmount = $('finalAmount')?.value || '0';

        const result = await post(`/panel/api/session/${paySessionId}/pay/`, {
            discount_type: type,
            discount_value: discountValue,
            final_amount: finalAmount,
        });

        if (!result.ok) return toast(result.error || 'تسویه ناموفق بود', true);

        toast(`✅ تسویه شد — ${fmt(result.payable)} تومان`);
        closePayModal();
        closeModal();
        setTimeout(() => location.reload(), 650);
    };

    window.closePayModal = function () {
        const modal = $('payModal');
        modal?.classList.remove('open');
        if (!document.querySelector('.panel-modal.open')) {
            document.body.style.overflow = '';
        }
        paySessionId = null;
    };

    /* ------------------------------------------------------------
       14. بستن مودال اصلی
       ------------------------------------------------------------ */
    window.closeModal = function () {
        stopSessionTimer();
        const modal = $('modal');
        modal?.classList.remove('open');
        if (!document.querySelector('.panel-modal.open')) {
            document.body.style.overflow = '';
        }
        currentSessionId = null;
        sessionData = null;
    };

    /* ------------------------------------------------------------
       15. تم
       ------------------------------------------------------------ */
    (function initTheme() {
        const html = document.documentElement;
        const saved = localStorage.getItem('theme') || 'light';
        html.setAttribute('data-theme', saved);

        function toggleTheme() {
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
       16. اجرای اولیه
       ------------------------------------------------------------ */
    document.addEventListener('DOMContentLoaded', () => {
        // انتخاب دستگاه → پر کردن قیمت
        const sessDev = $('sessDev');
        const sessPrice = $('sessPrice');
        if (sessDev && sessPrice) {
            sessDev.addEventListener('change', () => {
                const opt = sessDev.selectedOptions[0];
                if (opt?.dataset.price) {
                    sessPrice.value = opt.dataset.price;
                    sessPrice.dispatchEvent(new Event('input', { bubbles: true }));
                }
            });
        }
    });

})();