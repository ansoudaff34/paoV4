"""apps/administration/admin.py"""
from django.contrib import admin
from apps.administration.models import JournalAudit


@admin.register(JournalAudit)
class JournalAuditAdmin(admin.ModelAdmin):
    list_display = ['horodatage', 'login_utilisateur', 'action', 'entite', 'adresse_ip']
    list_filter = ['action']
    search_fields = ['login_utilisateur', 'entite', 'detail']
    ordering = ['-horodatage']
    readonly_fields = ['horodatage', 'utilisateur', 'login_utilisateur', 'action', 'entite', 'detail', 'adresse_ip']

    def has_add_permission(self, request):
        return False  # Le journal ne peut pas être créé manuellement

    def has_change_permission(self, request, obj=None):
        return False  # Le journal est immuable

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
