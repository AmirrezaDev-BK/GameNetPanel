import os

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from gamenet_info.models import Gamenet, ShopStatus
from .models import (
    DeviceCategory, Device, CafeProduct,
    Session, OrderItem, IncomeRecord
)


# ============================================================
# گرفتن گیم‌نت کاربر جاری (بدون خطا اگه نبود)
# ============================================================
def get_my_gamenet(request):
    try:
        return Gamenet.objects.get(user=request.user)
    except Gamenet.DoesNotExist:
        return None


# ============================================================
# ویو اصلی پنل
# ============================================================
@login_required
def panel(request):
    gamenet = get_my_gamenet(request)

    if gamenet is None:
        messages.info(request, 'لطفاً اول گیم‌نت خود را ثبت کنید.')
        return redirect('register_gamenet')

    shop_status, _ = ShopStatus.objects.get_or_create(gamenet=gamenet)

    # دستگاه‌های مشغول و آزاد
    busy_device_ids = gamenet.sessions.filter(
        ended_at__isnull=True
    ).values_list('device_id', flat=True)

    busy_devices = gamenet.devices.filter(id__in=busy_device_ids).select_related('category')
    free_devices = gamenet.devices.filter(is_active=True).exclude(id__in=busy_device_ids).select_related('category')

    # درآمد از آخرین ریست
    if shop_status.income_reset_at:
        qs = IncomeRecord.objects.filter(
            gamenet=gamenet, paid_at__gte=shop_status.income_reset_at
        )
    else:
        today = timezone.now().date()
        qs = IncomeRecord.objects.filter(gamenet=gamenet, paid_at__date=today)
    today_income = sum(x.amount for x in qs)

    # تاریخچه (۲۰ رکورد آخر)
    income_history = IncomeRecord.objects.filter(gamenet=gamenet)[:20]

    return render(request, 'panel.html', {  # ← مسیر بدون پیشوند
        'gamenet': gamenet,
        'shop_status': shop_status,
        'categories': gamenet.categories.all(),
        'devices': gamenet.devices.select_related('category'),
        'free_devices': free_devices,
        'busy_devices': busy_devices,
        'products': gamenet.products.all(),
        'active_sessions': gamenet.sessions.filter(ended_at__isnull=True).select_related('device'),
        'finished_sessions': gamenet.sessions.filter(ended_at__isnull=False).select_related('device')[:20],
        'today_income': today_income,
        'income_history': income_history,
    })


# ============================================================
# API: درآمد امروز
# ============================================================
@login_required
def api_today_income(request):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    shop_status, _ = ShopStatus.objects.get_or_create(gamenet=gamenet)

    if shop_status.income_reset_at:
        qs = IncomeRecord.objects.filter(
            gamenet=gamenet, paid_at__gte=shop_status.income_reset_at
        )
    else:
        today = timezone.now().date()
        qs = IncomeRecord.objects.filter(gamenet=gamenet, paid_at__date=today)

    total = sum(x.amount for x in qs)
    return JsonResponse({'ok': True, 'today_income': total})


# ============================================================
# API: مغازه باز/بسته
# ============================================================
@login_required
@require_POST
def api_toggle_shop(request):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    shop_status, _ = ShopStatus.objects.get_or_create(gamenet=gamenet)

    shop_status.is_open = not shop_status.is_open
    if shop_status.is_open:
        shop_status.opened_at = timezone.now()
    shop_status.save()

    return JsonResponse({
        'ok': True,
        'is_open': shop_status.is_open,
        'opened_at': shop_status.opened_at.strftime('%H:%M') if shop_status.opened_at else '',
    })


# ============================================================
# API: ریست درآمد
# ============================================================
@login_required
@require_POST
def api_reset_income(request):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    shop_status, _ = ShopStatus.objects.get_or_create(gamenet=gamenet)
    shop_status.income_reset_at = timezone.now()
    shop_status.save()

    return JsonResponse({'ok': True, 'today_income': 0})


