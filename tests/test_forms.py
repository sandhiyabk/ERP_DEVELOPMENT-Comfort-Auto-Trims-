from django.test import SimpleTestCase

from materials.services import build_validation_errors


class SpecValidationRulesTests(SimpleTestCase):
    def test_hsn_sac_code_validation(self) -> None:
        errors, _ = build_validation_errors({"hsnSacCode": "12345"})
        self.assertNotIn("hsnSacCode", errors)

        errors, _ = build_validation_errors({"hsnSacCode": "12345678901"})
        self.assertIn("hsnSacCode", errors)

        errors, _ = build_validation_errors({"hsnSacCode": "94019900x"})
        self.assertIn("hsnSacCode", errors)

    def test_description_length_validation(self) -> None:
        errors, _ = build_validation_errors({"materialDescription": "A" * 51})
        self.assertIn("materialDescription", errors)

        errors, _ = build_validation_errors({"materialDescription": "A" * 50})
        self.assertNotIn("materialDescription", errors)

    def test_net_weight_greater_than_gross_weight_rejected(self) -> None:
        errors, _ = build_validation_errors({"grossWeight": "10", "netWeight": "15"})
        self.assertIn("netWeight", errors)

        errors, _ = build_validation_errors({"grossWeight": "15", "netWeight": "10"})
        self.assertNotIn("netWeight", errors)

    def test_negative_or_imprecise_weights_rejected(self) -> None:
        errors, _ = build_validation_errors({"netWeight": "-1.5"})
        self.assertIn("netWeight", errors)

        errors, _ = build_validation_errors({"netWeight": "1.555"})
        self.assertIn("netWeight", errors)

        errors, _ = build_validation_errors({"netWeight": "10.00"})
        self.assertNotIn("netWeight", errors)

    def test_price_unit_must_be_positive(self) -> None:
        errors, _ = build_validation_errors({"purchasePriceUnit": "0"})
        self.assertIn("purchasePriceUnit", errors)

        errors, _ = build_validation_errors({"financePriceUnit": "-5"})
        self.assertIn("financePriceUnit", errors)

        errors, _ = build_validation_errors({"purchasePriceUnit": "100"})
        self.assertNotIn("purchasePriceUnit", errors)

    def test_material_number_format_validated(self) -> None:
        errors, _ = build_validation_errors({"materialNumber": "1234567890"})
        self.assertIn("materialNumber", errors)

        errors, _ = build_validation_errors({"materialNumber": "R123456789"})
        self.assertNotIn("materialNumber", errors)

    def test_non_configured_values_rejected(self) -> None:
        errors, _ = build_validation_errors({"currencyCode": "GBP"})
        self.assertIn("currencyCode", errors)

        errors, _ = build_validation_errors({"currencyCode": "AED"})
        self.assertNotIn("currencyCode", errors)

    def test_delivery_time_and_tolerance_ranges(self) -> None:
        errors, _ = build_validation_errors({"plannedDeliveryTime": "1000"})
        self.assertIn("plannedDeliveryTime", errors)

        errors, _ = build_validation_errors({"grProcessingTime": "120"})
        self.assertIn("grProcessingTime", errors)

        errors, _ = build_validation_errors({"underDeliveryTolerance": "150"})
        self.assertIn("underDeliveryTolerance", errors)

        errors, _ = build_validation_errors({"plannedDeliveryTime": "99"})
        self.assertNotIn("plannedDeliveryTime", errors)