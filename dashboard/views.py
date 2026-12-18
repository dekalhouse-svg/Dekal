import json
from datetime import timedelta

from django import forms
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.csrf import csrf_exempt

from .models import Platform, DailyMetric


METRICS = {
    "visitors": {"label": "Visiteurs", "field": "visitors", "description": "Visites enregistrées"},
    "unique": {"label": "Visiteurs uniques", "field": "unique_visitors", "description": "Personnes distinctes"},
    "users": {"label": "Utilisateurs", "field": "registered_users", "description": "Comptes inscrits"},
    "active": {"label": "Actifs", "field": "active_users", "description": "Utilisateurs actifs"},
    "projects": {"label": "Projets", "field": "projects", "description": "Projets publiés"},
    "developers": {"label": "Développeurs", "field": "developers", "description": "Développeurs recensés"},
    "reviews": {"label": "Avis", "field": "reviews", "description": "Avis reçus"},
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
        visitors=Sum("visitors"), unique=Sum("unique_visitors"),
        users=Sum("registered_users"), active=Sum("active_users"),
        projects=Sum("projects"), developers=Sum("developers"), reviews=Sum("reviews"),
    )


def page_context(request, active):
    return {"active": active, "founder_name": request.user.get_short_name() or request.user.username}


@login_required
@user_passes_test(founder)
def logout_view(request):
    logout(request)
    return redirect("login")


def login_view(request):
    if request.user.is_authenticated and request.user.is_superuser:
        return redirect("dashboard")
    error = ""
    if request.method == "POST":
        user = authenticate(request, username=request.POST.get("username", "").strip(), password=request.POST.get("password", ""))
        if user and user.is_superuser:
            login(request, user)
            return redirect("dashboard")
        error = "Identifiants incorrects ou accès non autorisé."
    return render(request, "login.html", {"error": error})


@login_required
@user_passes_test(founder)
def dashboard(request):
    period, days, start, today, current, previous = period_range(request)
    now, before = totals(current), totals(previous)
    stats = {}
    for key in METRICS:
        value, old = now[key] or 0, before[key] or 0
        stats[key] = {"value": value, "change": round((value-old)*100/old, 1) if old else None}
    labels, series = [], []
    for offset in range(days):
        day = start + timedelta(days=offset)
        labels.append(day.strftime("%d/%m"))
        row = current.filter(day=day).aggregate(visitors=Sum("visitors"), users=Sum("registered_users"))
        series.append({"visitors": row["visitors"] or 0, "users": row["users"] or 0})
    platforms = Platform.objects.all()
    context = page_context(request, "overview")
    context.update({
        "stats": stats, "platforms": platforms, "period": period,
        "dashboard_chart_data": {"labels": labels, "series": series},
        "has_metrics": current.exists(),
        "connected": platforms.filter(is_connected=True).count(), "total_platforms": platforms.count(),
    })
    return render(request, "dashboard.html", context)


@login_required
@user_passes_test(founder)
def metric_detail(request, metric):
    config = METRICS.get(metric)
    if not config:
        return redirect("dashboard")
    period, days, start, today, current, previous = period_range(request)
    field = config["field"]
    total = current.aggregate(value=Sum(field))["value"] or 0
    old = previous.aggregate(value=Sum(field))["value"] or 0
    platforms = Platform.objects.all()
    rows = []
    for platform in platforms:
        q = current.filter(platform=platform)
        value = q.aggregate(value=Sum(field))["value"] or 0
        old_value = previous.filter(platform=platform).aggregate(value=Sum(field))["value"] or 0
        rows.append({"platform": platform, "value": value, "change": round((value-old_value)*100/old_value, 1) if old_value else None, "has_data": q.exists()})
    labels = [(start + timedelta(days=i)).strftime("%d/%m") for i in range(days)]
    palette = ["#2563eb", "#0f9f83", "#8b5cf6", "#e59a24", "#db5474", "#0891b2", "#64748b"]
    datasets = []
    for i, platform in enumerate(platforms):
        vals = []
        for offset in range(days):
            day = start + timedelta(days=offset)
            vals.append(current.filter(platform=platform, day=day).aggregate(value=Sum(field))["value"] or 0)
        datasets.append({"label": platform.name, "data": vals, "borderColor": palette[i % len(palette)], "backgroundColor": palette[i % len(palette)], "tension": .35})
    active = "visits" if metric == "visitors" else ("reviews" if metric == "reviews" else metric)
    context = page_context(request, active)
    context.update({
        "metric": metric, "metric_label": config["label"], "description": config["description"],
        "period": period, "total": total,
        "change": round((total-old)*100/old, 1) if old else None,
        "platform_rows": rows, "has_metrics": current.exists(),
        "chart_data": {"labels": labels, "datasets": datasets},
    })
    return render(request, "metric_detail.html", context)


@login_required
@user_passes_test(founder)
def platforms(request):
    context = page_context(request, "projects")
    context["platforms"] = Platform.objects.all()
    return render(request, "platforms.html", context)


class PlatformForm(forms.ModelForm):
    class Meta:
        model = Platform
        fields = ("name", "slug", "public_url", "admin_url")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Ex. Web Store"}),
            "slug": forms.TextInput(attrs={"placeholder": "web-store"}),
            "public_url": forms.URLInput(attrs={"placeholder": "https://"}),
            "admin_url": forms.URLInput(attrs={"placeholder": "https://"}),
        }

    def clean_slug(self):
        slug = slugify(self.cleaned_data.get("slug") or self.cleaned_data.get("name"))
        if not slug:
            raise forms.ValidationError("Indique un identifiant valide.")
        qs = Platform.objects.filter(slug=slug)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Cet identifiant est déjà utilisé.")
        return slug


@login_required
@user_passes_test(founder)
def platform_form(request, pk=None):
    instance = get_object_or_404(Platform, pk=pk) if pk else None
    form = PlatformForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("platforms")
    context = page_context(request, "projects")
    context.update({"form": form, "editing": bool(instance)})
    return render(request, "platform_form.html", context)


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
        DailyMetric.objects.update_or_create(platform=platform, day=timezone.localdate(), defaults=values)
        platform.is_connected = True
        platform.save(update_fields=["is_connected"])
        return JsonResponse({"ok": True, "platform": platform.slug})
    except Platform.DoesNotExist:
        return JsonResponse({"error": "unknown_platform"}, status=404)
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        return JsonResponse({"error": "invalid_payload"}, status=400)
