from django.contrib import admin
from .models import Material


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
	list_display = ('material_number', 'description', 'material_type', 'company_id', 'base_uom', 'status', 'updated_at')
	list_filter = ('material_type', 'status', 'company_id')
	search_fields = ('material_number', 'description', 'company_id')

