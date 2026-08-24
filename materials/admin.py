from django.contrib import admin

from .models import MaterialDraft


@admin.register(MaterialDraft)
class MaterialDraftAdmin(admin.ModelAdmin):
    list_display = ("material_number", "material_description", "material_type", "status", "updated_at")
    search_fields = ("material_number", "material_description", "material_type", "status")

# Register your models here.
