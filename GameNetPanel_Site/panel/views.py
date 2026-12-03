# ============================================================
# وارد کردن کتابخانه‌ها و ابزارهای مورد نیاز جنگو
# ============================================================

import os
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.http import JsonResponse, HttpResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from gamenet_info.models import ShopStatus
from .models import (
    DeviceCategory,
    Device,
    CafeProduct,
    Session,
    OrderItem,
    IncomeRecord,
)


# ============================================================
# توابع کمکی عمومی
# این توابع برای جلوگیری از تکرار کد در APIها نوشته شده‌اند.
# ============================================================

def get_my_gamenet(request):
    """
    گیم‌نت متعلق به کاربر واردشده را پیدا می‌کند.

    اگر کاربر هنوز گیم‌نتی ثبت نکرده باشد،
    به جای ایجاد خطا مقدار None برمی‌گرداند.

    از hasattr استفاده می‌کنیم تا:
        - اگر کاربر لاگین نکرده باشد، خطا نده
        - اگر گیم‌نت وجود نداشته باشد، DoesNotExist نده
    """

    # بررسی لاگین بودن کاربر
    if not request.user.is_authenticated:
        return None

    # بررسی وجود رابطه یک‌به‌یک بین کاربر و گیم‌نت
    if hasattr(request.user, 'gamenet'):
        return request.user.gamenet

    return None


def api_error(message, status=400):
    """
    ساخت پاسخ خطای یکسان برای APIها.

    message:
        متن خطا

    status:
        کد وضعیت HTTP
    """

    return JsonResponse(
        {
            'ok': False,
            'error': message,
        },
        status=status
    )


def get_income_total(gamenet, shop_status):
    """
    محاسبه مجموع درآمد از زمان آخرین ریست.

    اگر درآمد قبلاً ریست شده باشد،
    فقط پرداخت‌های بعد از زمان ریست محاسبه می‌شوند.

    در غیر این صورت درآمد امروز محاسبه می‌شود.
    """

    records = IncomeRecord.objects.filter(gamenet=gamenet)

    if shop_status.income_reset_at:
        records = records.filter(
            paid_at__gte=shop_status.income_reset_at
        )
    else:
        records = records.filter(
            paid_at__date=timezone.localdate()
        )

    return records.aggregate(
        total=Sum('amount')
    )['total'] or 0


def parse_positive_int(value, default=0):
    """
    تبدیل مقدار دریافتی از درخواست به عدد صحیح غیرمنفی.

    اگر مقدار نامعتبر باشد یا عدد منفی باشد،
    خطای ValueError ایجاد می‌شود.
    """

    try:
        result = int(value if value not in (None, '') else default)

    except (TypeError, ValueError):
        raise ValueError('مقدار واردشده باید عدد صحیح باشد.')

    if result < 0:
        raise ValueError('مقدار نمی‌تواند منفی باشد.')

    return result


def parse_positive_decimal(value):
    """
    تبدیل مدت رزرو به عدد اعشاری مثبت.

    برای مثال:
        1
        1.5
        2.25

    مقدار خالی به معنی رزرو بدون محدودیت زمانی است.
    """

    if value in (None, ''):
        return None

    try:
        result = Decimal(str(value))

    except (InvalidOperation, TypeError, ValueError):
        raise ValueError('مدت رزرو معتبر نیست.')

    if not result.is_finite() or result <= 0:
        raise ValueError('مدت رزرو باید بیشتر از صفر باشد.')

    return result


# ============================================================
# ویوی اصلی پنل مدیریت گیم‌نت
# ============================================================

