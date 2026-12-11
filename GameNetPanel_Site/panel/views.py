# ============================================================
# وارد کردن کتابخانه‌ها و ابزارهای مورد نیاز جنگو
# ============================================================
import os                                         # برای مسیر فایل Service Worker
from decimal import Decimal, InvalidOperation     # برای تبدیل عدد اعشاری
from django.conf import settings                  # تنظیمات پروژه
from django.contrib import messages               # پیام‌های سیستم
from django.contrib.auth.decorators import login_required  # الزام لاگین
from django.db import transaction                 # تراکنش دیتابیس
from django.db.models import Sum                  # جمع‌زدن
from django.http import JsonResponse, HttpResponse, Http404  # پاسخ‌های HTTP
from django.shortcuts import render, redirect, get_object_or_404  # ابزار ویو
from django.utils import timezone                 # زمان فعلی
from django.views.decorators.http import require_POST  # فقط POST
from gamenet_info.models import ShopStatus        # مدل وضعیت مغازه
from .models import (                             # مدل‌های همین اپ
    DeviceCategory,                               # مدل دسته‌بندی
    Device,                                       # مدل دستگاه
    CafeProduct,                                  # مدل محصول
    Session,                                      # مدل نشست
    OrderItem,                                    # مدل سفارش
    IncomeRecord,                                 # مدل درآمد
)


# ============================================================
# توابع کمکی عمومی
# ============================================================

def get_my_gamenet(request):                      # گیم‌نت کاربر جاری
    if not request.user.is_authenticated:         # اگر لاگین نیست
        return None                               # هیچ
    if hasattr(request.user, 'gamenet'):          # اگر گیم‌نت دارد
        return request.user.gamenet               # برگردان
    return None                                   # وگرنه هیچ


def api_error(message, status=400):               # پاسخ خطای API
    return JsonResponse(                          # ساخت JSON
        {'ok': False, 'error': message},          # بدنه خطا
        status=status                             # کد وضعیت
    )


def get_income_total(gamenet, shop_status):       # مجموع درآمد
    records = IncomeRecord.objects.filter(gamenet=gamenet)  # رکوردهای گیم‌نت
    if shop_status.income_reset_at:               # اگر ریست شده
        records = records.filter(                 # فقط بعد از ریست
            paid_at__gte=shop_status.income_reset_at
        )
    else:                                         # اگر ریست نشده
        records = records.filter(                 # فقط امروز
            paid_at__date=timezone.localdate()
        )
    return records.aggregate(                     # جمع مبلغ
        total=Sum('amount')
    )['total'] or 0                               # اگر خالی بود صفر


def parse_positive_int(value, default=0):         # تبدیل به عدد صحیح غیرمنفی
    try:                                          # تلاش
        result = int(value if value not in (None, '') else default)  # تبدیل
    except (TypeError, ValueError):               # اگر خطا
        raise ValueError('مقدار واردشده باید عدد صحیح باشد.')  # خطا
    if result < 0:                                # اگر منفی بود
        raise ValueError('مقدار نمی‌تواند منفی باشد.')  # خطا
    return result                                 # برگردان


def parse_positive_decimal(value):                # تبدیل به عدد اعشاری مثبت
    if value in (None, ''):                       # اگر خالی بود
        return None                               # هیچ
    try:                                          # تلاش
        result = Decimal(str(value))              # تبدیل
    except (InvalidOperation, TypeError, ValueError):  # اگر خطا
        raise ValueError('مدت رزرو معتبر نیست.')  # خطا
    if not result.is_finite() or result <= 0:     # اگر صفر یا نامعتبر
        raise ValueError('مدت رزرو باید بیشتر از صفر باشد.')  # خطا
    return result                                 # برگردان


