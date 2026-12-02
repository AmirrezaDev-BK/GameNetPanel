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
    const $ = (id) => document.getElementById(id);

    // خواندن CSRF از متا تگ یا فرم مخفی
    const csrfToken =
        document.querySelector('meta[name="csrf-token"]')?.content ||
        document.querySelector('[name="csrfmiddlewaretoken"]')?.value ||
        '';

    let currentSessionId = null;
    let toastTimer = null;

    /* نمایش پیام شناور */
    function toast(message, isError = false) {
        const el = $('toast');
        if (!el) return;

        el.textContent = message;
        el.className = 'toast show' + (isError ? ' err' : '');

        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => {
            el.className = 'toast';
        }, 2800);
    }

    /* ------------------------------------------------------------
       2. ارسال درخواست POST
       - اگر آفلاین بودیم، به Service Worker می‌سپارد
       - در غیر این صورت fetch معمولی
       ------------------------------------------------------------ */
    async function post(url, data = {}) {
        // --- حالت آفلاین ---
        if (!navigator.onLine) {
            if ('serviceWorker' in navigator && navigator.serviceWorker.controller) {
                navigator.serviceWorker.controller.postMessage({
                    type: 'QUEUE_REQUEST',
                    url: url,
                    body: data,
                    headers: {
                        // CSRF برای درخواست‌های صف‌شده (مهم!)
                        'X-CSRFToken': csrfToken,
                    },
                });
                toast('📥 آفلاین — درخواست ذخیره شد');
                return {ok: true, queued: true};
            }
            return {ok: false, error: 'اتصال اینترنت برقرار نیست.'};
        }

        // --- حالت آنلاین ---
        try {
            const fd = new FormData();
            Object.entries(data).forEach(([key, value]) => {
                if (value !== undefined && value !== null) {
                    fd.append(key, value);
                }
            });
            fd.append('csrfmiddlewaretoken', csrfToken);

            const res = await fetch(url, {
                method: 'POST',
                body: fd,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                },
                credentials: 'same-origin',
            });

            return await res.json();
        } catch (err) {
            console.error('POST error:', err);
            return {ok: false, error: 'خطا در ارتباط با سرور'};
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
        if (sidebar?.classList.contains('mobile-open')) {
            closeSidebar();
        } else {
            openSidebar();
        }
    });

    overlay?.addEventListener('click', closeSidebar);

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeSidebar();
            closeModal();
        }
    });

    /* ------------------------------------------------------------
       4. تب‌ها (جابه‌جایی بین بخش‌ها)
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
        // پنل‌ها
        document.querySelectorAll('.panel-pane').forEach((pane) => {
            pane.classList.toggle('active', pane.id === 'pane-' + tab);
        });

        // دکمه‌های منو
        document.querySelectorAll('.panel-nav__item[data-tab]').forEach((btn) => {
            btn.classList.toggle('active', btn.dataset.tab === tab);
        });

        // عنوان صفحه
        const titleEl = $('pageTitle');
        if (titleEl) {
            titleEl.textContent = tabTitles[tab] || 'پنل مدیریت';
        }

        // بستن منو در موبایل
        closeSidebar();

        // اسکرول به بالا
        window.scrollTo({top: 0, behavior: 'smooth'});
    }

    document.querySelectorAll('.panel-nav__item[data-tab]').forEach((btn) => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    // در دسترس بودن برای onclick های داخل HTML
    window.switchTab = switchTab;

    /* ------------------------------------------------------------
       5. جستجوی زنده در جدول‌ها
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
       6. مغازه — باز/بسته کردن
       ------------------------------------------------------------ */
    window.toggleShop = async function () {
        const result = await post('/panel/api/shop/toggle/');
        if (!result.ok) {
            return toast(result.error || 'عملیات ناموفق بود', true);
        }
        toast(result.is_open ? '✅ مغازه باز شد' : '🔒 مغازه بسته شد');
        setTimeout(() => location.reload(), 650);
    };

    /* ------------------------------------------------------------
       7. درآمد — صفر کردن
       ------------------------------------------------------------ */
    window.resetIncome = async function () {
        if (!confirm('درآمد امروز صفر شود؟')) return;

        const result = await post('/panel/api/income/reset/');
        if (!result.ok) {
            return toast(result.error || 'عملیات ناموفق بود', true);
        }

        const el = $('todayIncome');
        if (el) el.textContent = '0';

        toast('✅ درآمد امروز صفر شد');
        setTimeout(() => location.reload(), 650);
    };

    /* ------------------------------------------------------------
       8. دسته‌بندی‌ها
       ------------------------------------------------------------ */

    /* افزودن دسته‌بندی جدید */
    window.addCategory = async function () {
        const name = $('catName')?.value.trim();
        if (!name) return toast('نام دسته‌بندی را وارد کنید', true);

        const result = await post('/panel/api/category/add/', {name});
        if (!result.ok) {
            return toast(result.error || 'افزودن دسته‌بندی ناموفق بود', true);
        }

        toast('✅ دسته‌بندی اضافه شد');
        setTimeout(() => location.reload(), 550);
    };

    /* حذف دسته‌بندی */
    window.delCategory = async function (id) {
        if (!confirm('این دسته‌بندی حذف شود؟')) return;

        const result = await post(`/panel/api/category/${id}/delete/`);
        if (!result.ok) {
            return toast(result.error || 'حذف انجام نشد', true);
        }

        toast('✅ دسته‌بندی حذف شد');
        setTimeout(() => location.reload(), 550);
    };

    /* باز کردن مودال ویرایش دسته‌بندی */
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

    /* ذخیره ویرایش دسته‌بندی */
    window.saveEditCategory = async function (id) {
        const name = $('editCatName')?.value.trim();
        if (!name) return toast('نام دسته‌بندی الزامی است', true);

        const result = await post(`/panel/api/category/${id}/edit/`, {name});
        if (!result.ok) return toast(result.error || 'ویرایش ناموفق بود', true);

        toast('✅ دسته‌بندی ویرایش شد');
        setTimeout(() => location.reload(), 550);
    };

    /* ------------------------------------------------------------
       9. دستگاه‌ها
       ------------------------------------------------------------ */

    /* افزودن دستگاه جدید */
    window.addDevice = async function () {
        const name = $('devName')?.value.trim();
        const hourly_price = $('devPrice')?.value;
        const category_id = $('devCat')?.value;
        const seat_count = $('devSeats')?.value || 1;

        if (!name) return toast('نام دستگاه را وارد کنید', true);
        if (hourly_price === '' || Number(hourly_price) < 0) {
            return toast('تعرفه معتبر نیست', true);
        }
        if (!Number.isInteger(Number(seat_count)) || Number(seat_count) < 1) {
            return toast('ظرفیت دستگاه باید حداقل یک نفر باشد', true);
        }

        const result = await post('/panel/api/device/add/', {
            name,
            hourly_price,
            category_id,
            seat_count,
        });

        if (!result.ok) {
            return toast(result.error || 'ثبت دستگاه انجام نشد', true);
        }

        toast('✅ دستگاه ثبت شد');
        setTimeout(() => location.reload(), 550);
    };

    /* حذف دستگاه */
    window.delDevice = async function (id) {
        if (!confirm('دستگاه حذف شود؟')) return;

        const result = await post(`/panel/api/device/${id}/delete/`);
        if (!result.ok) {
            return toast(result.error || 'حذف انجام نشد', true);
        }

        toast('✅ دستگاه حذف شد');
        setTimeout(() => location.reload(), 550);
    };

    /* باز کردن مودال ویرایش دستگاه */
    window.editDevice = function (id, name, price, categoryId, seats, isActive) {
        const contentEl = $('modalContent');
        const titleEl = $('modalTitle');
        const modal = $('modal');

        if (titleEl) titleEl.textContent = 'ویرایش دستگاه';

        /* ساخت گزینه‌های دسته‌بندی بر اساس لیست موجود در صفحه */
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
                        <label>قیمت/ساعت</label>
                        <input id="editDevPrice" type="number" min="0" value="${price}">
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
        const is_active = $('editDevActive')?.checked ? '1' : '0';

        if (!name) return toast('نام دستگاه الزامی است', true);

        const result = await post(`/panel/api/device/${id}/edit/`, {
            name,
            category_id,
            hourly_price,
            seat_count,
            is_active,
        });

        if (!result.ok) return toast(result.error || 'ویرایش ناموفق بود', true);

        toast('✅ دستگاه ویرایش شد');
        setTimeout(() => location.reload(), 550);
    };

    /* ------------------------------------------------------------
       10. محصولات بوفه
       ------------------------------------------------------------ */

    /* افزودن محصول جدید */
    window.addProduct = async function () {
        const product_type = $('prodType')?.value || 'cafe';
        const name = $('prodName')?.value.trim();
        const price = $('prodPrice')?.value;
        const stock = $('prodStock')?.value;

        if (!name) return toast('نام محصول را وارد کنید', true);
        if (price === '' || Number(price) < 0) {
            return toast('قیمت محصول معتبر نیست', true);
        }
        if (stock === '' || Number(stock) < 0) {
            return toast('موجودی محصول معتبر نیست', true);
        }

        const result = await post('/panel/api/product/add/', {
            product_type,
            name,
            price,
            stock,
        });

        if (!result.ok) {
            return toast(result.error || 'افزودن محصول انجام نشد', true);
        }

        toast('✅ محصول ثبت شد');
        setTimeout(() => location.reload(), 550);
    };

    /* حذف محصول */
    window.delProduct = async function (id) {
        if (!confirm('محصول حذف شود؟')) return;

        const result = await post(`/panel/api/product/${id}/delete/`);
        if (!result.ok) {
            return toast(result.error || 'حذف انجام نشد', true);
        }

        toast('✅ محصول حذف شد');
        setTimeout(() => location.reload(), 550);
    };

    /* تغییر موجودی محصول */
    window.changeStock = async function (id, delta) {
        const result = await post(`/panel/api/product/${id}/stock/`, {delta});
        if (!result.ok) {
            return toast(result.error || 'تغییر موجودی انجام نشد', true);
        }

        const el = $('stock-' + id);
        if (el) el.textContent = result.stock;

        toast('موجودی به‌روزرسانی شد');
    };

    /* باز کردن مودال ویرایش محصول */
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
                        <label>قیمت</label>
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

    /* ذخیره ویرایش محصول */
    window.saveEditProduct = async function (id) {
        const name = $('editProdName')?.value.trim();
        const product_type = $('editProdType')?.value;
        const price = $('editProdPrice')?.value;
        const stock = $('editProdStock')?.value;
        const is_active = $('editProdActive')?.checked ? '1' : '0';

        if (!name) return toast('نام محصول الزامی است', true);

        const result = await post(`/panel/api/product/${id}/edit/`, {
            name,
            product_type,
            price,
            stock,
            is_active,
        });

        if (!result.ok) return toast(result.error || 'ویرایش ناموفق بود', true);

        toast('✅ محصول ویرایش شد');
        setTimeout(() => location.reload(), 550);
    };

    /* ------------------------------------------------------------
       11. نشست‌ها — شروع
       ------------------------------------------------------------ */
    window.startSession = async function () {
        const device_id = $('sessDev')?.value;
        const hourly_price = $('sessPrice')?.value;
        const player_count = $('sessPlayers')?.value || 1;
        const planned_hours = $('sessHours')?.value;

        if (!device_id) {
            return toast('ابتدا یک دستگاه آزاد انتخاب کنید', true);
        }
        if (hourly_price === '' || Number(hourly_price) < 0) {
            return toast('تعرفه نشست معتبر نیست', true);
        }
        if (!Number.isInteger(Number(player_count)) || Number(player_count) < 1) {
            return toast('تعداد بازیکنان معتبر نیست', true);
        }

        const select = $('sessDev');
        const option = select?.options[select.selectedIndex];
        const maxSeats = Number(option?.dataset.seats || 1);

        if (Number(player_count) > maxSeats) {
            return toast('تعداد بازیکنان از ظرفیت دستگاه بیشتر است', true);
        }

        const result = await post('/panel/api/session/start/', {
            device_id,
            hourly_price,
            player_count,
            planned_hours,
        });

        if (!result.ok) {
            return toast(result.error || 'شروع نشست انجام نشد', true);
        }

        toast('✅ نشست شروع شد');
        setTimeout(() => location.reload(), 550);
    };

    /* ------------------------------------------------------------
       12. مودال جزئیات نشست
       ------------------------------------------------------------ */
    window.openSession = function (id) {
        currentSessionId = id;

        const titleEl = $('modalTitle');
        const contentEl = $('modalContent');
        const modal = $('modal');

        if (titleEl) titleEl.textContent = 'مدیریت نشست شماره ' + id;

        if (contentEl) {
            contentEl.innerHTML = `
                <div class="panel-modal__stats">
                    <div class="panel-stat">
                        <div class="panel-stat__top"><span>هزینه دستگاه</span></div>
                        <strong id="mDeviceCost">—</strong>
                    </div>
                    <div class="panel-stat">
                        <div class="panel-stat__top"><span>هزینه بوفه</span></div>
                        <strong id="mCafeCost">—</strong>
                    </div>
                    <div class="panel-stat">
                        <div class="panel-stat__top"><span>مبلغ کل</span></div>
                        <strong id="mTotalCost">—</strong>
                    </div>
                </div>

                <div class="panel-card">
                    <div class="panel-form-grid" style="grid-template-columns:minmax(0,1fr) 90px auto">
                        <div class="panel-field">
                            <label>محصول سفارش</label>
                            <select id="mProduct">
                                ${window.__productsHtml || ''}
                            </select>
                        </div>
                        <div class="panel-field">
                            <label>تعداد</label>
                            <input id="mQty" type="number" min="1" value="1" inputmode="numeric">
                        </div>
                        <button class="btn btn--primary" type="button" onclick="addItemToSession()">افزودن</button>
                    </div>
                </div>

                <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end">
                    <button class="btn btn--outline" type="button" onclick="endSession()">پایان نشست</button>
                    <button class="btn btn--primary" type="button" onclick="paySession()">ثبت تسویه</button>
                </div>
            `;
        }

        modal?.classList.add('open');
        document.body.style.overflow = 'hidden';
    };

    /* بستن مودال */
    function closeModal() {
        const modal = $('modal');
        if (!modal) return;
        modal.classList.remove('open');
        document.body.style.overflow = '';
    }

    window.closeModal = closeModal;

    // بستن مودال با کلیک روی پس‌زمینه
    $('modal')?.addEventListener('click', (event) => {
        if (event.target.id === 'modal') closeModal();
    });

    /* ------------------------------------------------------------
       13. افزودن محصول به نشست
       ------------------------------------------------------------ */
    window.addItemToSession = async function () {
        const product_id = $('mProduct')?.value;
        const quantity = $('mQty')?.value;

        if (!product_id) return toast('محصولی برای سفارش وجود ندارد', true);
        if (!Number.isInteger(Number(quantity)) || Number(quantity) < 1) {
            return toast('تعداد باید حداقل یک باشد', true);
        }

        const result = await post(`/panel/api/session/${currentSessionId}/add-item/`, {
            product_id,
            quantity,
        });

        if (!result.ok) {
            return toast(result.error || 'ثبت سفارش ناموفق بود', true);
        }
        if (result.queued) return;

        const deviceCostEl = $('mDeviceCost');
        const cafeCostEl = $('mCafeCost');
        const totalCostEl = $('mTotalCost');

        if (deviceCostEl) deviceCostEl.textContent = result.device_cost;
        if (cafeCostEl) cafeCostEl.textContent = result.cafe_cost;
        if (totalCostEl) totalCostEl.textContent = result.total_cost;

        toast('✅ سفارش به نشست اضافه شد');
    };

    /* ------------------------------------------------------------
       14. پایان نشست
       ------------------------------------------------------------ */
    window.endSession = async function () {
        if (!confirm('نشست پایان یابد؟')) return;

        const result = await post(`/panel/api/session/${currentSessionId}/end/`);
        if (!result.ok) {
            return toast(result.error || 'پایان نشست ناموفق بود', true);
        }
        if (result.queued) return;

        const deviceCostEl = $('mDeviceCost');
        const cafeCostEl = $('mCafeCost');
        const totalCostEl = $('mTotalCost');

        if (deviceCostEl) deviceCostEl.textContent = result.device_cost;
        if (cafeCostEl) cafeCostEl.textContent = result.cafe_cost;
        if (totalCostEl) totalCostEl.textContent = result.total_cost;

        toast('✅ نشست پایان یافت');
    };

    /* ------------------------------------------------------------
       15. تسویه نشست
       ------------------------------------------------------------ */
    window.paySession = async function () {
        if (!confirm('تسویه این نشست ثبت شود؟')) return;

        const result = await post(`/panel/api/session/${currentSessionId}/pay/`);
        if (!result.ok) {
            return toast(result.error || 'تسویه انجام نشد', true);
        }
        if (result.queued) return;

        if (result.today_income !== undefined) {
            const el = $('todayIncome');
            if (el) el.textContent = result.today_income;
        }

        toast('✅ تسویه ثبت شد');
        setTimeout(() => location.reload(), 650);
    };

    /* ------------------------------------------------------------
       16. تغییر خودکار تعرفه با انتخاب دستگاه
       ------------------------------------------------------------ */
    function updateSessionDeviceInfo() {
        const select = $('sessDev');
        if (!select) return;

        const option = select.options[select.selectedIndex];
        if (!option) return;

        const price = option.dataset.price;
        const seats = option.dataset.seats;

        const priceEl = $('sessPrice');
        const playersEl = $('sessPlayers');

        if (priceEl) priceEl.value = price || 0;

        if (playersEl) {
            playersEl.max = seats || 1;
            if (Number(playersEl.value || 1) > Number(seats || 1)) {
                playersEl.value = seats || 1;
            }
        }
    }

    $('sessDev')?.addEventListener('change', updateSessionDeviceInfo);
    updateSessionDeviceInfo();

    /* ------------------------------------------------------------
       17. تم روشن/تاریک
       ------------------------------------------------------------ */
    function applyTheme(theme) {
        document.documentElement.dataset.theme = theme;
        try {
            localStorage.setItem('theme', theme);
        } catch (e) { /* localStorage در دسترس نیست */
        }

        // آیکون‌ها
        document.querySelectorAll('[data-theme-icon]').forEach((icon) => {
            icon.textContent = theme === 'dark' ? '☀' : '☾';
        });
    }

    function toggleTheme() {
        const current = document.documentElement.dataset.theme || 'light';
        applyTheme(current === 'dark' ? 'light' : 'dark');
    }

    // اعمال تم ذخیره‌شده (پیش‌فرض: روشن)
    try {
        const savedTheme = localStorage.getItem('theme');
        if (savedTheme === 'dark' || savedTheme === 'light') {
            applyTheme(savedTheme);
        }
    } catch (e) { /* نادیده بگیر */
    }

    $('themeTop')?.addEventListener('click', toggleTheme);
    $('themeSide')?.addEventListener('click', toggleTheme);

    /* ------------------------------------------------------------
       18. وضعیت آنلاین/آفلاین
       ------------------------------------------------------------ */
    function updateNetStatus() {
        const el = $('netStatus');
        if (!el) return;

        if (navigator.onLine) {
            el.textContent = '● آنلاین';
            el.classList.remove('offline');

            // ارسال صف آفلاین در صورت وجود
            if ('serviceWorker' in navigator) {
                navigator.serviceWorker.ready.then((reg) => {
                    if ('sync' in reg) {
                        reg.sync.register('sync-queue').catch(() => {
                        });
                    }
                }).catch(() => {
                });
            }
        } else {
            el.textContent = '● آفلاین';
            el.classList.add('offline');
        }
    }

    window.addEventListener('online', updateNetStatus);
    window.addEventListener('offline', updateNetStatus);
    updateNetStatus();

    /* ------------------------------------------------------------
       19. آپدیت خودکار درآمد هر ۳۰ ثانیه
       ------------------------------------------------------------ */
    async function refreshIncome() {
        if (!navigator.onLine) return;

        try {
            const res = await fetch('/panel/api/today-income/', {
                headers: {'X-Requested-With': 'XMLHttpRequest'},
                credentials: 'same-origin',
            });
            if (!res.ok) return;

            const data = await res.json();
            if (data.ok) {
                const el = $('todayIncome');
                if (el) el.textContent = data.today_income;
            }
        } catch (e) { /* نادیده بگیر */
        }
    }

    setInterval(refreshIncome, 30000);

    /* ------------------------------------------------------------
       20. Service Worker
       ------------------------------------------------------------ */
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/panel/service-worker.js', {scope: '/'})
            .then(() => console.log('Service Worker registered'))
            .catch((err) => console.warn('SW error:', err));

        navigator.serviceWorker.addEventListener('message', (event) => {
            if (!event.data) return;

            if (event.data.type === 'QUEUE_SENT') {
                toast(`✅ ${event.data.sent} درخواست آفلاین ارسال شد`);
                refreshIncome();
            }

            if (event.data.type === 'QUEUE_ERROR') {
                toast('خطا در صف آفلاین: ' + (event.data.message || ''), true);
            }
        });
    }

    /* ------------------------------------------------------------
       21. ذخیره محصولات در متغیر گلوبال برای مودال
       (فقط برای استفاده در openSession)
       ------------------------------------------------------------ */
    const productSource = $('modalProductSource');
    if (productSource) {
        window.__productsHtml = productSource.innerHTML;
    }

})();