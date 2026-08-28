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

    def test_description_minimum_length_validation(self) -> None:
        errors, _ = build_validation_errors({"materialDescription": "AB"})
        self.assertIn("materialDescription", errors)

        errors, _ = build_validation_errors({"materialDescription": "ABC"})
        self.assertNotIn("materialDescription", errors)

    def test_description_must_contain_alphanumeric_character(self) -> None:
        errors, _ = build_validation_errors({"materialDescription": "---@@@+++"})
        self.assertIn("materialDescription", errors)

        errors, _ = build_validation_errors({"materialDescription": "Black Marine Grade Vinyl - Diamond Textured"})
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

    def test_ean_upc_must_be_digits(self) -> None:
        errors, _ = build_validation_errors({"eanUpc": "8901234567a"})
        self.assertIn("eanUpc", errors)

        errors, _ = build_validation_errors({"eanUpc": "89012345678901"})
        self.assertNotIn("eanUpc", errors)

    def test_stock_values_must_be_whole_numbers(self) -> None:
        errors, _ = build_validation_errors({"safetyStock": "-1"})
        self.assertIn("safetyStock", errors)

        errors, _ = build_validation_errors({"safetyStock": "1.5"})
        self.assertIn("safetyStock", errors)

        errors, _ = build_validation_errors({"safetyStock": "120"})
        self.assertNotIn("safetyStock", errors)

    def test_over_delivery_tolerance_range_and_format(self) -> None:
        errors, _ = build_validation_errors({"overDeliveryTolerance": "50.123"})
        self.assertIn("overDeliveryTolerance", errors)

        errors, _ = build_validation_errors({"overDeliveryTolerance": "12.5"})
        self.assertNotIn("overDeliveryTolerance", errors)

    def test_price_unit_decimal_precision(self) -> None:
        errors, _ = build_validation_errors({"purchasePriceUnit": "10.001"})
        self.assertIn("purchasePriceUnit", errors)

        errors, _ = build_validation_errors({"financePriceUnit": "1.5"})
        self.assertNotIn("financePriceUnit", errors)

    def test_gross_weight_precision(self) -> None:
        errors, _ = build_validation_errors({"grossWeight": "1000000"})
        self.assertIn("grossWeight", errors)

        errors, _ = build_validation_errors({"grossWeight": "999999"})
        self.assertNotIn("grossWeight", errors)

    def test_non_configured_price_type_rejected(self) -> None:
        errors, _ = build_validation_errors({"priceType": "X"})
        self.assertIn("priceType", errors)

        errors, _ = build_validation_errors({"priceType": "L"})
        self.assertNotIn("priceType", errors)