@login_required
def panel(request):
    """
    اطلاعات اصلی مورد نیاز صفحه panel.html را آماده می‌کند.

    اطلاعاتی مانند:
        - دستگاه‌ها
        - دستگاه‌های آزاد و مشغول
        - دسته‌بندی‌ها
        - محصولات
        - نشست‌های فعال و تمام‌شده
        - درآمد
        - تاریخچه پرداخت‌ها
    """

    # دریافت گیم‌نت متعلق به کاربر
    gamenet = get_my_gamenet(request)

    # اگر کاربر گیم‌نت نداشته باشد، به صفحه ثبت گیم‌نت منتقل می‌شود.
    if gamenet is None:
        messages.info(
            request,
            'لطفاً اول گیم‌نت خود را ثبت کنید.'
        )
        return redirect('register_gamenet')

    # دریافت یا ایجاد وضعیت مغازه
    shop_status, _ = ShopStatus.objects.get_or_create(
        gamenet=gamenet
    )

    # شناسایی دستگاه‌هایی که نشست فعال دارند
    busy_device_ids = gamenet.sessions.filter(
        ended_at__isnull=True
    ).values_list(
        'device_id',
        flat=True
    )

    # دستگاه‌های مشغول
    busy_devices = gamenet.devices.filter(
        id__in=busy_device_ids
    ).select_related('category')

    # دستگاه‌های آزاد و فعال
    free_devices = gamenet.devices.filter(
        is_active=True
    ).exclude(
        id__in=busy_device_ids
    ).select_related('category')

    # محاسبه مجموع درآمد از آخرین ریست یا ابتدای امروز
    today_income = get_income_total(
        gamenet,
        shop_status
    )

    # دریافت ۲۰ پرداخت آخر
    income_history = IncomeRecord.objects.filter(
        gamenet=gamenet
    ).select_related(
        'session',
        'session__device'
    )[:20]

    # ارسال اطلاعات به قالب اصلی پنل
    return render(
        request,
        'panel.html',
        {
            'gamenet': gamenet,
            'shop_status': shop_status,

            # دسته‌بندی‌های دستگاه‌ها
            'categories': gamenet.categories.all(),

            # تمام دستگاه‌ها
            'devices': gamenet.devices.select_related('category'),

            # دستگاه‌های آزاد و مشغول
            'free_devices': free_devices,
            'busy_devices': busy_devices,

            # محصولات کافه و فروشگاه
            'products': gamenet.products.all(),

            # نشست‌های فعال
            'active_sessions': gamenet.sessions.filter(
                ended_at__isnull=True
            ).select_related('device'),

            # نشست‌های پایان‌یافته
            'finished_sessions': gamenet.sessions.filter(
                ended_at__isnull=False
            ).select_related('device')[:20],

            # درآمد
            'today_income': today_income,
            'income_history': income_history,
        }
    )


# ============================================================
# API: دریافت درآمد امروز
# ============================================================

@login_required
def api_today_income(request):
    """
    مجموع درآمد امروز یا درآمد بعد از آخرین ریست را برمی‌گرداند.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    shop_status, _ = ShopStatus.objects.get_or_create(
        gamenet=gamenet
    )

    total = get_income_total(
        gamenet,
        shop_status
    )

    return JsonResponse({
        'ok': True,
        'today_income': total,
    })


# ============================================================
# API: باز و بسته کردن مغازه
# ============================================================

@login_required
@require_POST
def api_toggle_shop(request):
    """
    وضعیت باز یا بسته بودن مغازه را تغییر می‌دهد.

    اگر مغازه باز شود، زمان باز شدن نیز ذخیره می‌شود.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    shop_status, _ = ShopStatus.objects.get_or_create(
        gamenet=gamenet
    )

    # تغییر وضعیت مغازه
    shop_status.is_open = not shop_status.is_open

    # اگر مغازه باز شده باشد، زمان باز شدن ثبت می‌شود.
    if shop_status.is_open:
        shop_status.opened_at = timezone.now()

    shop_status.save()

    return JsonResponse({
        'ok': True,
        'is_open': shop_status.is_open,
        'opened_at': (
            shop_status.opened_at.strftime('%H:%M')
            if shop_status.opened_at
            else ''
        ),
    })


# ============================================================
# API: ریست درآمد
# ============================================================

