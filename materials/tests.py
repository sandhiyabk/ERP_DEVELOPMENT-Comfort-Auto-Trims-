from django.test import TestCase
from django.urls import reverse
from .models import Material
from .utils import generate_material_number


class MaterialWorkflowTests(TestCase):
    def test_generate_material_number_increments_per_type(self):
        material1 = Material.objects.create(
            material_number='RM-10001',
            material_type='RM',
            company_id='C001',
            description='Raw material one',
            base_uom='KG',
        )
        material2 = Material.objects.create(
            material_number='RM-10002',
            material_type='RM',
            company_id='C001',
            description='Raw material two',
            base_uom='KG',
        )
        next_number = generate_material_number('RM')
        self.assertEqual(next_number, 'RM-10003')

    def test_create_material_post_creates_draft(self):
        response = self.client.post(
            reverse('materials:create'),
            {
                'company_id': 'C100',
                'description': 'Test material',
                'material_type': 'FG',
                'base_uom': 'EA',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('materials:workspace'))
        material = Material.objects.get(company_id='C100')
        self.assertEqual(material.status, 'DRAFT')
        self.assertTrue(material.material_number.startswith('FG-'))
        self.assertEqual(material.description, 'Test material')

    def test_create_material_htmx_posts_redirect_to_workspace(self):
        response = self.client.post(
            reverse('materials:create'),
            {
                'company_id': 'C200',
                'description': 'HTMX material',
                'material_type': 'RM',
                'base_uom': 'KG',
            },
            HTTP_HX_REQUEST='true',
        )
        if response.status_code == 200 and 'hx-redirect' not in response:
            # Form might have failed - check for errors in context
            if 'form' in response.context:
                print('Form errors:', response.context['form'].errors)
        self.assertEqual(response.status_code, 200)
        # Django lowercases header names for access
        self.assertIn('hx-redirect', response)
        self.assertEqual(response['hx-redirect'], reverse('materials:workspace'))
        material = Material.objects.get(company_id='C200')
        self.assertEqual(material.status, 'DRAFT')

    def test_submit_material_changes_status_to_submitted(self):
        material = Material.objects.create(
            material_number='RM-10010',
            material_type='RM',
            company_id='C010',
            description='Submit candidate',
            base_uom='KG',
            hsn_sac_code='1234567890',
            gross_weight=10.0,
            status='DRAFT',
        )
        response = self.client.post(reverse('materials:submit', kwargs={'pk': material.pk}))
        self.assertEqual(response.status_code, 302)
        material.refresh_from_db()
        self.assertEqual(material.status, 'SUBMITTED')

    def test_submit_material_htmx(self):
        material = Material.objects.create(
            material_number='RM-10016',
            material_type='RM',
            company_id='C016',
            description='HTMX submit candidate',
            base_uom='KG',
            hsn_sac_code='1234567890',
            gross_weight=15.0,
            status='DRAFT',
        )
        response = self.client.post(
            reverse('materials:submit', kwargs={'pk': material.pk}),
            {
                'company_id': 'C016',
                'description': 'HTMX submit candidate',
                'material_type': 'RM',
                'base_uom': 'KG',
                'hsn_sac_code': '1234567890',
                'gross_weight': '15.0',
            },
            HTTP_HX_REQUEST='true',
        )
        self.assertEqual(response.status_code, 200)
        material.refresh_from_db()
        self.assertEqual(material.status, 'SUBMITTED')

    def test_submit_material_for_non_draft_redirects_to_detail(self):
        material = Material.objects.create(
            material_number='RM-10011',
            material_type='RM',
            company_id='C011',
            description='Already submitted',
            base_uom='KG',
            status='SUBMITTED',
        )
        response = self.client.post(reverse('materials:submit', kwargs={'pk': material.pk}))
        self.assertRedirects(response, reverse('materials:detail', kwargs={'pk': material.pk}))

    def test_edit_view_redirects_for_submitted_material(self):
        material = Material.objects.create(
            material_number='RM-10012',
            material_type='RM',
            company_id='C012',
            description='Submitted only',
            base_uom='KG',
            status='SUBMITTED',
        )
        response = self.client.get(reverse('materials:edit', kwargs={'pk': material.pk}))
        self.assertRedirects(response, reverse('materials:detail', kwargs={'pk': material.pk}))

    def test_workspace_filters_search_and_status(self):
        Material.objects.create(
            material_number='RM-10013',
            material_type='RM',
            company_id='COMP1',
            description='Filter test one',
            base_uom='KG',
            status='DRAFT',
        )
        Material.objects.create(
            material_number='FG-10014',
            material_type='FG',
            company_id='COMP2',
            description='Filter test two',
            base_uom='EA',
            status='SUBMITTED',
        )
        response = self.client.get(reverse('materials:workspace'), {'q': 'Filter test', 'status': 'DRAFT'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'RM-10013')
        self.assertNotContains(response, 'FG-10014')

    def test_submit_rejects_missing_required_finance_fields(self):
        material = Material.objects.create(
            material_number='RM-10015',
            material_type='RM',
            company_id='C015',
            description='Incomplete material',
            base_uom='KG',
            gross_weight=10,
            net_weight=8,
            weight_uom='KG',
            division='01',
            status='DRAFT',
        )
        response = self.client.post(reverse('materials:submit', kwargs={'pk': material.pk}))
        self.assertEqual(response.status_code, 200)
        material.refresh_from_db()
        self.assertEqual(material.status, 'DRAFT')
        self.assertContains(response, 'HSN/SAC Code')

    def test_create_material_with_submit_action_creates_submitted(self):
        response = self.client.post(
            reverse('materials:create'),
            {
                'action': 'submit',
                'company_id': 'C300',
                'description': 'Submitted on create',
                'material_type': 'RM',
                'base_uom': 'KG',
                'hsn_sac_code': '1234567890',
                'gross_weight': '20.0',
            },
        )
        self.assertEqual(response.status_code, 302)
        material = Material.objects.get(company_id='C300')
        self.assertEqual(material.status, 'SUBMITTED')

    def test_create_material_with_submit_action_missing_required_fields(self):
        response = self.client.post(
            reverse('materials:create'),
            {
                'action': 'submit',
                'company_id': 'C301',
                'description': 'Incomplete submit on create',
                'material_type': 'RM',
                'base_uom': 'KG',
                # missing hsn_sac_code and gross_weight
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Material.objects.filter(company_id='C301').exists())
        self.assertContains(response, 'HSN/SAC Code')
