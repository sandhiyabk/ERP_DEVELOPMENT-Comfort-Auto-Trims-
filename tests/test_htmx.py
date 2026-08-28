from django.test import Client, TestCase, override_settings


@override_settings(ALLOWED_HOSTS=["testserver", "localhost", "127.0.0.1"])
class MaterialHtmxTests(TestCase):
    def setUp(self) -> None:
        self.client = Client()

    def test_step_partial_with_htmx_header(self) -> None:
        response = self.client.get("/steps/1/", HTTP_HX_REQUEST="true")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "materials/partials/_wizard_shell.html")

    def test_step_partial_without_htmx_header(self) -> None:
        response = self.client.get("/steps/1/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "materials/index.html")
