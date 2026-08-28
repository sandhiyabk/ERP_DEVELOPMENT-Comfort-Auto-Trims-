from django import forms
from .models import Material


UOM_CHOICES = [
    ('', '---------'),
    ('EA', 'EA (Each)'),
    ('KG', 'KG (Kilogram)'),
    ('G', 'G (Gram)'),
    ('MG', 'MG (Milligram)'),
    ('M', 'M (Meter)'),
    ('CM', 'CM (Centimeter)'),
    ('MM', 'MM (Millimeter)'),
    ('L', 'L (Liter)'),
    ('ML', 'ML (Milliliter)'),
    ('PC', 'PC (Piece)'),
    ('BOX', 'BOX (Box)'),
    ('SET', 'SET (Set)'),
    ('TON', 'TON (Metric Ton)'),
    ('HR', 'HR (Hour)'),
    ('M2', 'M2 (Square Meter)'),
    ('M3', 'M3 (Cubic Meter)'),
]


SALES_STATUS_CHOICES = [
    ('', '---------'),
    ('ACTIVE', 'Active'),
    ('BLOCKED', 'Blocked'),
    ('DISCONTINUED', 'Discontinued'),
]

PROCUREMENT_TYPE_CHOICES = [
    ('', '---------'),
    ('F', 'F - External Procurement'),
    ('E', 'E - In-house Production'),
    ('X', 'X - Both Procurement Types'),
]

PURCHASING_STATUS_CHOICES = [
    ('', '---------'),
    ('ACTIVE', 'Active'),
    ('BLOCKED', 'Blocked'),
    ('DISCONTINUED', 'Discontinued'),
]

PRICE_CONTROL_CHOICES = [
    ('', '---------'),
    ('STANDARD', 'Standard Price (S)'),
    ('MOVING_AVERAGE', 'Moving Average Price (V)'),
]

FINANCE_STATUS_CHOICES = [
    ('', '---------'),
    ('ACTIVE', 'Active'),
    ('BLOCKED', 'Blocked'),
    ('FROZEN', 'Frozen'),
]


class MaterialForm(forms.Form):
    """Form for Material MDM validation.
    
    During draft creation, most fields are optional. During submit,
    validation enforces required fields and cross-field validations.
    """

    company_id = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    description = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    material_type = forms.ChoiceField(
        choices=[('', '---------'), ('RAW', 'RAW (Raw Material)'), ('SEMI', 'SEMI (Semi-Finished)'), ('FIN', 'FIN (Finished Good)'), ('PACK', 'PACK (Packaging)'), ('STAT', 'STAT (Trading Good)')],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    base_uom = forms.ChoiceField(choices=UOM_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    old_material_number = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    customer_material_number = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    material_group = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    division = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    hsn_sac_code = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    gross_weight = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}))
    net_weight = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}))
    weight_uom = forms.ChoiceField(choices=UOM_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    sales_organization = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    distribution_channel = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    sales_uom = forms.ChoiceField(choices=UOM_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    delivering_plant = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    sales_status = forms.ChoiceField(choices=SALES_STATUS_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    tax_classification = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    minimum_order_quantity = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}))
    sales_price = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}))
    sales_currency = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    purchasing_organization = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    purchasing_group = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    procurement_type = forms.ChoiceField(choices=PROCUREMENT_TYPE_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    purchasing_uom = forms.ChoiceField(choices=UOM_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    order_uom = forms.ChoiceField(choices=UOM_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    goods_receipt_processing_days = forms.IntegerField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    planned_delivery_days = forms.IntegerField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    minimum_purchase_quantity = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}))
    supplier_material_number = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    purchasing_status = forms.ChoiceField(choices=PURCHASING_STATUS_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    valuation_class = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    price_control = forms.ChoiceField(choices=PRICE_CONTROL_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    standard_price = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}))
    moving_average_price = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}))
    currency = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    valuation_area = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    profit_center = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    finance_status = forms.ChoiceField(choices=FINANCE_STATUS_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-select'}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # All fields are optional during draft creation; required checks happen at submit time in model.clean()
        for field in self.fields.values():
            field.required = False

        if self.is_bound and self.errors:
            for field_name in self.errors:
                if field_name in self.fields:
                    widget = self.fields[field_name].widget
                    existing_classes = widget.attrs.get('class', '')
                    if 'is-invalid' not in existing_classes:
                        widget.attrs['class'] = f"{existing_classes} is-invalid".strip()

    def clean_company_id(self):
        company_id = (self.cleaned_data.get('company_id') or '').strip()
        if not company_id:
            return ''
        if len(company_id) > 4:
            raise forms.ValidationError('Company ID must not exceed 4 characters.')
        return company_id.upper()

    def clean_description(self):
        description = (self.cleaned_data.get('description') or '').strip()
        if not description:
            return ''
        if len(description) < 3:
            raise forms.ValidationError('Material Description must contain at least 3 characters.')
        if len(description) > 50:
            raise forms.ValidationError('Material Description must not exceed 50 characters.')
        if not any(ch.isalnum() for ch in description):
            raise forms.ValidationError('Material Description cannot contain only special characters.')
        return description

    def clean_hsn_sac_code(self):
        code = (self.cleaned_data.get('hsn_sac_code') or '').strip()
        if not code:
            return None
        if not code.isdigit() or len(code) != 10:
            raise forms.ValidationError('HSN/SAC Code must contain exactly 10 digits.')
        return code

    def clean_net_weight(self):
        value = self.cleaned_data.get('net_weight')
        if value is None or value == '':
            return None
        if value <= 0:
            raise forms.ValidationError('Net Weight must be greater than 0.')
        return value

    def clean_sales_price(self):
        value = self.cleaned_data.get('sales_price')
        if value is not None and value < 0:
            raise forms.ValidationError('Sales Price cannot be negative.')
        return value

    def clean_standard_price(self):
        value = self.cleaned_data.get('standard_price')
        if value is not None and value < 0:
            raise forms.ValidationError('Standard Price cannot be negative.')
        return value

    def clean_moving_average_price(self):
        value = self.cleaned_data.get('moving_average_price')
        if value is not None and value < 0:
            raise forms.ValidationError('Moving Average Price cannot be negative.')
        return value

    def clean(self):
        cleaned_data = super().clean()

        gross_weight = cleaned_data.get('gross_weight')
        net_weight = cleaned_data.get('net_weight')
        if gross_weight is not None and net_weight is not None and net_weight > gross_weight:
            raise forms.ValidationError('Net Weight cannot be greater than Gross Weight.')

        sales_price = cleaned_data.get('sales_price')
        if sales_price is not None and cleaned_data.get('sales_currency') in (None, ''):
            raise forms.ValidationError('Currency is required when Sales Price is entered.')

        price_control = cleaned_data.get('price_control')
        if price_control == 'STANDARD' and not cleaned_data.get('standard_price'):
            raise forms.ValidationError('Standard Price is required when Price Control is STANDARD.')
        if price_control == 'MOVING_AVERAGE' and not cleaned_data.get('moving_average_price'):
            raise forms.ValidationError('Moving Average Price is required when Price Control is MOVING_AVERAGE.')

        return cleaned_data