@login_required
@require_POST
def api_reset_income(request):
    """
    زمان ریست درآمد را ذخیره می‌کند.

    رکوردهای قبلی حذف نمی‌شوند؛
    فقط در محاسبه درآمد جاری لحاظ نخواهند شد.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    shop_status, _ = ShopStatus.objects.get_or_create(
        gamenet=gamenet
    )

    shop_status.income_reset_at = timezone.now()
    shop_status.save()

    return JsonResponse({
        'ok': True,
        'today_income': 0,
    })


# ============================================================
# API: دریافت تاریخچه درآمد
# ============================================================

@login_required
def api_income_history(request):
    """
    حداکثر ۱۰۰ رکورد آخر درآمد را به صورت JSON برمی‌گرداند.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    records = IncomeRecord.objects.filter(
        gamenet=gamenet
    ).select_related(
        'session',
        'session__device'
    )[:100]

    data = [
        {
            'amount': record.amount,
            'device_cost': record.device_cost,
            'cafe_cost': record.cafe_cost,
            'paid_at': record.paid_at.strftime('%Y/%m/%d %H:%M'),
            'description': record.description,
        }
        for record in records
    ]

    return JsonResponse({
        'ok': True,
        'records': data,
    })


# ============================================================
# API: ایجاد دسته‌بندی دستگاه
# ============================================================

@login_required
@require_POST
def api_add_category(request):
    """
    یک دسته‌بندی جدید برای گیم‌نت کاربر ایجاد می‌کند.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    name = request.POST.get('name', '').strip()

    # بررسی خالی نبودن نام
    if not name:
        return api_error('نام دسته‌بندی الزامی است.')

    # جلوگیری از ثبت نام تکراری در یک گیم‌نت
    if gamenet.categories.filter(name=name).exists():
        return api_error('این دسته‌بندی قبلاً وجود دارد.')

    category = DeviceCategory.objects.create(
        gamenet=gamenet,
        name=name
    )

    return JsonResponse({
        'ok': True,
        'id': category.pk,
        'name': category.name,
    })


# ============================================================
# API: حذف دسته‌بندی دستگاه
# ============================================================

@login_required
@require_POST
def api_delete_category(request, pk):
    """
    دسته‌بندی انتخاب‌شده را حذف می‌کند.

    چون ارتباط دسته‌بندی با دستگاه‌ها SET_NULL است،
    دستگاه‌های مربوطه حذف نمی‌شوند و فقط دسته‌بندی آن‌ها خالی می‌شود.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    category = get_object_or_404(
        DeviceCategory,
        pk=pk,
        gamenet=gamenet
    )

    category.delete()

    return JsonResponse({
        'ok': True,
    })


# ============================================================
# API: ویرایش دسته‌بندی دستگاه
# ============================================================

