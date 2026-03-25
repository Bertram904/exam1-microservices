from django.db import models


class Mobile(models.Model):
    """
    Catalog model for mobile phones.

    Stored in PostgreSQL (mobile-service DB).
    """

    name = models.CharField(max_length=200)
    brand = models.CharField(max_length=100, blank=True, default="")
    price = models.DecimalField(max_digits=12, decimal_places=2)
    specs = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "mobile_catalog"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.brand} {self.name}".strip()

