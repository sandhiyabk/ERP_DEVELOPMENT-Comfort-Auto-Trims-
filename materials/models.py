from django.db import models


class MaterialDraft(models.Model):
    material_number = models.CharField(max_length=32, unique=True)
    material_description = models.CharField(max_length=255, blank=True)
    material_type = models.CharField(max_length=16, blank=True)
    status = models.CharField(max_length=24, default="draft")
    payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return self.material_number

# Create your models here.