# ============================================================
# API: تاریخچه درآمد
# ============================================================
@login_required
def api_income_history(request):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    records = IncomeRecord.objects.filter(gamenet=gamenet)[:100]
    data = [{
        'amount': r.amount,
        'device_cost': r.device_cost,
        'cafe_cost': r.cafe_cost,
        'paid_at': r.paid_at.strftime('%Y/%m/%d %H:%M'),
        'description': r.description,
    } for r in records]
    return JsonResponse({'ok': True, 'records': data})


# ============================================================
# API: دسته‌بندی
# ============================================================
@login_required
@require_POST
def api_add_category(request):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    name = request.POST.get('name', '').strip()
    if not name:
        return JsonResponse({'ok': False, 'error': 'نام الزامی است.'})
    if gamenet.categories.filter(name=name).exists():
        return JsonResponse({'ok': False, 'error': 'این دسته‌بندی وجود دارد.'})

    cat = DeviceCategory.objects.create(gamenet=gamenet, name=name)
    return JsonResponse({'ok': True, 'id': cat.pk, 'name': cat.name})


@login_required
@require_POST
def api_delete_category(request, pk):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    cat = get_object_or_404(DeviceCategory, pk=pk, gamenet=gamenet)
    cat.delete()
    return JsonResponse({'ok': True})


# ============================================================
# API: دستگاه
# ============================================================
@login_required
@require_POST
def api_add_device(request):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    name = request.POST.get('name', '').strip()
    price = int(request.POST.get('hourly_price', 0) or 0)
    cat_id = request.POST.get('category_id') or None

    if not name:
        return JsonResponse({'ok': False, 'error': 'نام الزامی است.'})
    if gamenet.devices.filter(name=name).exists():
        return JsonResponse({'ok': False, 'error': 'این دستگاه وجود دارد.'})

    category = None
    if cat_id:
        category = get_object_or_404(DeviceCategory, pk=cat_id, gamenet=gamenet)

    dev = Device.objects.create(
        gamenet=gamenet, name=name, hourly_price=price, category=category
    )
    return JsonResponse({
        'ok': True, 'id': dev.pk, 'name': dev.name,
        'hourly_price': dev.hourly_price,
        'category': dev.category.name if dev.category else '—',
    })


@login_required
@require_POST
def api_delete_device(request, pk):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    dev = get_object_or_404(Device, pk=pk, gamenet=gamenet)
    dev.delete()
    return JsonResponse({'ok': True})


# ============================================================
# API: محصول بوفه
# ============================================================
@login_required
@require_POST
def api_add_product(request):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    name = request.POST.get('name', '').strip()
    price = int(request.POST.get('price', 0) or 0)
    stock = int(request.POST.get('stock', 0) or 0)

    if not name:
        return JsonResponse({'ok': False, 'error': 'نام الزامی است.'})
    if gamenet.products.filter(name=name).exists():
        return JsonResponse({'ok': False, 'error': 'این محصول وجود دارد.'})

    prod = CafeProduct.objects.create(
        gamenet=gamenet, name=name, price=price, stock=stock
    )
    return JsonResponse({
        'ok': True, 'id': prod.pk, 'name': prod.name,
        'price': prod.price, 'stock': prod.stock,
    })


@login_required
@require_POST
def api_delete_product(request, pk):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    prod = get_object_or_404(CafeProduct, pk=pk, gamenet=gamenet)
    prod.delete()
    return JsonResponse({'ok': True})


@login_required
@require_POST
def api_update_stock(request, pk):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    prod = get_object_or_404(CafeProduct, pk=pk, gamenet=gamenet)
    delta = int(request.POST.get('delta', 0))

    new_stock = prod.stock + delta
    if new_stock < 0:
        return JsonResponse({'ok': False, 'error': 'موجودی نمی‌تونه منفی بشه.'})

    prod.stock = new_stock
    prod.save()
    return JsonResponse({'ok': True, 'stock': prod.stock})


