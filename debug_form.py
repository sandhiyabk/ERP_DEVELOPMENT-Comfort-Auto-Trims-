#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from materials.forms import MaterialForm
from materials.models import Material

# Create a form instance
form = MaterialForm({
    'company_id': 'C200',
    'description': 'HTMX material',
    'material_type': 'RM',
    'base_uom': 'KG',
})

print("Form is valid:", form.is_valid())
print("\nForm errors:")
print(form.errors)

print("\n\nChecking field properties:")
for field_name, field in form.fields.items():
    if field_name in ['hsn_sac_code', 'gross_weight']:
        print(f"{field_name}: required={field.required}, empty_value={field.empty_value}")
