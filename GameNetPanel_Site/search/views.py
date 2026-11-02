# views.py
import json
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required

from .models import GameNet, WorkingHours


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────

def _ensure_working_hours(gamenet):
    """اطمینان از وجود ۷ ردیف ساعت کاری (یکی برای هر روز)."""
    existing = set(
        gamenet.working_hours.values_list('day_index', flat=True)
    )
    new_rows = []
    for i in range(7):
        if i not in existing:
            new_rows.append(WorkingHours(
                gamenet=gamenet,
                day_index=i,
                is_closed=False,
                is_24h=False,
                shifts=[{'open': '10:00', 'close': '23:59'}],
                note='',
            ))
    if new_rows:
        WorkingHours.objects.bulk_create(new_rows)


def _serialize_gamenet(gn):
    """تبدیل GameNet به دیکشنری JSON-safe."""
    wh_list = [
        {
            'day':       wh.day,
            'day_index': wh.day_index,
            'is_closed': wh.is_closed,
            'is_24h':    wh.is_24h,
            'shifts':    wh.shifts or [],
            'note':      wh.note or '',
        }
        for wh in gn.working_hours.all().order_by('day_index')
    ]
    return {
        'id':                        gn.id,
        'name':                      gn.name,
        'description':               gn.description,
        'phone':                     gn.phone,
        'address':                   gn.address,
        'closed_on_public_holidays': gn.closed_on_public_holidays,
        'province':                  gn.province,
        'city':                      gn.city,
        'neighborhood':              gn.neighborhood,
        'amenities':                 gn.amenities or [],
        'computer_count':            gn.computer_count,
        'console_count':             gn.console_count,
        'price_pc':                  gn.price_pc,
        'price_ps5':                 gn.price_ps5,
        'price_ps4':                 gn.price_ps4,
        'price_vip':                 gn.price_vip,
        'working_hours':             wh_list,
        'publish':                   gn.publish,
        'photos':                    gn.photos or [],
    }


def _get_owner_gamenet(request):
    """گیم‌نتِ مالک را برمی‌گرداند (یا یکی می‌سازد)."""
    defaults = {
        'name':     'گیم‌نت من',
        'phone':    '',
        'address':  '',
        'province': '',
        'city':     '',
    }
    if request.user.is_authenticated:
        gn, _ = GameNet.objects.get_or_create(
            owner=request.user, defaults=defaults
        )
    else:
        # حالت تک‌گیم‌نتی (بدون لاگین) — برای محیط توسعه
        gn = GameNet.objects.order_by('id').first()
        if gn is None:
            gn = GameNet.objects.create(**defaults)
    _ensure_working_hours(gn)
    return gn


# ─────────────────────────────────────────────────────────────
# Views
# ─────────────────────────────────────────────────────────────

def Search(request):
    """صفحهٔ جستجو — فقط گیم‌نت‌های منتشرشده."""
    gamenets = (
        GameNet.objects
        .filter(publish=True)
        .prefetch_related('working_hours')
        .order_by('-created_at')
    )
    gamenets_data = [_serialize_gamenet(gn) for gn in gamenets]

    return render(request, 'search.html', {
        'gamenets_json': gamenets_data,
    })


def panelSearch(request):
    """پنل مدیریت — گیم‌نتِ مالک جاری."""
    # برای پروڈکشن: از @login_required استفاده کن
    gamenet = _get_owner_gamenet(request)

    return render(request, 'panelSearch.html', {
        'gamenet_json': _serialize_gamenet(gamenet),
    })


@require_POST
def panelSave(request):
    """ذخیرهٔ تغییرات پنل (JSON)."""
    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({'ok': False, 'error': 'JSON نامعتبر'}, status=400)

    if not isinstance(data, dict):
        return JsonResponse({'ok': False, 'error': 'داده نامعتبر'}, status=400)

    gamenet = _get_owner_gamenet(request)

    # ─── فیلدهای مستقیم ───────────────────────────────────────
    direct_fields = [
        'name', 'description', 'phone', 'address',
        'closed_on_public_holidays',
        'province', 'city', 'neighborhood',
        'computer_count', 'console_count',
        'price_pc', 'price_ps5', 'price_ps4', 'price_vip',
        'publish',
    ]
    for f in direct_fields:
        if f in data:
            setattr(gamenet, f, data[f])

    # ─── JSON فیلدها ──────────────────────────────────────────
    if isinstance(data.get('amenities'), list):
        gamenet.amenities = data['amenities']

    if isinstance(data.get('photos'), list):
        gamenet.photos = data['photos']

    gamenet.save()

    # ─── ساعات کاری ──────────────────────────────────────────
    wh_payload = data.get('working_hours')
    if isinstance(wh_payload, list):
        for idx, row in enumerate(wh_payload[:7]):
            if not isinstance(row, dict):
                continue
            WorkingHours.objects.update_or_create(
                gamenet=gamenet,
                day_index=idx,
                defaults={
                    'is_closed': bool(row.get('is_closed', False)),
                    'is_24h':    bool(row.get('is_24h', False)),
                    'shifts':    row.get('shifts') if isinstance(row.get('shifts'), list) else [],
                    'note':      (row.get('note') or '')[:200],
                }
            )
        _ensure_working_hours(gamenet)

    return JsonResponse({'ok': True, 'gamenet': _serialize_gamenet(gamenet)})