from unittest import mock
from django.db import IntegrityError
from django.test import TestCase

from materials.models import MaterialDraft
from materials.services import format_relative_time, generate_unique_material_number
from materials.views import _record_summary, serialize_material


class MaterialDraftModelTests(TestCase):
    def test_material_draft_creation(self):
        draft = MaterialDraft.objects.create(
            material_number="R123456789",
            material_description="Test Material",
            material_type="RAW",
            status="draft",
            payload={"companyId": "COAT"},
        )
        self.assertEqual(str(draft), "R123456789")
        self.assertEqual(draft.status, "draft")
        self.assertEqual(MaterialDraft.objects.count(), 1)

    def test_database_enforces_material_number_uniqueness(self) -> None:
        MaterialDraft.objects.create(material_number="R123999888", material_description="First")
        with self.assertRaises(IntegrityError):
            MaterialDraft.objects.create(material_number="R123999888", material_description="Duplicate")

    def test_new_drafts_default_status_and_payload(self) -> None:
        material = MaterialDraft.objects.create(material_number="R123123123")
        self.assertEqual(material.status, "draft")
        self.assertEqual(material.payload, {})


class MaterialSerializationConstraintTests(TestCase):
    def test_empty_description_serialized_as_untitled(self) -> None:
        draft = MaterialDraft.objects.create(material_number="R777888999", material_description="", payload={})
        serialized = serialize_material(draft)
        self.assertEqual(serialized["materialDesc"], "Untitled material")

    def test_alternate_field_names_accepted(self) -> None:
        draft = MaterialDraft.objects.create(
            material_number="R777888888", payload={"materialDescription": "Alternate Desc", "materialType": "RAW", "baseUnit": "PCE", "plant": "1100"}
        )
        summary = _record_summary(draft.payload)
        self.assertEqual(summary["materialDesc"], "Alternate Desc")

    def test_default_base_unit_plant_submitter_values(self) -> None:
        draft = MaterialDraft.objects.create(material_number="R666555444", payload={})
        summary = _record_summary(draft.payload)
        self.assertEqual(summary["baseUnit"], "PCE")
        self.assertEqual(summary["plant"], "1100")
        self.assertEqual(summary["submittedBy"], "Sreekanth K")

    def test_relative_timestamps_computed_correctly(self) -> None:
        draft = MaterialDraft.objects.create(material_number="R555444333", material_description="Time test", status="draft")
        rel_time = format_relative_time(draft.updated_at)
        self.assertTrue("ago" in rel_time.lower() or "just now" in rel_time.lower())


class MaterialNumberGenerationTests(TestCase):
    def test_generate_unique_material_number_skips_existing_number(self) -> None:
        MaterialDraft.objects.create(material_number="R111222334", material_description="Taken")
        with mock.patch(
            "materials.services.generate_material_number", side_effect=["R111222334", "R555555555"]
        ) as mocked:
            number = generate_unique_material_number({"materialType": "RAW"})
        self.assertEqual(number, "R555555555")
        self.assertEqual(mocked.call_count, 2)

    def test_generate_unique_material_number_honors_exclude_id(self) -> None:
        taken = MaterialDraft.objects.create(material_number="R111222335", material_description="Own row")
        with mock.patch("materials.services.generate_material_number", return_value="R111222335") as mocked:
            number = generate_unique_material_number({"materialType": "RAW"}, exclude_id=taken.id)
        self.assertEqual(number, "R111222335")
        self.assertEqual(mocked.call_count, 1)

    def test_generated_number_matches_material_type_prefix(self) -> None:
        draft = MaterialDraft.objects.create(material_number="R999888777", material_description="Seed")
        number = generate_unique_material_number({"materialType": "SEMI"})
        self.assertTrue(number.startswith("S"))
        self.assertEqual(len(number), 10)
        self.assertNotEqual(number, "R999888777")