# ============================================================
# ویوی اصلی پنل
# ============================================================
@login_required                                   # نیاز به لاگین
def panel(request):                               # ویو پنل
    gamenet = get_my_gamenet(request)             # گیم‌نت کاربر
    if gamenet is None:                           # اگر ندارد
        messages.info(request, 'لطفاً اول گیم‌نت خود را ثبت کنید.')  # پیام
        return redirect('register_gamenet')       # به ثبت‌نام
    shop_status, _ = ShopStatus.objects.get_or_create(gamenet=gamenet)  # وضعیت مغازه
    busy_device_ids = gamenet.sessions.filter(    # دستگاه‌های مشغول
        ended_at__isnull=True
    ).values_list('device_id', flat=True)
    busy_devices = gamenet.devices.filter(        # کوئری دستگاه‌های مشغول
        id__in=busy_device_ids
    ).select_related('category')
    free_devices = gamenet.devices.filter(        # دستگاه‌های آزاد
        is_active=True
    ).exclude(
        id__in=busy_device_ids
    ).select_related('category')
    today_income = get_income_total(gamenet, shop_status)  # درآمد امروز
    income_history = IncomeRecord.objects.filter(  # تاریخچه درآمد
        gamenet=gamenet
    ).select_related(
        'session', 'session__device'
    )[:20]
    return render(request, 'panel.html', {        # رندر قالب
        'gamenet': gamenet,                       # گیم‌نت
        'shop_status': shop_status,               # وضعیت مغازه
        'categories': gamenet.categories.all(),   # دسته‌بندی‌ها
        'devices': gamenet.devices.select_related('category'),  # دستگاه‌ها
        'free_devices': free_devices,             # دستگاه‌های آزاد
        'busy_devices': busy_devices,             # دستگاه‌های مشغول
        'products': gamenet.products.all(),       # محصولات
        'active_sessions': gamenet.sessions.filter(  # نشست‌های فعال
            ended_at__isnull=True
        ).select_related('device'),
        'finished_sessions': gamenet.sessions.filter(  # نشست‌های پایان‌یافته
            ended_at__isnull=False
        ).select_related('device')[:20],
        'today_income': today_income,             # درآمد امروز
        'income_history': income_history,         # تاریخچه درآمد
    })


# ============================================================
# API: درآمد امروز
# ============================================================
@login_required                                   # نیاز به لاگین
def api_today_income(request):                    # ویو درآمد امروز
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    shop_status, _ = ShopStatus.objects.get_or_create(gamenet=gamenet)  # وضعیت
    total = get_income_total(gamenet, shop_status)  # محاسبه
    return JsonResponse({'ok': True, 'today_income': total})  # پاسخ


# ============================================================
# API: باز/بسته کردن مغازه
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_toggle_shop(request):                     # ویو تغییر وضعیت
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    shop_status, _ = ShopStatus.objects.get_or_create(gamenet=gamenet)  # وضعیت
    shop_status.is_open = not shop_status.is_open  # تغییر وضعیت
    if shop_status.is_open:                       # اگر باز شد
        shop_status.opened_at = timezone.now()    # زمان ثبت
    shop_status.save()                            # ذخیره
    return JsonResponse({                         # پاسخ
        'ok': True,
        'is_open': shop_status.is_open,
        'opened_at': (
            shop_status.opened_at.strftime('%H:%M')
            if shop_status.opened_at else ''
        ),
    })


# ============================================================
# API: ریست درآمد
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_reset_income(request):                    # ویو ریست
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    shop_status, _ = ShopStatus.objects.get_or_create(gamenet=gamenet)  # وضعیت
    shop_status.income_reset_at = timezone.now()  # زمان ریست
    shop_status.save()                            # ذخیره
    return JsonResponse({'ok': True, 'today_income': 0})  # پاسخ


# ============================================================
# API: تاریخچه درآمد
# ============================================================
@login_required                                   # نیاز به لاگین
def api_income_history(request):                  # ویو تاریخچه
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    records = IncomeRecord.objects.filter(        # رکوردها
        gamenet=gamenet
    ).select_related('session', 'session__device')[:100]
    data = [                                      # ساخت لیست
        {
            'amount': record.amount,
            'device_cost': record.device_cost,
            'cafe_cost': record.cafe_cost,
            'paid_at': record.paid_at.strftime('%Y/%m/%d %H:%M'),
            'description': record.description,
        }
        for record in records                     # برای هر رکورد
    ]
    return JsonResponse({'ok': True, 'records': data})  # پاسخ


# ============================================================
# API: افزودن دسته‌بندی
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_add_category(request):                    # ویو افزودن دسته
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    name = request.POST.get('name', '').strip()   # نام دسته
    if not name:                                  # اگر خالی
        return api_error('نام دسته‌بندی الزامی است.')  # خطا
    if gamenet.categories.filter(name=name).exists():  # اگر تکراری
        return api_error('این دسته‌بندی قبلاً وجود دارد.')  # خطا
    category = DeviceCategory.objects.create(     # ساخت
        gamenet=gamenet, name=name
    )
    return JsonResponse({                         # پاسخ
        'ok': True, 'id': category.pk, 'name': category.name
    })