@login_required
@require_POST
def api_edit_category(request, pk):
    """
    نام دسته‌بندی انتخاب‌شده را ویرایش می‌کند.

    فقط نام قابل تغییر است.
    نام جدید باید در همان گیم‌نت یکتا باشد.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    category = get_object_or_404(
        DeviceCategory,
        pk=pk,
        gamenet=gamenet
    )

    name = request.POST.get('name', '').strip()

    if not name:
        return api_error('نام دسته‌بندی الزامی است.')

    # جلوگیری از نام تکراری (به‌جز خودِ همین دسته‌بندی)
    if gamenet.categories.filter(name=name).exclude(pk=category.pk).exists():
        return api_error('دسته‌بندی دیگری با این نام وجود دارد.')

    category.name = name
    category.save()

    return JsonResponse({
        'ok': True,
        'id': category.pk,
        'name': category.name,
    })


# ============================================================
# API: ایجاد دستگاه یا کنسول جدید
# ============================================================

@login_required
@require_POST
def api_add_device(request):
    """
    دستگاه جدیدی برای گیم‌نت ثبت می‌کند.

    اطلاعات قابل دریافت:
        name          : نام دستگاه
        hourly_price  : قیمت هر ساعت
        category_id   : شناسه دسته‌بندی
        seat_count    : ظرفیت نفرات
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    name = request.POST.get('name', '').strip()

    # بررسی اطلاعات عددی
    try:
        price = parse_positive_int(
            request.POST.get('hourly_price', 0)
        )

        seat_count = parse_positive_int(
            request.POST.get('seat_count', 1),
            default=1
        )

    except ValueError as error:
        return api_error(str(error))

    category_id = request.POST.get('category_id') or None

    # بررسی نام دستگاه
    if not name:
        return api_error('نام دستگاه الزامی است.')

    # ظرفیت دستگاه باید حداقل یک نفر باشد.
    if seat_count < 1:
        return api_error('ظرفیت دستگاه باید حداقل یک نفر باشد.')

    # جلوگیری از ثبت دستگاه تکراری
    if gamenet.devices.filter(name=name).exists():
        return api_error('این دستگاه قبلاً ثبت شده است.')

    # بررسی تعلق دسته‌بندی به گیم‌نت جاری
    category = None

    if category_id:
        category = get_object_or_404(
            DeviceCategory,
            pk=category_id,
            gamenet=gamenet
        )

    # ایجاد دستگاه
    device = Device.objects.create(
        gamenet=gamenet,
        name=name,
        hourly_price=price,
        category=category,
        seat_count=seat_count,
    )

    return JsonResponse({
        'ok': True,
        'id': device.pk,
        'name': device.name,
        'hourly_price': device.hourly_price,
        'seat_count': device.seat_count,
        'category': (
            device.category.name
            if device.category
            else '—'
        ),
    })


# ============================================================
# API: حذف دستگاه
# ============================================================

@login_required
@require_POST
def api_delete_device(request, pk):
    """
    دستگاه انتخاب‌شده را حذف می‌کند.

    دستگاه فقط متعلق به گیم‌نت کاربر جاری قابل حذف است.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    device = get_object_or_404(
        Device,
        pk=pk,
        gamenet=gamenet
    )

    # جلوگیری از حذف دستگاه دارای نشست فعال
    if device.sessions.filter(ended_at__isnull=True).exists():
        return api_error(
            'ابتدا نشست فعال این دستگاه را پایان دهید.'
        )

    device.delete()

    return JsonResponse({
        'ok': True,
    })


# ============================================================
# API: ویرایش دستگاه
# ============================================================

@login_required
@require_POST
def api_edit_device(request, pk):
    """
    دستگاه انتخاب‌شده را ویرایش می‌کند.

    فیلدهای قابل ویرایش:
        name          : نام دستگاه
        hourly_price  : قیمت هر ساعت
        category_id   : شناسه دسته‌بندی (یا خالی برای بدون دسته)
        seat_count    : ظرفیت نفرات
        is_active     : فعال یا غیرفعال بودن
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    device = get_object_or_404(
        Device,
        pk=pk,
        gamenet=gamenet
    )

    # ----- خواندن فیلدها -----
    name = request.POST.get('name', '').strip()

    if not name:
        return api_error('نام دستگاه الزامی است.')

    # بررسی نام تکراری (به‌جز خودِ همین دستگاه)
    if gamenet.devices.filter(name=name).exclude(pk=device.pk).exists():
        return api_error('دستگاه دیگری با این نام وجود دارد.')

    try:
        price = parse_positive_int(
            request.POST.get('hourly_price', device.hourly_price)
        )

        seat_count = parse_positive_int(
            request.POST.get('seat_count', device.seat_count),
            default=1
        )

    except ValueError as error:
        return api_error(str(error))

    if seat_count < 1:
        return api_error('ظرفیت دستگاه باید حداقل یک نفر باشد.')

    # ----- دسته‌بندی -----
    category_id = request.POST.get('category_id') or None
    category = None

    if category_id:
        category = get_object_or_404(
            DeviceCategory,
            pk=category_id,
            gamenet=gamenet
        )

    # ----- وضعیت فعال -----
    is_active = request.POST.get('is_active', '1') in ('1', 'true', 'on')

    # ----- ذخیره تغییرات -----
    device.name = name
    device.hourly_price = price
    device.seat_count = seat_count
    device.category = category
    device.is_active = is_active
    device.save()

    return JsonResponse({
        'ok': True,
        'id': device.pk,
        'name': device.name,
    })


