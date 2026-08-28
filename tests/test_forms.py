from django.test import TestCase

from materials.forms import MaterialForm


class MaterialFormValidationTests(TestCase):
    def test_company_id_length_validation(self) -> None:
        form_invalid = MaterialForm(data={"company_id": "TOOLONG", "description": "Valid Description"})
        self.assertFalse(form_invalid.is_valid())
        self.assertIn("company_id", form_invalid.errors)
        self.assertEqual(form_invalid.errors["company_id"], ["Company ID must not exceed 4 characters."])

    def test_description_length_and_content_validation(self) -> None:
        form = MaterialForm(data={"description": "AB"})
        self.assertFalse(form.is_valid())
        self.assertIn("description", form.errors)

        form = MaterialForm(data={"description": "A" * 51})
        self.assertFalse(form.is_valid())
        self.assertIn("description", form.errors)

        form = MaterialForm(data={"description": "---@@@+++"})
        self.assertFalse(form.is_valid())
        self.assertIn("description", form.errors)

        form = MaterialForm(data={"description": "Test Material 123"})
        form.full_clean()
        self.assertNotIn("description", form.errors)

    def test_hsn_sac_code_validation(self) -> None:
        form = MaterialForm(data={"hsn_sac_code": "12345"})
        self.assertFalse(form.is_valid())
        self.assertIn("hsn_sac_code", form.errors)

        form = MaterialForm(data={"hsn_sac_code": "9401990000"})
        form.full_clean()
        self.assertNotIn("hsn_sac_code", form.errors)

    def test_net_weight_validation(self) -> None:
        form = MaterialForm(data={"net_weight": -1.5})
        self.assertFalse(form.is_valid())
        self.assertIn("net_weight", form.errors)

        form = MaterialForm(data={"net_weight": 10.0})
        form.full_clean()
        self.assertNotIn("net_weight", form.errors)

    def test_sales_price_validation(self) -> None:
        form = MaterialForm(data={"sales_price": -100})
        self.assertFalse(form.is_valid())
        self.assertIn("sales_price", form.errors)

        form = MaterialForm(data={"sales_price": 100, "sales_currency": "INR"})
        form.full_clean()
        self.assertNotIn("sales_price", form.errors)

    def test_net_weight_greater_than_gross_weight_rejected(self) -> None:
        form = MaterialForm(data={"gross_weight": 10.0, "net_weight": 15.0})
        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)

        form = MaterialForm(data={"gross_weight": 15.0, "net_weight": 10.0})
        form.full_clean()
        self.assertNotIn("__all__", form.errors)

    def test_sales_price_submitted_without_currency_rejected(self) -> None:
        form = MaterialForm(data={"sales_price": 500, "sales_currency": ""})
        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)

        form = MaterialForm(data={"sales_price": 500, "sales_currency": "INR"})
        form.full_clean()
        self.assertNotIn("__all__", form.errors)

    def test_standard_vs_moving_average_price_rules(self) -> None:
        form = MaterialForm(data={"price_control": "STANDARD", "standard_price": ""})
        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)

        form = MaterialForm(data={"price_control": "STANDARD", "standard_price": 100})
        form.full_clean()
        self.assertNotIn("__all__", form.errors)

        form = MaterialForm(data={"price_control": "MOVING_AVERAGE", "moving_average_price": ""})
        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)

        form = MaterialForm(data={"price_control": "MOVING_AVERAGE", "moving_average_price": 150})
        form.full_clean()
        self.assertNotIn("__all__", form.errors)