# ============================================================
# API: حذف دسته‌بندی
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_delete_category(request, pk):             # ویو حذف دسته
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    category = get_object_or_404(                 # دریافت یا ۴۰۴
        DeviceCategory, pk=pk, gamenet=gamenet
    )
    category.delete()                             # حذف
    return JsonResponse({'ok': True})             # پاسخ


# ============================================================
# API: ویرایش دسته‌بندی
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_edit_category(request, pk):               # ویو ویرایش دسته
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    category = get_object_or_404(                 # دریافت
        DeviceCategory, pk=pk, gamenet=gamenet
    )
    name = request.POST.get('name', '').strip()   # نام جدید
    if not name:                                  # اگر خالی
        return api_error('نام دسته‌بندی الزامی است.')  # خطا
    if gamenet.categories.filter(name=name).exclude(pk=category.pk).exists():  # تکراری
        return api_error('دسته‌بندی دیگری با این نام وجود دارد.')  # خطا
    category.name = name                          # تغییر نام
    category.save()                               # ذخیره
    return JsonResponse({                         # پاسخ
        'ok': True, 'id': category.pk, 'name': category.name
    })


# ============================================================
# API: افزودن دستگاه جدید (با ساعت و دقیقه پایه)
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_add_device(request):                      # ویو افزودن دستگاه
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    name = request.POST.get('name', '').strip()   # نام دستگاه
    try:                                          # تلاش تبدیل اعداد
        price = parse_positive_int(request.POST.get('hourly_price', 0))  # قیمت
        seat_count = parse_positive_int(          # ظرفیت
            request.POST.get('seat_count', 1), default=1
        )
        base_hours = parse_positive_int(          # ساعت پایه
            request.POST.get('price_base_hours', 1), default=1
        )
        base_minutes = parse_positive_int(        # دقیقه پایه
            request.POST.get('price_base_minutes', 0), default=0
        )
    except ValueError as error:                   # اگر خطا
        return api_error(str(error))              # خطا
    category_id = request.POST.get('category_id') or None  # شناسه دسته
    if not name:                                  # اگر نام خالی
        return api_error('نام دستگاه الزامی است.')  # خطا
    if seat_count < 1:                            # اگر ظرفیت نامعتبر
        return api_error('ظرفیت دستگاه باید حداقل یک نفر باشد.')  # خطا
    if base_minutes > 59:                         # اگر دقیقه بیش از ۵۹
        return api_error('دقیقه پایه باید بین ۰ تا ۵۹ باشد.')  # خطا
    if base_hours * 60 + base_minutes <= 0:       # اگر مدت پایه صفر
        return api_error('مدت پایه (ساعت + دقیقه) باید بیشتر از صفر باشد.')  # خطا
    if gamenet.devices.filter(name=name).exists():  # اگر تکراری
        return api_error('این دستگاه قبلاً ثبت شده است.')  # خطا
    category = None                               # دسته پیش‌فرض
    if category_id:                               # اگر دسته انتخاب شده
        category = get_object_or_404(             # دریافت
            DeviceCategory, pk=category_id, gamenet=gamenet
        )
    device = Device.objects.create(               # ساخت دستگاه
        gamenet=gamenet,
        name=name,
        hourly_price=price,
        category=category,
        seat_count=seat_count,
        price_base_hours=base_hours,
        price_base_minutes=base_minutes,
    )
    return JsonResponse({                         # پاسخ
        'ok': True,
        'id': device.pk,
        'name': device.name,
        'hourly_price': device.hourly_price,
        'price_base_hours': device.price_base_hours,
        'price_base_minutes': device.price_base_minutes,
        'seat_count': device.seat_count,
        'category': device.category.name if device.category else '—',
    })


# ============================================================
# API: حذف دستگاه
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_delete_device(request, pk):               # ویو حذف
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    device = get_object_or_404(                   # دریافت
        Device, pk=pk, gamenet=gamenet
    )
    if device.sessions.filter(ended_at__isnull=True).exists():  # اگر نشست فعال دارد
        return api_error('ابتدا نشست فعال این دستگاه را پایان دهید.')  # خطا
    device.delete()                               # حذف
    return JsonResponse({'ok': True})             # پاسخ