# ============================================================
# API: افزودن محصول کافه یا فروشگاه
# ============================================================

@login_required
@require_POST
def api_add_product(request):
    """
    محصول جدیدی به فهرست محصولات گیم‌نت اضافه می‌کند.

    اطلاعات قابل دریافت:
        name         : نام محصول
        price        : قیمت
        stock        : موجودی
        product_type : نوع محصول (cafe یا grocery)

    اگر نوع محصول ارسال نشود، به صورت پیش‌فرض کافه در نظر گرفته می‌شود.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    name = request.POST.get('name', '').strip()

    # بررسی قیمت و موجودی
    try:
        price = parse_positive_int(
            request.POST.get('price', 0)
        )

        stock = parse_positive_int(
            request.POST.get('stock', 0)
        )

    except ValueError as error:
        return api_error(str(error))

    # دریافت نوع محصول
    product_type = request.POST.get(
        'product_type',
        CafeProduct.ProductType.CAFE
    )

    # فقط دو نوع تعریف‌شده در مدل پذیرفته می‌شوند.
    valid_types = [
        choice[0]
        for choice in CafeProduct.ProductType.choices
    ]

    if product_type not in valid_types:
        return api_error('نوع محصول معتبر نیست.')

    if not name:
        return api_error('نام محصول الزامی است.')

    # محدودیت نام تکراری مطابق ساختار فعلی مدل
    if gamenet.products.filter(name=name).exists():
        return api_error('این محصول قبلاً ثبت شده است.')

    product = CafeProduct.objects.create(
        gamenet=gamenet,
        name=name,
        price=price,
        stock=stock,
        product_type=product_type,
    )

    return JsonResponse({
        'ok': True,
        'id': product.pk,
        'name': product.name,
        'price': product.price,
        'stock': product.stock,
        'product_type': product.product_type,
    })


# ============================================================
# API: حذف محصول
# ============================================================

@login_required
@require_POST
def api_delete_product(request, pk):
    """
    محصول انتخاب‌شده را حذف می‌کند.

    سفارش‌های قبلی به دلیل SET_NULL شدن ارتباط محصول
    همچنان باقی می‌مانند و نام ذخیره‌شده محصول حفظ می‌شود.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    product = get_object_or_404(
        CafeProduct,
        pk=pk,
        gamenet=gamenet
    )

    product.delete()

    return JsonResponse({
        'ok': True,
    })


# ============================================================
# API: ویرایش محصول
# ============================================================

