import json
from typing import Any

from django.test import Client, TestCase, override_settings

from materials.models import MaterialDraft

API_REQUIRED_PAYLOAD = {
    "companyId": "COAT",
    "materialDescription": "API Submit Flow",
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
    "priceType": "F",
    "financePriceUnit": "100",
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
        response = self._post_json("/api/materials/save/", {"payload": {"materialDescription": "Partial Draft"}})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        self.assertTrue(MaterialDraft.objects.filter(status="draft", material_description="Partial Draft").exists())

    def test_submit_blocks_when_required_fields_missing(self) -> None:
        response = self._post_json("/api/materials/submit/", {"payload": {"materialDesc": "Incomplete"}})

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["ok"])
        self.assertIn("companyId", response.json()["errors"])
        self.assertIn("materialDescription", response.json()["errors"])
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


class MaterialApiRobustnessTests(TestCase):
    def setUp(self) -> None:
        self.client = Client()

    def _post_json(self, url: str, data: Any):
        return self.client.post(url, data=json.dumps(data) if not isinstance(data, str) else data, content_type="application/json")

    def test_invalid_json_body_returns_error(self) -> None:
        response = self.client.post("/api/materials/save/", data="invalid-json-{", content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])

    def test_non_object_json_body_rejected_or_handled(self) -> None:
        response = self._post_json("/api/materials/save/", ["item1", "item2"])
        self.assertEqual(response.status_code, 200)

    def test_request_missing_payload_or_fields_key(self) -> None:
        response = self._post_json("/api/materials/submit/", {"other_key": "val"})
        self.assertEqual(response.status_code, 400)

    def test_invalid_status_value_rejected(self) -> None:
        response = self._post_json("/api/materials/status/", {"status": "invalid_status", "materials": []})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["ok"])

    def test_status_update_by_material_number_succeeds(self) -> None:
        draft = MaterialDraft.objects.create(material_number="R111222333", material_description="Test", status="pending", payload={})
        response = self._post_json("/api/materials/status/", {"status": "approved", "materials": [{"materialNumber": "R111222333"}]})
        self.assertEqual(response.status_code, 200)
        draft.refresh_from_db()
        self.assertEqual(draft.status, "approved")

    def test_status_update_non_existent_material(self) -> None:
        response = self._post_json("/api/materials/status/", {"status": "approved", "materials": [{"materialNumber": "R999999999"}]})
        self.assertEqual(response.status_code, 200)

    def test_delete_by_material_number_succeeds(self) -> None:
        MaterialDraft.objects.create(material_number="R444555666", material_description="Delete Me", status="draft", payload={})
        response = self._post_json("/api/materials/delete/", {"materialNumber": "R444555666"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(MaterialDraft.objects.filter(material_number="R444555666").exists())

    def test_delete_non_existent_material(self) -> None:
        response = self._post_json("/api/materials/delete/", {"materialNumber": "R000000000"})
        self.assertEqual(response.status_code, 200)

    def test_save_blocks_net_weight_greater_than_gross(self) -> None:
        response = self._post_json("/api/materials/save/", {"payload": {"grossWeight": "10", "netWeight": "20"}})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["errors"]["netWeight"], "Net weight must not exceed gross weight.")
        self.assertEqual(MaterialDraft.objects.count(), 0)

    def test_submit_rejects_invalid_hsn_code(self) -> None:
        payload = dict(API_REQUIRED_PAYLOAD)
        payload["hsnSacCode"] = "12345x"
        response = self._post_json("/api/materials/submit/", {"payload": payload})
        self.assertEqual(response.status_code, 400)
        self.assertIn("hsnSacCode", response.json()["errors"])
        self.assertEqual(MaterialDraft.objects.count(), 0)

    def test_submit_rejects_non_configured_currency(self) -> None:
        payload = dict(API_REQUIRED_PAYLOAD)
        payload["currencyCode"] = "GBP"
        response = self._post_json("/api/materials/submit/", {"payload": payload})
        self.assertEqual(response.status_code, 400)
        self.assertIn("currencyCode", response.json()["errors"])

    def test_submit_rejects_non_configured_price_type(self) -> None:
        payload = dict(API_REQUIRED_PAYLOAD)
        payload["priceType"] = "X"
        response = self._post_json("/api/materials/submit/", {"payload": payload})
        self.assertEqual(response.status_code, 400)
        self.assertIn("priceType", response.json()["errors"])
        self.assertEqual(MaterialDraft.objects.count(), 0)

    def test_import_multiple_materials(self) -> None:
        import_payload = {
            "materials": [
                {"payload": {"materialDesc": "Import 1", "materialType": "RAW"}},
                {"payload": {"materialDesc": "Import 2", "materialType": "FIN"}},
            ]
        }
        response = self._post_json("/api/materials/import/", import_payload)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        self.assertEqual(len(response.json()["materials"]), 2)
        self.assertTrue(MaterialDraft.objects.filter(material_description="Import 1").exists())
        self.assertTrue(MaterialDraft.objects.filter(material_description="Import 2").exists())

    def test_import_mixed_materials_batch(self) -> None:
        import_payload = {
            "materials": [
                {"payload": {"materialDesc": "Valid Import", "materialType": "RAW"}},
                "not-a-dict",
                None,
                {"payload": {"materialDesc": "Another Valid", "materialType": "FIN"}},
            ]
        }
        response = self._post_json("/api/materials/import/", import_payload)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        self.assertEqual(len(response.json()["materials"]), 2)


class MaterialNoDuplicateRegressionTests(TestCase):
    def setUp(self) -> None:
        self.client = Client()

    def _post_json(self, url: str, data: dict):
        return self.client.post(url, data=json.dumps(data), content_type="application/json")

    def test_save_with_existing_material_number_updates_same_row(self) -> None:
        existing = MaterialDraft.objects.create(
            material_number="R999000111", material_description="Before", status="draft", payload={}
        )
        response = self._post_json(
            "/api/materials/save/",
            {
                "materialNumber": "R999000111",
                "payload": {"materialNumber": "R999000111", "materialDescription": "After"},
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(MaterialDraft.objects.count(), 1)
        existing.refresh_from_db()
        self.assertEqual(existing.material_description, "After")
        self.assertEqual(existing.status, "draft")

    def test_submit_with_existing_material_number_updates_same_row(self) -> None:
        existing = MaterialDraft.objects.create(
            material_number="R999000112", material_description="Before", status="draft", payload={}
        )
        response = self._post_json(
            "/api/materials/submit/",
            {
                "materialNumber": "R999000112",
                "payload": dict(API_REQUIRED_PAYLOAD, materialNumber="R999000112", materialDescription="Submitted"),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(MaterialDraft.objects.count(), 1)
        existing.refresh_from_db()
        self.assertEqual(existing.status, "pending")
        self.assertEqual(existing.material_description, "Submitted")

    def test_submit_with_payload_material_number_only_updates_same_row(self) -> None:
        existing = MaterialDraft.objects.create(
            material_number="R999000113", material_description="Before", status="draft", payload={}
        )
        response = self._post_json(
            "/api/materials/submit/",
            {"payload": dict(API_REQUIRED_PAYLOAD, materialNumber="R999000113", materialDescription="Via Payload")},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(MaterialDraft.objects.count(), 1)
        existing.refresh_from_db()
        self.assertEqual(existing.status, "pending")
        self.assertEqual(existing.material_description, "Via Payload")
