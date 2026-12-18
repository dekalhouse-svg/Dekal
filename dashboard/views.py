import json
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .models import Platform, DailyMetric


METRICS = {
    "visitors": {"label": "Visiteurs", "field": "visitors", "description": "Nombre de visites enregistrées sur les plateformes."},
    "unique": {"label": "Visiteurs uniques", "field": "unique_visitors", "description": "Visiteurs uniques déclarés par les plateformes."},
    "users": {"label": "Utilisateurs inscrits", "field": "registered_users", "description": "Comptes utilisateurs enregistrés sur les plateformes."},
    "active": {"label": "Utilisateurs actifs", "field": "active_users", "description": "Utilisateurs actifs déclarés par les plateformes."},
    "projects": {"label": "Projets publiés", "field": "projects", "description": "Projets publiés dans les différentes plateformes."},
    "developers": {"label": "Développeurs", "field": "developers", "description": "Développeurs recensés par les plateformes."},
    "reviews": {"label": "Avis reçus", "field": "reviews", "description": "Nombre d'avis reçus depuis les sources connectées."},
}


def founder(user):
    return user.is_authenticated and user.is_superuser


def period_range(request):
    period = request.GET.get("period", "30")
    if period not in {"7", "30", "90", "365"}:
        period = "30"
    days = int(period)
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    previous_start = start - timedelta(days=days)
    current = DailyMetric.objects.filter(day__gte=start, day__lte=today)
    previous = DailyMetric.objects.filter(day__gte=previous_start, day__lt=start)
    return period, days, start, today, current, previous


def totals(queryset):
    return queryset.aggregate(
        visitors=Sum("visitors"),
        unique=Sum("unique_visitors"),
        users=Sum("registered_users"),
        active=Sum("active_users"),
        projects=Sum("projects"),
        developers=Sum("developers"),
        reviews=Sum("reviews"),
    )


@login_required
def logout_view(request):
    logout(request)
    return redirect("login")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    error = ""
    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username", "").strip(),
            password=request.POST.get("password", ""),
        )
        if user and user.is_superuser:
            login(request, user)
            return redirect("dashboard")
        error = "Identifiants incorrects ou accès non autorisé."
    return render(request, "login.html", {"error": error})


@login_required
@user_passes_test(founder)
def dashboard(request):
    period, days, start, today, current, previous = period_range(request)
    current_totals, previous_totals = totals(current), totals(previous)
    stats = {}
    for key in METRICS:
        value = current_totals[key] or 0
        old_value = previous_totals[key] or 0
        stats[key] = {
            "value": value,
            "change": round((value - old_value) * 100 / old_value, 1) if old_value else None,
        }

    labels = []
    series = []
    for index in range(days):
        day = start + timedelta(days=index)
        labels.append(day.strftime("%d/%m"))
        row = current.filter(day=day).aggregate(
            visitors=Sum("visitors"), users=Sum("registered_users")
        )
        series.append({"visitors": row["visitors"] or 0, "users": row["users"] or 0})

    platforms = Platform.objects.all()
    return render(request, "dashboard.html", {
        "stats": stats,
        "platforms": platforms,
        "period": period,
        "labels": labels,
        "series": series,
        "dashboard_chart_data": {"labels": labels, "series": series},
        "has_metrics": current.exists(),
        "connected": platforms.filter(is_connected=True).count(),
        "total": platforms.count(),
    })


@login_required
@user_passes_test(founder)
def metric_detail(request, metric):
    config = METRICS.get(metric)
    if not config:
        return redirect("dashboard")

    period, days, start, today, current, previous = period_range(request)
    field = config["field"]
    total = current.aggregate(value=Sum(field))["value"] or 0
    previous_total = previous.aggregate(value=Sum(field))["value"] or 0
    change = round((total - previous_total) * 100 / previous_total, 1) if previous_total else None

    platform_rows = []
    platforms = Platform.objects.all()
    for platform in platforms:
        platform_current = current.filter(platform=platform)
        value = platform_current.aggregate(value=Sum(field))["value"] or 0
        old_value = previous.filter(platform=platform).aggregate(value=Sum(field))["value"] or 0
        platform_rows.append({
            "platform": platform,
            "value": value,
            "change": round((value - old_value) * 100 / old_value, 1) if old_value else None,
            "has_data": platform_current.exists(),
        })

    labels = []
    datasets = []
    colors = ["#2563eb", "#16a36a", "#8b5cf6", "#e59a24", "#db5474", "#0891b2", "#64748b"]
    for index in range(days):
        labels.append((start + timedelta(days=index)).strftime("%d/%m"))
    for index, platform in enumerate(platforms):
        values = []
        for offset in range(days):
            day = start + timedelta(days=offset)
            amount = current.filter(platform=platform, day=day).aggregate(value=Sum(field))["value"] or 0
            values.append(amount)
        datasets.append({
            "label": platform.name,
            "data": values,
            "borderColor": colors[index % len(colors)],
            "backgroundColor": colors[index % len(colors)],
            "tension": 0.3,
        })

    return render(request, "metric_detail.html", {
        "metric": metric,
        "metric_label": config["label"],
        "description": config["description"],
        "period": period,
        "total": total,
        "change": change,
        "platform_rows": platform_rows,
        "has_metrics": current.exists(),
        "chart_data": {"labels": labels, "datasets": datasets},
        "connected": platforms.filter(is_connected=True).count(),
        "total_platforms": platforms.count(),
    })


@csrf_exempt
def ingest_metrics(request):
    if request.method != "POST":
        return JsonResponse({"error": "method_not_allowed"}, status=405)
    token = request.headers.get("X-Dekal-Token", "")
    if not settings.DEKAL_INGEST_TOKEN or token != settings.DEKAL_INGEST_TOKEN:
        return JsonResponse({"error": "unauthorized"}, status=401)
    try:
        data = json.loads(request.body or "{}")
        platform = Platform.objects.get(slug=str(data["platform"]).strip())
        values = {}
        for key in ["visitors", "unique_visitors", "registered_users", "active_users", "projects", "developers", "reviews"]:
            values[key] = int(data.get(key, 0))
            if values[key] < 0:
                raise ValueError()
        DailyMetric.objects.update_or_create(
            platform=platform, day=timezone.localdate(), defaults=values
        )
        platform.is_connected = True
        platform.save(update_fields=["is_connected"])
        return JsonResponse({"ok": True, "platform": platform.slug})
    except Platform.DoesNotExist:
        return JsonResponse({"error": "unknown_platform"}, status=404)
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        return JsonResponse({"error": "invalid_payload"}, status=400)