@login_required
@require_POST
def api_edit_product(request, pk):
    """
    محصول انتخاب‌شده را ویرایش می‌کند.

    فیلدهای قابل ویرایش:
        name         : نام محصول
        price        : قیمت
        stock        : موجودی
        product_type : نوع محصول (cafe یا grocery)
        is_active    : فعال یا غیرفعال بودن
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    product = get_object_or_404(
        CafeProduct,
        pk=pk,
        gamenet=gamenet
    )

    name = request.POST.get('name', '').strip()

    if not name:
        return api_error('نام محصول الزامی است.')

    # بررسی نام تکراری (به‌جز خودِ همین محصول)
    if gamenet.products.filter(name=name).exclude(pk=product.pk).exists():
        return api_error('محصول دیگری با این نام وجود دارد.')

    try:
        price = parse_positive_int(
            request.POST.get('price', product.price)
        )

        stock = parse_positive_int(
            request.POST.get('stock', product.stock)
        )

    except ValueError as error:
        return api_error(str(error))

    # ----- نوع محصول -----
    product_type = request.POST.get('product_type', product.product_type)
    valid_types = [c[0] for c in CafeProduct.ProductType.choices]

    if product_type not in valid_types:
        return api_error('نوع محصول معتبر نیست.')

    # ----- وضعیت فعال -----
    is_active = request.POST.get('is_active', '1') in ('1', 'true', 'on')

    # ----- ذخیره تغییرات -----
    product.name = name
    product.price = price
    product.stock = stock
    product.product_type = product_type
    product.is_active = is_active
    product.save()

    return JsonResponse({
        'ok': True,
        'id': product.pk,
        'name': product.name,
    })


# ============================================================
# API: تغییر موجودی محصول
# ============================================================

@login_required
@require_POST
def api_update_stock(request, pk):
    """
    موجودی محصول را به اندازه delta تغییر می‌دهد.

    مثال:
        delta = 5   افزایش موجودی به اندازه ۵
        delta = -2  کاهش موجودی به اندازه ۲
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    product = get_object_or_404(
        CafeProduct,
        pk=pk,
        gamenet=gamenet
    )

    try:
        delta = int(request.POST.get('delta', 0))

    except (TypeError, ValueError):
        return api_error('مقدار تغییر موجودی معتبر نیست.')

    new_stock = product.stock + delta

    # موجودی نباید منفی شود.
    if new_stock < 0:
        return api_error(
            'موجودی محصول نمی‌تواند منفی شود.'
        )

    product.stock = new_stock
    product.save(update_fields=['stock'])

    return JsonResponse({
        'ok': True,
        'stock': product.stock,
    })


# ============================================================
# API: شروع نشست بازی
# ============================================================

@login_required
@require_POST
def api_session_start(request):
    """
    یک نشست جدید برای دستگاه ایجاد می‌کند.

    اطلاعات اختیاری:
        hourly_price : قیمت ساعتی اختصاصی نشست
        player_count : تعداد بازیکنان
        planned_hours: مدت رزرو به ساعت

    اگر قیمت اختصاصی ارسال نشود،
    قیمت فعلی دستگاه برای نشست ذخیره می‌شود.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    device_id = request.POST.get('device_id')

    if not device_id:
        return api_error('دستگاه انتخاب نشده است.')

    device = get_object_or_404(
        Device,
        pk=device_id,
        gamenet=gamenet
    )

    # دستگاه غیرفعال نباید نشست جدید بگیرد.
    if not device.is_active:
        return api_error('این دستگاه غیرفعال است.')

    # جلوگیری از شروع هم‌زمان چند نشست برای یک دستگاه
    if device.sessions.filter(ended_at__isnull=True).exists():
        return api_error('این دستگاه نشست فعال دارد.')

    # دریافت تعداد بازیکنان
    try:
        player_count = parse_positive_int(
            request.POST.get('player_count', 1),
            default=1
        )

        # اگر قیمت ارسال نشده باشد از قیمت دستگاه استفاده می‌شود.
        hourly_price = parse_positive_int(
            request.POST.get(
                'hourly_price',
                device.hourly_price
            ),
            default=device.hourly_price
        )

        planned_hours = parse_positive_decimal(
            request.POST.get('planned_hours')
        )

    except ValueError as error:
        return api_error(str(error))

    # تعداد بازیکنان باید حداقل یک نفر باشد.
    if player_count < 1:
        return api_error(
            'تعداد بازیکنان باید حداقل یک نفر باشد.'
        )

    # بررسی ظرفیت دستگاه
    if player_count > device.seat_count:
        return api_error(
            f'ظرفیت این دستگاه حداکثر {device.seat_count} نفر است.'
        )

    # ایجاد نشست با ذخیره قیمت و تعداد بازیکنان
    session = Session.objects.create(
        gamenet=gamenet,
        device=device,
        hourly_price=hourly_price,
        player_count=player_count,
        planned_hours=planned_hours,
    )

    return JsonResponse({
        'ok': True,
        'id': session.pk,
        'device_name': device.name,
        'started_at': session.started_at.strftime('%H:%M'),
        'hourly_price': session.effective_hourly_price(),
        'player_count': session.player_count,
        'planned_hours': (
            str(session.planned_hours)
            if session.planned_hours is not None
            else None
        ),
    })


# ============================================================
# API: پایان دادن به نشست
# ============================================================

@login_required
@require_POST
def api_session_end(request, pk):
    """
    زمان پایان نشست را ثبت می‌کند.

    اگر نشست قبلاً پایان یافته باشد،
    زمان پایان قبلی تغییر نمی‌کند.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    session = get_object_or_404(
        Session,
        pk=pk,
        gamenet=gamenet
    )

    # ثبت زمان پایان فقط در صورت فعال بودن نشست
    if session.ended_at is None:
        session.ended_at = timezone.now()
        session.save(update_fields=['ended_at'])

    # محاسبه هزینه‌های نشست
    device_cost = session.device_cost()
    cafe_cost = session.cafe_cost()
    total_cost = session.total_cost()

    return JsonResponse({
        'ok': True,
        'ended_at': session.ended_at.strftime('%H:%M'),
        'device_cost': device_cost,
        'cafe_cost': cafe_cost,
        'total_cost': total_cost,
    })


