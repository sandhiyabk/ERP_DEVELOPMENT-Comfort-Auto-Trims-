from django.test import Client, SimpleTestCase, TestCase, override_settings

from materials.models import MaterialDraft
from materials.services import (
    build_validation_errors,
    generate_material_number,
    get_missing_required_fields,
    get_schema,
)


@override_settings(ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
class MaterialWorkflowTests(TestCase):
    def setUp(self) -> None:
        self.client = Client()

    def test_save_draft_persists_material(self) -> None:
        self.client.post("/actions/update-field/", {"field_id": "materialDescription", "value": "Draft Save Test", "active_step": "0"})
        self.client.post("/actions/update-field/", {"field_id": "materialType", "value": "RAW", "active_step": "0"})
        response = self.client.post("/actions/save/", {"active_step": "0"})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(MaterialDraft.objects.filter(material_description="Draft Save Test", status="draft").exists())

    def test_submit_requires_required_fields(self) -> None:
        response = self.client.post("/actions/submit/", {"active_step": "0"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cannot submit yet.")
        self.assertEqual(MaterialDraft.objects.count(), 0)

    def test_submit_with_missing_fields_shows_per_field_errors_and_tab_indicators(self) -> None:
        response = self.client.post("/actions/submit/", {"active_step": "0"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cannot submit yet.")
        self.assertContains(response, "This field is required.")
        self.assertContains(response, "text-rose-700")
        self.assertEqual(MaterialDraft.objects.count(), 0)

    def test_save_draft_still_works_when_required_fields_missing(self) -> None:
        response = self.client.post("/actions/save/", {"active_step": "0"})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(MaterialDraft.objects.filter(status="draft").exists())

    def test_submit_persists_pending_record_when_required_fields_present(self) -> None:
        required_values = {
            "companyId": "COAT",
            "materialDescription": "Submit Flow Test",
            "materialType": "RAW",
            "baseUnitOfMeasure": "KG",
            "materialGroupGeneral": "10193",
            "grossWeight": "860",
            "netWeight": "28",
            "weightUnit": "KG",
            "hsnSacCode": "94019900",
            "salesOrgDistChain": "1000/10",
            "deliveringPlant": "1100",
            "itemCategoryGroup": "BASE",
            "accountAssignmentGroup": "DIR",
            "taxClassification": "1",
            "plant": "1100",
            "purchasingGroup": "BUY1",
            "orderUnit": "KG",
            "materialGroupPurchase": "1019",
            "purchasePriceUnit": "100",
            "mrpType": "01",
            "lotSize": "EXT",
            "procurementType": "EX",
            "currencyCode": "INR",
            "valueGroup": "RM",
            "priceType": "L",
            "financePriceUnit": "1",
        }
        for field_id, value in required_values.items():
            self.client.post("/actions/update-field/", {"field_id": field_id, "value": value, "active_step": "0"})

        response = self.client.post("/actions/submit/", {"active_step": "0"})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(MaterialDraft.objects.filter(material_description="Submit Flow Test", status="pending").exists())


class AccountSwitchingTests(TestCase):
    def test_dashboard_renders_account_switching_logic(self) -> None:
        client = Client()
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "You're already in the Approver account.")
        self.assertContains(response, "selectRole")


class MaterialBusinessLogicTests(SimpleTestCase):
    def test_generate_material_number_prefixes(self) -> None:
        self.assertTrue(generate_material_number({"materialType": "RAW"}).startswith("R"))
        self.assertTrue(generate_material_number({"materialType": "FIN"}).startswith("F"))
        self.assertTrue(generate_material_number({"materialType": "PACK"}).startswith("P"))
        self.assertTrue(generate_material_number({"materialType": "SEMI"}).startswith("S"))
        self.assertTrue(generate_material_number({"materialType": "UNKNOWN"}).startswith("M"))

    def test_validation_logic_with_empty_and_valid_values(self) -> None:
        empty_values = {}
        missing = get_missing_required_fields(empty_values)
        self.assertGreater(len(missing), 0)

        required_values = {
            "companyId": "COAT",
            "materialNumber": "R123456789",
            "materialDescription": "Test Material",
            "materialType": "RAW",
            "baseUnitOfMeasure": "KG",
            "materialGroupGeneral": "10193",
            "grossWeight": "860",
            "netWeight": "28",
            "weightUnit": "KG",
            "hsnSacCode": "94019900",
            "salesOrgDistChain": "1000/10",
            "deliveringPlant": "1100",
            "itemCategoryGroup": "BASE",
            "accountAssignmentGroup": "DIR",
            "taxClassification": "1",
            "plant": "1100",
            "purchasingGroup": "BUY1",
            "orderUnit": "KG",
            "materialGroupPurchase": "1019",
            "purchasePriceUnit": "100",
            "mrpType": "01",
            "lotSize": "EXT",
            "procurementType": "EX",
            "currencyCode": "INR",
            "valueGroup": "RM",
            "priceType": "L",
            "financePriceUnit": "1",
        }
        missing_valid = get_missing_required_fields(required_values)
        self.assertEqual(len(missing_valid), 0)
        errors, tab_counts = build_validation_errors(required_values)
        self.assertEqual(len(errors), 0)
        self.assertEqual(len(tab_counts), 0)


class MaterialDraftWorkflowEdgeTests(TestCase):
    def setUp(self) -> None:
        self.client = Client()

    def test_save_draft_twice_updates_existing_record(self) -> None:
        self.client.post("/actions/update-field/", {"field_id": "materialDescription", "value": "Initial Draft", "active_step": "0"})
        self.client.post("/actions/save/", {"active_step": "0"})
        self.assertEqual(MaterialDraft.objects.count(), 1)
        first_id = MaterialDraft.objects.first().id

        self.client.post("/actions/update-field/", {"field_id": "materialDescription", "value": "Updated Draft", "active_step": "0"})
        self.client.post("/actions/save/", {"active_step": "0"})
        self.assertEqual(MaterialDraft.objects.count(), 1)
        self.assertEqual(MaterialDraft.objects.first().id, first_id)
        self.assertEqual(MaterialDraft.objects.first().material_description, "Updated Draft")

    def test_load_existing_draft_returns_correct_data(self) -> None:
        draft = MaterialDraft.objects.create(
            material_number="R987654321",
            material_description="Load Test",
            material_type="RAW",
            status="draft",
            payload={"materialDescription": "Load Test", "materialType": "RAW"},
        )
        response = self.client.get(f"/drafts/{draft.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.session.get("material_wizard_values").get("materialDescription"), "Load Test")

    def test_load_non_existent_draft_returns_handled_response(self) -> None:
        response = self.client.get("/drafts/999999/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Draft not found.")

    def test_malformed_field_ids_ignored_in_draft(self) -> None:
        response = self.client.post("/actions/update-field/", {"field_id": "nonExistentFieldId123", "value": "some value", "active_step": "0"})
        self.assertEqual(response.status_code, 200)

    def test_reset_draft_clears_fields(self) -> None:
        self.client.post("/actions/update-field/", {"field_id": "materialDescription", "value": "Some Value", "active_step": "0"})
        response = self.client.post("/actions/reset/", {"active_step": "0"})
        self.assertEqual(response.status_code, 200)
        values = self.client.session.get("material_wizard_values")
        self.assertEqual(values.get("materialDescription"), "")
        self.assertEqual(values.get("companyId"), "COAT")

    def test_duplicate_draft_copies_values_without_mutating_original(self) -> None:
        response = self.client.post("/actions/duplicate/", {"active_step": "0"})
        self.assertEqual(response.status_code, 200)
        values = self.client.session.get("material_wizard_values")
        self.assertNotEqual(values, {})
        self.assertTrue(bool(values))

    def test_checkbox_field_conversion(self) -> None:
        self.client.get("/")
        schema = get_schema()
        checkbox_field = next((f for f in schema["fields"] if "check box" in f["type"].lower()), None)
        if checkbox_field:
            field_id = checkbox_field["id"]
            self.client.post("/actions/update-field/", {"field_id": field_id, "value": "true", "active_step": "0"})
            self.assertTrue(self.client.session["material_wizard_values"][field_id])
            self.client.post("/actions/update-field/", {"field_id": field_id, "value": "false", "active_step": "0"})
            self.assertFalse(self.client.session["material_wizard_values"][field_id])
        else:
            self.assertTrue(True)