# ============================================================
# API: ویرایش دستگاه (با ساعت و دقیقه پایه)
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_edit_device(request, pk):                 # ویو ویرایش
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    device = get_object_or_404(                   # دریافت
        Device, pk=pk, gamenet=gamenet
    )
    name = request.POST.get('name', '').strip()   # نام جدید
    if not name:                                  # اگر خالی
        return api_error('نام دستگاه الزامی است.')  # خطا
    if gamenet.devices.filter(name=name).exclude(pk=device.pk).exists():  # تکراری
        return api_error('دستگاه دیگری با این نام وجود دارد.')  # خطا
    try:                                          # تلاش تبدیل
        price = parse_positive_int(               # قیمت
            request.POST.get('hourly_price', device.hourly_price)
        )
        seat_count = parse_positive_int(          # ظرفیت
            request.POST.get('seat_count', device.seat_count), default=1
        )
        base_hours = parse_positive_int(          # ساعت پایه
            request.POST.get('price_base_hours', device.price_base_hours), default=1
        )
        base_minutes = parse_positive_int(        # دقیقه پایه
            request.POST.get('price_base_minutes', device.price_base_minutes), default=0
        )
    except ValueError as error:                   # اگر خطا
        return api_error(str(error))              # خطا
    if seat_count < 1:                            # اگر ظرفیت نامعتبر
        return api_error('ظرفیت دستگاه باید حداقل یک نفر باشد.')  # خطا
    if base_minutes > 59:                         # اگر دقیقه بیش از ۵۹
        return api_error('دقیقه پایه باید بین ۰ تا ۵۹ باشد.')  # خطا
    if base_hours * 60 + base_minutes <= 0:       # اگر مدت پایه صفر
        return api_error('مدت پایه (ساعت + دقیقه) باید بیشتر از صفر باشد.')  # خطا
    category_id = request.POST.get('category_id') or None  # شناسه دسته
    category = None                               # دسته پیش‌فرض
    if category_id:                               # اگر انتخاب شده
        category = get_object_or_404(             # دریافت
            DeviceCategory, pk=category_id, gamenet=gamenet
        )
    is_active = request.POST.get('is_active', '1') in ('1', 'true', 'on')  # فعال
    device.name = name                            # تغییر نام
    device.hourly_price = price                   # تغییر قیمت
    device.seat_count = seat_count                # تغییر ظرفیت
    device.price_base_hours = base_hours          # فیلد جدید
    device.price_base_minutes = base_minutes      # فیلد جدید
    device.category = category                    # تغییر دسته
    device.is_active = is_active                  # تغییر وضعیت
    device.save()                                 # ذخیره
    return JsonResponse({'ok': True, 'id': device.pk, 'name': device.name})  # پاسخ


