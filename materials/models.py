from django.core.exceptions import ValidationError
from django.db import models


class Material(models.Model):
	"""Represents a material master record.

	We keep fields minimal and explicit so each has a clear purpose.
	"""

	# System-generated, unique material identifier (e.g. RM-10001)
	material_number = models.CharField(max_length=20, unique=True)

	# Business fields provided by users
	company_id = models.CharField(max_length=20, blank=True, null=True)
	description = models.CharField(max_length=255, blank=True, null=True)

	# Material type codes: RM, FG, SF, PK, TG
	MATERIAL_TYPE_CHOICES = [
		('RM', 'Raw Material'),
		('FG', 'Finished Good'),
		('SF', 'Semi-Finished'),
		('PK', 'Packaging'),
		('TG', 'Trading'),
	]
	material_type = models.CharField(max_length=2, choices=MATERIAL_TYPE_CHOICES, blank=True, null=True)
	base_uom = models.CharField(max_length=10, blank=True, null=True)

	# General identifiers
	old_material_number = models.CharField(max_length=10, blank=True, null=True)
	customer_material_number = models.CharField(max_length=16, blank=True, null=True)
	material_group = models.CharField(max_length=5, blank=True, null=True)
	division = models.CharField(max_length=10, blank=True, null=True)

	# General measurement / tax data
	hsn_sac_code = models.CharField(max_length=20, blank=True, null=True)
	net_weight = models.DecimalField(max_digits=10, decimal_places=3, blank=True, null=True)
	weight_uom = models.CharField(max_length=10, blank=True, null=True)
	gross_weight = models.DecimalField(max_digits=10, decimal_places=3, blank=True, null=True)

	# Sales section
	sales_organization = models.CharField(max_length=20, blank=True, null=True)
	distribution_channel = models.CharField(max_length=20, blank=True, null=True)
	sales_uom = models.CharField(max_length=10, blank=True, null=True)
	delivering_plant = models.CharField(max_length=20, blank=True, null=True)
	sales_status = models.CharField(max_length=20, blank=True, null=True, default='ACTIVE')
	tax_classification = models.CharField(max_length=20, blank=True, null=True)
	minimum_order_quantity = models.DecimalField(max_digits=10, decimal_places=3, blank=True, null=True)
	sales_price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
	sales_currency = models.CharField(max_length=10, blank=True, null=True)

	# Purchasing section
	purchasing_organization = models.CharField(max_length=20, blank=True, null=True)
	purchasing_group = models.CharField(max_length=20, blank=True, null=True)
	procurement_type = models.CharField(max_length=20, blank=True, null=True)
	purchasing_uom = models.CharField(max_length=10, blank=True, null=True)
	order_uom = models.CharField(max_length=10, blank=True, null=True)
	goods_receipt_processing_days = models.IntegerField(blank=True, null=True)
	planned_delivery_days = models.IntegerField(blank=True, null=True)
	minimum_purchase_quantity = models.DecimalField(max_digits=10, decimal_places=3, blank=True, null=True)
	supplier_material_number = models.CharField(max_length=20, blank=True, null=True)
	purchasing_status = models.CharField(max_length=20, blank=True, null=True, default='ACTIVE')

	# Finance section
	valuation_class = models.CharField(max_length=20, blank=True, null=True)
	price_control = models.CharField(max_length=20, blank=True, null=True)
	standard_price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
	moving_average_price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
	currency = models.CharField(max_length=10, blank=True, null=True)
	valuation_area = models.CharField(max_length=20, blank=True, null=True)
	profit_center = models.CharField(max_length=10, blank=True, null=True)
	finance_status = models.CharField(max_length=20, blank=True, null=True, default='ACTIVE')

	# Controlled status field
	STATUS_CHOICES = [
		('DRAFT', 'Draft'),
		('SUBMITTED', 'Submitted'),
	]
	status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='DRAFT')

	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ['-updated_at']

	def validate_for_submit(self):
		"""Validate that all required fields are present for material submission.
		
		This method is explicitly called during submit, not during draft creation.
		"""
		errors = {}

		if not self.company_id:
			errors['company_id'] = 'Company ID is required.'
		if not self.description:
			errors['description'] = 'Material Description is required.'
		if not self.material_type:
			errors['material_type'] = 'Material Type is required.'
		if not self.base_uom:
			errors['base_uom'] = 'Base UOM is required.'
		if not self.hsn_sac_code:
			errors['hsn_sac_code'] = 'HSN/SAC Code is required.'
		if not self.gross_weight:
			errors['gross_weight'] = 'Gross Weight is required.'
		if self.hsn_sac_code and (not self.hsn_sac_code.isdigit() or len(self.hsn_sac_code) != 10):
			errors['hsn_sac_code'] = 'HSN/SAC Code must contain exactly 10 digits.'
		if self.net_weight is not None and self.gross_weight is not None and self.net_weight > self.gross_weight:
			errors['net_weight'] = 'Net Weight cannot be greater than Gross Weight.'
		if self.sales_price is not None and not self.sales_currency:
			errors['sales_currency'] = 'Currency is required when Sales Price is entered.'
		if self.price_control == 'STANDARD' and not self.standard_price:
			errors['standard_price'] = 'Standard Price is required when Price Control is STANDARD.'
		if self.price_control == 'MOVING_AVERAGE' and not self.moving_average_price:
			errors['moving_average_price'] = 'Moving Average Price is required when Price Control is MOVING_AVERAGE.'
		if self.currency and not self.price_control:
			errors['price_control'] = 'Price Control is required when Finance Currency is entered.'

		if errors:
			raise ValidationError(errors)

	def completion_percentage(self):
		required_fields = ['company_id', 'description', 'material_type', 'base_uom', 'hsn_sac_code', 'gross_weight', 'division']
		if self.status == 'SUBMITTED':
			return 100
		filled = sum(1 for f in required_fields if getattr(self, f) is not None and str(getattr(self, f)).strip() != '')
		return int((filled / len(required_fields)) * 100)

	def __str__(self):
		return f"{self.material_number} — {self.description}"

<<<<<<< Updated upstream
=======
    @property
    def description(self) -> str:
        return self.material_description

    @description.setter
    def description(self, value: str) -> None:
        self.material_description = value


# Alias for backwards compatibility with forms/utils expecting Material
Material = MaterialDraft
>>>>>>> Stashed changes