# ============================================================
# API: نشست‌ها
# ============================================================
@login_required
@require_POST
def api_session_start(request):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    device_id = request.POST.get('device_id')
    device = get_object_or_404(Device, pk=device_id, gamenet=gamenet)

    if device.sessions.filter(ended_at__isnull=True).exists():
        return JsonResponse({'ok': False, 'error': 'این دستگاه نشست فعال دارد.'})

    s = Session.objects.create(gamenet=gamenet, device=device)
    return JsonResponse({
        'ok': True, 'id': s.pk, 'device_name': device.name,
        'started_at': s.started_at.strftime('%H:%M'),
    })


@login_required
@require_POST
def api_session_end(request, pk):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    s = get_object_or_404(Session, pk=pk, gamenet=gamenet)
    if s.ended_at is None:
        s.ended_at = timezone.now()
        s.save()
    return JsonResponse({
        'ok': True,
        'ended_at': s.ended_at.strftime('%H:%M'),
        'device_cost': s.device_cost(),
        'cafe_cost': s.cafe_cost(),
        'total_cost': s.total_cost(),
    })


@login_required
@require_POST
def api_add_item(request, pk):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    s = get_object_or_404(Session, pk=pk, gamenet=gamenet)
    product_id = request.POST.get('product_id')
    qty = int(request.POST.get('quantity', 1) or 1)
    product = get_object_or_404(CafeProduct, pk=product_id, gamenet=gamenet)

    if product.stock < qty:
        return JsonResponse({'ok': False, 'error': 'موجودی کافی نیست.'})

    item, created = OrderItem.objects.get_or_create(
        session=s, product=product,
        defaults={'quantity': qty, 'unit_price': product.price},
    )
    if not created:
        item.quantity += qty
        item.save()

    product.stock -= qty
    product.save()

    return JsonResponse({
        'ok': True,
        'cafe_cost': s.cafe_cost(),
        'device_cost': s.device_cost(),
        'total_cost': s.total_cost(),
        'stock_left': product.stock,
    })


@login_required
@require_POST
def api_delete_item(request, pk):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    item = get_object_or_404(OrderItem, pk=pk, session__gamenet=gamenet)
    s = item.session
    if item.product:
        item.product.stock += item.quantity
        item.product.save()
    item.delete()
    return JsonResponse({
        'ok': True,
        'cafe_cost': s.cafe_cost(),
        'device_cost': s.device_cost(),
        'total_cost': s.total_cost(),
    })


@login_required
@require_POST
def api_pay(request, pk):
    gamenet = get_my_gamenet(request)
    if gamenet is None:
        return JsonResponse({'ok': False, 'error': 'گیم‌نت یافت نشد.'})

    s = get_object_or_404(Session, pk=pk, gamenet=gamenet)

    if s.ended_at is None:
        s.ended_at = timezone.now()
    s.is_paid = True
    s.save()

    # ثبت تاریخچه (اگه قبلاً ثبت نشده)
    IncomeRecord.objects.get_or_create(
        session=s,
        defaults={
            'gamenet': gamenet,
            'amount': s.total_cost(),
            'device_cost': s.device_cost(),
            'cafe_cost': s.cafe_cost(),
            'description': f'تسویه {s.device.name}',
        }
    )

    # درآمد امروز از تاریخچه
    shop_status, _ = ShopStatus.objects.get_or_create(gamenet=gamenet)
    if shop_status.income_reset_at:
        qs = IncomeRecord.objects.filter(
            gamenet=gamenet, paid_at__gte=shop_status.income_reset_at
        )
    else:
        today = timezone.now().date()
        qs = IncomeRecord.objects.filter(gamenet=gamenet, paid_at__date=today)
    today_income = sum(x.amount for x in qs)

    return JsonResponse({
        'ok': True,
        'total_cost': s.total_cost(),
        'today_income': today_income,
    })


# ============================================================
# سرو کردن Service Worker از روت (scope=/)
# ============================================================
def service_worker(request):
    sw_path = os.path.join(settings.BASE_DIR, 'static', 'js', 'sw.js')
    with open(sw_path, 'r', encoding='utf-8') as f:
        content = f.read()
    response = HttpResponse(content, content_type='application/javascript')
    response['Service-Worker-Allowed'] = '/'
    return response