# ============================================================
# API: افزودن محصول
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_add_product(request):                     # ویو افزودن محصول
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    name = request.POST.get('name', '').strip()   # نام محصول
    try:                                          # تلاش تبدیل
        price = parse_positive_int(request.POST.get('price', 0))  # قیمت
        stock = parse_positive_int(request.POST.get('stock', 0))  # موجودی
    except ValueError as error:                   # اگر خطا
        return api_error(str(error))              # خطا
    product_type = request.POST.get(              # نوع محصول
        'product_type', CafeProduct.ProductType.CAFE
    )
    valid_types = [c[0] for c in CafeProduct.ProductType.choices]  # انواع معتبر
    if product_type not in valid_types:           # اگر نامعتبر
        return api_error('نوع محصول معتبر نیست.')  # خطا
    if not name:                                  # اگر نام خالی
        return api_error('نام محصول الزامی است.')  # خطا
    if gamenet.products.filter(name=name).exists():  # اگر تکراری
        return api_error('این محصول قبلاً ثبت شده است.')  # خطا
    product = CafeProduct.objects.create(         # ساخت
        gamenet=gamenet, name=name, price=price,
        stock=stock, product_type=product_type,
    )
    return JsonResponse({                         # پاسخ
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
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_delete_product(request, pk):              # ویو حذف
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    product = get_object_or_404(CafeProduct, pk=pk, gamenet=gamenet)  # دریافت
    product.delete()                              # حذف
    return JsonResponse({'ok': True})             # پاسخ


# ============================================================
# API: ویرایش محصول
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_edit_product(request, pk):                # ویو ویرایش
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    product = get_object_or_404(CafeProduct, pk=pk, gamenet=gamenet)  # دریافت
    name = request.POST.get('name', '').strip()   # نام جدید
    if not name:                                  # اگر خالی
        return api_error('نام محصول الزامی است.')  # خطا
    if gamenet.products.filter(name=name).exclude(pk=product.pk).exists():  # تکراری
        return api_error('محصول دیگری با این نام وجود دارد.')  # خطا
    try:                                          # تلاش تبدیل
        price = parse_positive_int(request.POST.get('price', product.price))  # قیمت
        stock = parse_positive_int(request.POST.get('stock', product.stock))  # موجودی
    except ValueError as error:                   # اگر خطا
        return api_error(str(error))              # خطا
    product_type = request.POST.get('product_type', product.product_type)  # نوع
    valid_types = [c[0] for c in CafeProduct.ProductType.choices]  # انواع معتبر
    if product_type not in valid_types:           # اگر نامعتبر
        return api_error('نوع محصول معتبر نیست.')  # خطا
    is_active = request.POST.get('is_active', '1') in ('1', 'true', 'on')  # فعال
    product.name = name                           # تغییر نام
    product.price = price                         # تغییر قیمت
    product.stock = stock                         # تغییر موجودی
    product.product_type = product_type           # تغییر نوع
    product.is_active = is_active                 # تغییر وضعیت
    product.save()                                # ذخیره
    return JsonResponse({'ok': True, 'id': product.pk, 'name': product.name})  # پاسخ


# ============================================================
# API: تغییر موجودی محصول
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_update_stock(request, pk):                # ویو تغییر موجودی
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    product = get_object_or_404(CafeProduct, pk=pk, gamenet=gamenet)  # دریافت
    try:                                          # تلاش تبدیل
        delta = int(request.POST.get('delta', 0)) # مقدار تغییر
    except (TypeError, ValueError):               # اگر خطا
        return api_error('مقدار تغییر موجودی معتبر نیست.')  # خطا
    new_stock = product.stock + delta             # موجودی جدید
    if new_stock < 0:                             # اگر منفی
        return api_error('موجودی محصول نمی‌تواند منفی شود.')  # خطا
    product.stock = new_stock                     # تغییر
    product.save(update_fields=['stock'])         # ذخیره
    return JsonResponse({'ok': True, 'stock': product.stock})  # پاسخ


# ============================================================
# API: شروع نشست
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_session_start(request):                   # ویو شروع
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    device_id = request.POST.get('device_id')     # شناسه دستگاه
    if not device_id:                             # اگر خالی
        return api_error('دستگاه انتخاب نشده است.')  # خطا
    device = get_object_or_404(Device, pk=device_id, gamenet=gamenet)  # دریافت
    if not device.is_active:                      # اگر غیرفعال
        return api_error('این دستگاه غیرفعال است.')  # خطا
    if device.sessions.filter(ended_at__isnull=True).exists():  # اگر نشست فعال دارد
        return api_error('این دستگاه نشست فعال دارد.')  # خطا
    try:                                          # تلاش تبدیل
        player_count = parse_positive_int(        # تعداد بازیکن
            request.POST.get('player_count', 1), default=1
        )
        hourly_price = parse_positive_int(        # قیمت ساعتی
            request.POST.get('hourly_price', device.hourly_price),
            default=device.hourly_price
        )
        planned_hours = parse_positive_decimal(   # مدت رزرو
            request.POST.get('planned_hours')
        )
    except ValueError as error:                   # اگر خطا
        return api_error(str(error))              # خطا
    if player_count < 1:                          # اگر تعداد نامعتبر
        return api_error('تعداد بازیکنان باید حداقل یک نفر باشد.')  # خطا
    if player_count > device.seat_count:          # اگر بیش از ظرفیت
        return api_error(f'ظرفیت این دستگاه حداکثر {device.seat_count} نفر است.')  # خطا
    session = Session.objects.create(             # ساخت نشست
        gamenet=gamenet, device=device,
        hourly_price=hourly_price,
        player_count=player_count,
        planned_hours=planned_hours,
    )
    return JsonResponse({                         # پاسخ
        'ok': True,
        'id': session.pk,
        'device_name': device.name,
        'started_at': session.started_at.strftime('%H:%M'),
        'hourly_price': session.effective_hourly_price(),
        'player_count': session.player_count,
        'planned_hours': (
            str(session.planned_hours)
            if session.planned_hours is not None else None
        ),
    })


# ============================================================
# API: پایان نشست
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_session_end(request, pk):                 # ویو پایان
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    session = get_object_or_404(Session, pk=pk, gamenet=gamenet)  # دریافت
    if session.ended_at is None:                  # اگر فعال است
        session.ended_at = timezone.now()         # ثبت پایان
        session.save(update_fields=['ended_at'])  # ذخیره
    device_cost = session.device_cost()           # هزینه دستگاه
    cafe_cost = session.cafe_cost()               # هزینه کافه
    total_cost = session.total_cost()             # مجموع
    return JsonResponse({                         # پاسخ
        'ok': True,
        'ended_at': session.ended_at.strftime('%H:%M'),
        'device_cost': device_cost,
        'cafe_cost': cafe_cost,
        'total_cost': total_cost,
    })


# ============================================================
# API: افزودن محصول به صورت‌حساب نشست
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_add_item(request, pk):                    # ویو افزودن
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    session = get_object_or_404(Session, pk=pk, gamenet=gamenet)  # دریافت نشست
    product_id = request.POST.get('product_id')   # شناسه محصول
    if not product_id:                            # اگر خالی
        return api_error('محصول انتخاب نشده است.')  # خطا
    try:                                          # تلاش تبدیل
        quantity = parse_positive_int(            # تعداد
            request.POST.get('quantity', 1), default=1
        )
    except ValueError as error:                   # اگر خطا
        return api_error(str(error))              # خطا
    if quantity < 1:                              # اگر نامعتبر
        return api_error('تعداد سفارش باید حداقل یک عدد باشد.')  # خطا
    try:                                          # تلاش تراکنش
        with transaction.atomic():                # شروع تراکنش
            product = get_object_or_404(          # دریافت قفل‌شده
                CafeProduct.objects.select_for_update(),
                pk=product_id, gamenet=gamenet
            )
            if not product.is_active:             # اگر غیرفعال
                return api_error('این محصول غیرفعال است.')  # خطا
            if product.stock < quantity:          # اگر موجودی کم
                return api_error('موجودی محصول کافی نیست.')  # خطا
            item, created = OrderItem.objects.get_or_create(  # ساخت یا دریافت
                session=session, product=product,
                defaults={
                    'product_name': product.name,
                    'quantity': quantity,
                    'unit_price': product.price,
                }
            )
            if not created:                       # اگر قبلاً بود
                item.quantity += quantity         # افزایش تعداد
                if not item.product_name:         # اگر نام خالی
                    item.product_name = product.name  # کپی نام
                item.save()                       # ذخیره
            product.stock -= quantity             # کم کردن موجودی
            product.save(update_fields=['stock']) # ذخیره
    except Exception:                             # اگر خطای پیش‌بینی‌نشده
        raise                                     # دوباره پرتاب کن
    return JsonResponse({                         # پاسخ
        'ok': True,
        'cafe_cost': session.cafe_cost(),
        'device_cost': session.device_cost(),
        'total_cost': session.total_cost(),
        'stock_left': product.stock,
    })


# ============================================================
# API: حذف محصول از صورت‌حساب
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_delete_item(request, pk):                 # ویو حذف
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا
    item = get_object_or_404(                     # دریافت
        OrderItem, pk=pk, session__gamenet=gamenet
    )
    session = item.session                        # نشست
    with transaction.atomic():                    # تراکنش
        if item.product_id:                       # اگر محصول دارد
            product = CafeProduct.objects.select_for_update().filter(  # قفل
                pk=item.product_id, gamenet=gamenet
            ).first()
            if product:                           # اگر وجود دارد
                product.stock += item.quantity    # برگرداندن موجودی
                product.save(update_fields=['stock'])  # ذخیره
        item.delete()                             # حذف سفارش
    return JsonResponse({                         # پاسخ
        'ok': True,
        'cafe_cost': session.cafe_cost(),
        'device_cost': session.device_cost(),
        'total_cost': session.total_cost(),
    })


# ============================================================
# API: جزئیات کامل یک نشست (برای مودال)  ← جدید
# ============================================================
@login_required                                   # نیاز به لاگین
def api_session_detail(request, pk):              # ویو جزئیات
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا

    session = get_object_or_404(                  # دریافت نشست
        Session, pk=pk, gamenet=gamenet
    )

    # --- لیست سفارش‌ها ---
    items = []                                    # لیست خالی
    for item in session.order_items.all():        # هر سفارش
        items.append({
            'id': item.pk,
            'product_id': item.product_id,
            'product_name': item.product_name,
            'quantity': item.quantity,
            'unit_price': item.unit_price,
            'total_price': item.total_price(),
        })

    # --- زمان سپری‌شده ---
    duration_seconds = int(session.duration_minutes() * 60)  # ثانیه
    duration_hours = session.duration_hours()     # ساعت

    # --- قیمت‌های لحظه‌ای ---
    device_cost = session.device_cost()           # هزینه دستگاه
    cafe_cost = session.cafe_cost()               # هزینه کافه
    total_cost = session.total_cost()             # مجموع

    return JsonResponse({                         # پاسخ
        'ok': True,
        'id': session.pk,
        'device_name': session.device.name,
        'device_id': session.device_id,
        'started_at': session.started_at.strftime('%Y/%m/%d %H:%M'),
        'ended_at': (
            session.ended_at.strftime('%Y/%m/%d %H:%M')
            if session.ended_at else None
        ),
        'is_paid': session.is_paid,
        'player_count': session.player_count,
        'hourly_price': session.effective_hourly_price(),
        'base_label': session.device.base_label(),
        'duration_seconds': duration_seconds,
        'duration_hours': duration_hours,
        'device_cost': device_cost,
        'cafe_cost': cafe_cost,
        'total_cost': total_cost,
        'items': items,
    })


# ============================================================
# API: ویرایش تعداد یک سفارش  ← جدید
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_update_item_quantity(request, pk):        # ویو ویرایش تعداد
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا

    item = get_object_or_404(                     # دریافت سفارش
        OrderItem, pk=pk, session__gamenet=gamenet
    )

    try:                                          # تلاش تبدیل
        new_qty = parse_positive_int(             # تعداد جدید
            request.POST.get('quantity', 1), default=1
        )
    except ValueError as error:                   # اگر خطا
        return api_error(str(error))              # خطا

    if new_qty < 1:                               # اگر کمتر از ۱
        return api_error('تعداد باید حداقل ۱ باشد.')  # خطا

    session = item.session                        # نشست

    with transaction.atomic():                    # تراکنش
        if item.product_id:                       # اگر محصول دارد
            product = CafeProduct.objects.select_for_update().filter(  # قفل
                pk=item.product_id, gamenet=gamenet
            ).first()

            if product:                           # اگر وجود دارد
                diff = new_qty - item.quantity    # اختلاف
                if diff > 0:                      # اگر افزایش
                    if product.stock < diff:      # اگر موجودی کم
                        return api_error('موجودی محصول کافی نیست.')  # خطا
                    product.stock -= diff         # کم کردن
                elif diff < 0:                    # اگر کاهش
                    product.stock += (-diff)      # برگرداندن
                product.save(update_fields=['stock'])  # ذخیره

        item.quantity = new_qty                   # تغییر تعداد
        item.save(update_fields=['quantity'])     # ذخیره

    return JsonResponse({                         # پاسخ
        'ok': True,
        'item': {
            'id': item.pk,
            'quantity': item.quantity,
            'unit_price': item.unit_price,
            'total_price': item.total_price(),
        },
        'cafe_cost': session.cafe_cost(),
        'device_cost': session.device_cost(),
        'total_cost': session.total_cost(),
    })


# ============================================================
# API: تسویه و ثبت درآمد (با پشتیبانی تخفیف)  ← آپدیت
# ============================================================
@login_required                                   # نیاز به لاگین
@require_POST                                     # فقط POST
def api_pay(request, pk):                         # ویو تسویه
    gamenet = get_my_gamenet(request)             # گیم‌نت
    if gamenet is None:                           # اگر ندارد
        return api_error('گیم‌نت یافت نشد.', 404)  # خطا

    # --- خواندن تخفیف ---
    discount_type = request.POST.get('discount_type', 'none')  # none | amount | percent
    try:
        discount_value = parse_positive_int(      # مقدار تخفیف
            request.POST.get('discount_value', 0), default=0
        )
        final_amount_raw = request.POST.get('final_amount')  # مبلغ نهایی (اختیاری)
    except ValueError as error:                   # اگر خطا
        return api_error(str(error))              # خطا

    with transaction.atomic():                    # تراکنش
        session = get_object_or_404(              # دریافت قفل‌شده
            Session.objects.select_for_update(),
            pk=pk, gamenet=gamenet
        )

        if session.ended_at is None:              # اگر فعال است
            session.ended_at = timezone.now()     # ثبت پایان
        session.is_paid = True                    # علامت تسویه
        session.save(update_fields=['ended_at', 'is_paid'])  # ذخیره

        device_cost = session.device_cost()       # هزینه دستگاه
        cafe_cost = session.cafe_cost()           # هزینه کافه
        total = device_cost + cafe_cost           # مجموع

        # --- محاسبه تخفیف ---
        discount = 0                              # پیش‌فرض صفر
        if discount_type == 'amount':             # تخفیف مبلغی
            discount = min(discount_value, total)  # حداکثر تا سقف کل
        elif discount_type == 'percent':          # تخفیف درصدی
            discount = int(total * discount_value / 100)  # محاسبه
            discount = min(discount, total)       # حداکثر تا سقف کل

        # --- مبلغ نهایی قابل پرداخت ---
        payable = total - discount                # بعد از تخفیف
        if payable < 0:                           # اگر منفی شد
            payable = 0                           # صفر

        # اگر کاربر مبلغ نهایی را دستی ویرایش کرده باشد
        if final_amount_raw not in (None, ''):    # اگر ارسال شده
            try:
                manual = int(final_amount_raw)    # تبدیل
                if manual >= 0:                   # اگر معتبر
                    payable = manual              # جایگزین
                    # بازمحاسبه تخفیف بر اساس مبلغ دستی
                    discount = max(0, total - payable)
            except (TypeError, ValueError):
                pass                              # اگر نامعتبر، نادیده بگیر

        # --- توضیحات برای گزارش ---
        desc = f'تسویه {session.device.name}'     # پایه
        if discount > 0:                          # اگر تخفیف داشت
            if discount_type == 'percent':        # درصدی
                desc += f' — تخفیف {discount_value}% = {discount:,} تومان'
            else:                                 # مبلغی
                desc += f' — تخفیف {discount:,} تومان'

        # --- ثبت درآمد با مبلغ پرداختی نهایی ---
        IncomeRecord.objects.get_or_create(       # ثبت
            session=session,
            defaults={
                'gamenet': gamenet,
                'amount': payable,                # ← مبلغ نهایی
                'device_cost': device_cost,       # هزینه اصلی دستگاه
                'cafe_cost': cafe_cost,           # هزینه اصلی کافه
                'description': desc,              # توضیحات + تخفیف
            }
        )

    shop_status, _ = ShopStatus.objects.get_or_create(gamenet=gamenet)  # وضعیت
    today_income = get_income_total(gamenet, shop_status)  # درآمد امروز
    return JsonResponse({                         # پاسخ
        'ok': True,
        'total_cost': total,                      # مبلغ اصلی
        'discount': discount,                     # تخفیف اعمال‌شده
        'payable': payable,                       # مبلغ پرداختی
        'device_cost': device_cost,
        'cafe_cost': cafe_cost,
        'today_income': today_income,
    })


# ============================================================
# سرو کردن فایل Service Worker
# ============================================================
def service_worker(request):                      # ویو سرو فایل
    sw_path = os.path.join(                       # مسیر فایل
        settings.BASE_DIR, 'static', 'js', 'sw.js'
    )
    if not os.path.isfile(sw_path):               # اگر وجود ندارد
        raise Http404('فایل Service Worker پیدا نشد.')  # ۴۰۴
    with open(sw_path, 'r', encoding='utf-8') as file:  # باز کردن
        content = file.read()                     # خواندن
    response = HttpResponse(                      # ساخت پاسخ
        content, content_type='application/javascript'
    )
    response['Service-Worker-Allowed'] = '/'      # اجازه scope
    return response                               # برگردان