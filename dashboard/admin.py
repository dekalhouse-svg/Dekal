from django.contrib import admin
from django.utils.html import format_html
from .models import Platform, DailyMetric


admin.site.site_header = "Dekal"
admin.site.site_title = "Dekal · Administration"
admin.site.index_title = "Espace de gestion"
admin.site.enable_nav_sidebar = True


@admin.register(Platform)
class PlatformAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "connection_status", "public_url")
    list_display_links = ("name",)
    list_filter = ("is_connected",)
    search_fields = ("name", "slug", "public_url")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("name",)
    list_per_page = 20
    fieldsets = (
        ("Identification", {
            "fields": ("name", "slug"),
            "description": "Identité de la plateforme dans l'écosystème Dekal."
        }),
        ("Adresses", {
            "fields": ("public_url", "admin_url"),
            "description": "Liens utiles. Les espaces d'administration restent indépendants."
        }),
        ("Connexion statistique", {
            "fields": ("is_connected",),
            "description": "Indique si cette plateforme transmet actuellement des statistiques à Dekal."
        }),
    )

    @admin.display(description="État", ordering="is_connected")
    def connection_status(self, obj):
        if obj.is_connected:
            return format_html('<span class="dekal-status dekal-status--on">Connectée</span>')
        return format_html('<span class="dekal-status dekal-status--off">Non connectée</span>')


@admin.register(DailyMetric)
class DailyMetricAdmin(admin.ModelAdmin):
    list_display = (
        "day", "platform", "visitors", "unique_visitors",
        "registered_users", "active_users", "projects", "developers", "reviews"
    )
    list_display_links = ("day", "platform")
    list_filter = ("platform", "day")
    search_fields = ("platform__name", "platform__slug")
    date_hierarchy = "day"
    ordering = ("-day", "platform__name")
    list_per_page = 30
    fieldsets = (
        ("Source et période", {"fields": ("platform", "day")}),
        ("Audience", {"fields": ("visitors", "unique_visitors", "registered_users", "active_users")}),
        ("Activité de la plateforme", {"fields": ("projects", "developers", "reviews")}),
    )
