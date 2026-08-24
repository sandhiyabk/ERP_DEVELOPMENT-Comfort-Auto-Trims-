from django.urls import path

from . import views

app_name = "materials"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("steps/<int:step>/", views.step_partial, name="step"),
    path("actions/update-field/", views.update_field, name="update_field"),
    path("actions/reset/", views.reset_draft, name="reset"),
    path("actions/duplicate/", views.duplicate_draft, name="duplicate"),
    path("actions/save/", views.save_draft, name="save"),
    path("actions/submit/", views.submit_draft, name="submit"),
    path("drafts/<int:draft_id>/", views.load_draft, name="load_draft"),
    path("api/materials/", views.material_list, name="material_list"),
    path("api/materials/save/", views.material_save, name="material_save"),
    path("api/materials/submit/", views.material_submit, name="material_submit"),
    path("api/materials/status/", views.material_status, name="material_status"),
    path("api/materials/delete/", views.material_delete, name="material_delete"),
    path("api/materials/import/", views.material_import, name="material_import"),
]