# ============================================================
# API: افزودن محصول به صورتحساب نشست
# ============================================================

@login_required
@require_POST
def api_add_item(request, pk):
    """
    محصول انتخاب‌شده را به صورتحساب نشست اضافه می‌کند.

    هم‌زمان:
        - موجودی محصول کم می‌شود.
        - سفارش در OrderItem ذخیره می‌شود.
        - قیمت واحد محصول هنگام سفارش ثبت می‌شود.

    عملیات داخل تراکنش دیتابیس انجام می‌شود تا
    در صورت بروز خطا، تغییرات ناقص باقی نمانند.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    session = get_object_or_404(
        Session,
        pk=pk,
        gamenet=gamenet
    )

    product_id = request.POST.get('product_id')

    if not product_id:
        return api_error('محصول انتخاب نشده است.')

    try:
        quantity = parse_positive_int(
            request.POST.get('quantity', 1),
            default=1
        )

    except ValueError as error:
        return api_error(str(error))

    if quantity < 1:
        return api_error('تعداد سفارش باید حداقل یک عدد باشد.')

    try:
        with transaction.atomic():

            # قفل کردن محصول هنگام تغییر موجودی
            product = get_object_or_404(
                CafeProduct.objects.select_for_update(),
                pk=product_id,
                gamenet=gamenet
            )

            # محصول غیرفعال قابل سفارش نیست.
            if not product.is_active:
                return api_error('این محصول غیرفعال است.')

            # بررسی موجودی
            if product.stock < quantity:
                return api_error('موجودی محصول کافی نیست.')

            # ایجاد سفارش یا افزایش تعداد سفارش قبلی
            item, created = OrderItem.objects.get_or_create(
                session=session,
                product=product,
                defaults={
                    'product_name': product.name,
                    'quantity': quantity,
                    'unit_price': product.price,
                }
            )

            # اگر محصول قبلاً در این نشست سفارش داده شده باشد،
            # تعداد آن افزایش پیدا می‌کند.
            if not created:
                item.quantity += quantity

                if not item.product_name:
                    item.product_name = product.name

                item.save()

            # کم کردن موجودی محصول
            product.stock -= quantity
            product.save(update_fields=['stock'])

    except Exception:
        # خطاهای پیش‌بینی‌نشده توسط تراکنش برگردانده می‌شوند.
        raise

    return JsonResponse({
        'ok': True,
        'cafe_cost': session.cafe_cost(),
        'device_cost': session.device_cost(),
        'total_cost': session.total_cost(),
        'stock_left': product.stock,
    })


# ============================================================
# API: حذف محصول از صورتحساب نشست
# ============================================================

@login_required
@require_POST
def api_delete_item(request, pk):
    """
    سفارش را از صورتحساب حذف می‌کند.

    اگر محصول هنوز وجود داشته باشد،
    تعداد حذف‌شده دوباره به موجودی برگردانده می‌شود.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    item = get_object_or_404(
        OrderItem,
        pk=pk,
        session__gamenet=gamenet
    )

    session = item.session

    with transaction.atomic():

        # اگر محصول حذف نشده باشد، موجودی آن را برمی‌گردانیم.
        if item.product_id:

            product = CafeProduct.objects.select_for_update().filter(
                pk=item.product_id,
                gamenet=gamenet
            ).first()

            if product:
                product.stock += item.quantity
                product.save(update_fields=['stock'])

        # حذف سفارش
        item.delete()

    return JsonResponse({
        'ok': True,
        'cafe_cost': session.cafe_cost(),
        'device_cost': session.device_cost(),
        'total_cost': session.total_cost(),
    })


