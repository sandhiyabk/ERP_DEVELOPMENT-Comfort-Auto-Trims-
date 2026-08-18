from django.urls import path
from . import views

app_name = 'materials'

urlpatterns = [
    path('', views.material_workspace, name='workspace'),
    path('create/', views.create_material, name='create'),
    path('<int:pk>/', views.material_detail, name='detail'),
    path('<int:pk>/edit/', views.edit_material, name='edit'),
    path('<int:pk>/save-draft/', views.save_draft, name='save_draft'),
    path('<int:pk>/submit/', views.submit_material, name='submit'),
]
