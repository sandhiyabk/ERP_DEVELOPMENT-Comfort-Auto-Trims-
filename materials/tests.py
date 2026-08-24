import json
import shutil
import subprocess
from pathlib import Path

from django.test import Client, SimpleTestCase, TestCase, override_settings

from .models import MaterialDraft
from .services import (
    generate_material_number,
    get_missing_required_fields,
    build_validation_errors,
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
        self.assertContains(response, "This field is required.")
        self.assertContains(response, "Missing required fields in:")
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
            "baseUnitOfMeasure": "PCE",
            "materialGroupGeneral": "10193",
            "hsnSacCode": "94019900",
            "salesOrgDistChain": "1000/10",
            "deliveringPlant": "1100",
            "plant": "1100",
            "purchasingGroup": "BUY1",
            "mrpType": "01",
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

# Create your tests here.


class MaterialUiValidationTests(SimpleTestCase):
    def test_ui_submit_blocked_on_missing_required_fields_and_save_draft_allowed(self) -> None:
        node = shutil.which("node")
        if not node:
            self.skipTest("node.js not available")
        script = Path(__file__).resolve().parent / "tests_ui.js"
        result = subprocess.run([node, str(script)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, msg=f"{result.stdout}\n{result.stderr}")


API_REQUIRED_PAYLOAD = {
    "companyId": "COAT",
    "materialDesc": "API Submit Flow",
    "materialType": "RAW",
    "baseUnit": "PCE",
    "hsnSac": "94019900",
    "salesOrg": "HSR1",
    "plant": "HSR1",
    "procurementType": "EX",
    "currencyCode": "INR",
    "valueGroup": "RM",
}


@override_settings(ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
class MaterialApiTests(TestCase):
    def setUp(self) -> None:
        self.client = Client()

    def _post_json(self, url: str, data: dict):
        return self.client.post(url, data=json.dumps(data), content_type="application/json")

    def test_list_returns_empty_when_database_empty(self) -> None:
        response = self.client.get("/api/materials/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["materials"], [])

    def test_save_creates_draft_without_required_validation(self) -> None:
        response = self._post_json("/api/materials/save/", {"payload": {"materialDesc": "Partial Draft"}})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        self.assertTrue(MaterialDraft.objects.filter(status="draft", material_description="Partial Draft").exists())

    def test_submit_blocks_when_required_fields_missing(self) -> None:
        response = self._post_json("/api/materials/submit/", {"payload": {"materialDesc": "Incomplete"}})

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["ok"])
        self.assertIn("companyId", response.json()["errors"])
        self.assertNotIn("materialDesc", response.json()["errors"])
        self.assertEqual(MaterialDraft.objects.count(), 0)

    def test_submit_persists_pending_when_required_fields_present(self) -> None:
        response = self._post_json("/api/materials/submit/", {"payload": API_REQUIRED_PAYLOAD})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        self.assertTrue(MaterialDraft.objects.filter(status="pending", material_description="API Submit Flow").exists())

    def test_saved_material_appears_in_list(self) -> None:
        MaterialDraft.objects.create(
            material_number="R123456789",
            material_description="Persisted",
            material_type="RAW",
            status="draft",
            payload={"materialDesc": "Persisted", "materialType": "RAW", "baseUnit": "PCE", "plant": "HSR1"},
        )
        response = self.client.get("/api/materials/")
        materials = response.json()["materials"]
        self.assertEqual(len(materials), 1)
        self.assertEqual(materials[0]["materialNumber"], "R123456789")
        self.assertEqual(materials[0]["status"], "draft")

    def test_status_update_persists(self) -> None:
        draft = MaterialDraft.objects.create(material_number="R123456788", material_description="A", status="pending", payload={})
        response = self._post_json(
            "/api/materials/status/",
            {"materials": [{"id": draft.id, "materialNumber": draft.material_number}], "status": "approved"},
        )

        self.assertEqual(response.status_code, 200)
        draft.refresh_from_db()
        self.assertEqual(draft.status, "approved")

    def test_delete_removes_material(self) -> None:
        draft = MaterialDraft.objects.create(material_number="R123456787", material_description="A", status="draft", payload={})
        response = self._post_json("/api/materials/delete/", {"id": draft.id, "materialNumber": draft.material_number})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(MaterialDraft.objects.filter(id=draft.id).exists())


class AccountSwitchingTests(TestCase):
    def test_dashboard_renders_account_switching_logic(self) -> None:
        response = self.client.get("/")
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
            "baseUnitOfMeasure": "PCE",
            "materialGroupGeneral": "10193",
            "hsnSacCode": "94019900",
            "salesOrgDistChain": "1000/10",
            "deliveringPlant": "1100",
            "plant": "1100",
            "purchasingGroup": "BUY1",
            "mrpType": "01",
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