# ============================================================
# API: تسویه و ثبت درآمد نشست
# ============================================================

@login_required
@require_POST
def api_pay(request, pk):
    """
    نشست را پایان می‌دهد و مبلغ آن را تسویه می‌کند.

    مراحل:
        ۱. دریافت نشست متعلق به گیم‌نت کاربر
        ۲. ثبت زمان پایان در صورت فعال بودن نشست
        ۳. علامت‌گذاری نشست به عنوان پرداخت‌شده
        ۴. ثبت تاریخچه درآمد
        ۵. محاسبه مجموع درآمد جاری

    از get_or_create استفاده شده تا برای یک نشست
    رکورد درآمد تکراری ساخته نشود.
    """

    gamenet = get_my_gamenet(request)

    if gamenet is None:
        return api_error('گیم‌نت یافت نشد.', 404)

    with transaction.atomic():

        # قفل نشست برای جلوگیری از تسویه هم‌زمان
        session = get_object_or_404(
            Session.objects.select_for_update(),
            pk=pk,
            gamenet=gamenet
        )

        # محاسبه هزینه‌ها پس از تعیین زمان پایان
        if session.ended_at is None:
            session.ended_at = timezone.now()

        session.is_paid = True

        session.save(
            update_fields=[
                'ended_at',
                'is_paid',
            ]
        )

        device_cost = session.device_cost()
        cafe_cost = session.cafe_cost()
        total_cost = device_cost + cafe_cost

        # ثبت درآمد فقط در صورت نبود رکورد قبلی
        IncomeRecord.objects.get_or_create(
            session=session,
            defaults={
                'gamenet': gamenet,
                'amount': total_cost,
                'device_cost': device_cost,
                'cafe_cost': cafe_cost,
                'description': f'تسویه {session.device.name}',
            }
        )

    # دریافت وضعیت مغازه برای محاسبه درآمد جاری
    shop_status, _ = ShopStatus.objects.get_or_create(
        gamenet=gamenet
    )

    today_income = get_income_total(
        gamenet,
        shop_status
    )

    return JsonResponse({
        'ok': True,
        'total_cost': total_cost,
        'device_cost': device_cost,
        'cafe_cost': cafe_cost,
        'today_income': today_income,
    })


# ============================================================
# سرو کردن فایل Service Worker
#
# فایل sw.js از مسیر static/js خوانده می‌شود.
# هدر Service-Worker-Allowed باعث می‌شود مرورگر
# اجازه استفاده از scope ریشه سایت را داشته باشد.
# ============================================================

def service_worker(request):
    # مسیر واقعی فایل Service Worker
    sw_path = os.path.join(
        settings.BASE_DIR,
        'static',
        'js',
        'sw.js'
    )

    # اگر فایل وجود نداشته باشد، پاسخ 404 ارسال می‌شود.
    if not os.path.isfile(sw_path):
        raise Http404('فایل Service Worker پیدا نشد.')

    # خواندن محتوای فایل جاوااسکریپت
    with open(sw_path, 'r', encoding='utf-8') as file:
        content = file.read()

    # ارسال فایل با نوع محتوای JavaScript
    response = HttpResponse(
        content,
        content_type='application/javascript'
    )

    # اجازه استفاده از Service Worker در scope ریشه سایت
    response['Service-Worker-Allowed'] = '/'

    return response
