from django.db import IntegrityError
from django.test import TestCase

from materials.models import Material, MaterialDraft
from materials.services import format_relative_time
from materials.views import _record_summary, serialize_material


class MaterialModelTests(TestCase):
    def test_material_creation(self):
        draft = MaterialDraft.objects.create(
            material_number="R123456789",
            material_description="Test Material",
            material_type="RAW",
            status="draft",
            payload={"companyId": "COAT"},
        )
        self.assertEqual(str(draft), "R123456789")
        self.assertEqual(draft.status, "draft")
        self.assertEqual(Material.objects.count(), 1)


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
        self.assertEqual(summary["plant"], "HSR1")
        self.assertEqual(summary["submittedBy"], "Sreekanth K")

    def test_relative_timestamps_computed_correctly(self) -> None:
        draft = MaterialDraft.objects.create(material_number="R555444333", material_description="Time test", status="draft")
        rel_time = format_relative_time(draft.updated_at)
        self.assertTrue("ago" in rel_time.lower() or "just now" in rel_time.lower())

    def test_description_fields_stay_in_sync(self) -> None:
        material = Material(material_number="R333222111", description="Synced Desc")
        material.save()
        self.assertEqual(material.material_description, "Synced Desc")

        material2 = Material(material_number="R333222112", material_description="Also Synced")
        material2.save()
        self.assertEqual(material2.description, "Also Synced")

    def test_database_enforces_material_number_uniqueness(self) -> None:
        Material.objects.create(material_number="R123999888", material_description="First")
        with self.assertRaises(IntegrityError):
            Material.objects.create(material_number="R123999888", material_description="Duplicate")

    def test_new_materials_default_status_and_payload(self) -> None:
        material = Material.objects.create(material_number="R123123123")
        self.assertEqual(material.status, "draft")
        self.assertEqual(material.payload, {})
