from django.db import models


class InventoryItem(models.Model):
    """
    Inventory records for both Laptop and Mobile SKUs.

    Stored in MySQL (staff-service DB).
    """

    class ProductType(models.TextChoices):
        LAPTOP = "laptop"
        MOBILE = "mobile"

    product_type = models.CharField(max_length=16, choices=ProductType.choices)
    product_id = models.PositiveIntegerField()
    quantity = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "staff_inventory"
        constraints = [
            models.UniqueConstraint(
                fields=["product_type", "product_id"],
                name="uniq_inventory_product",
            )
        ]

    def __str__(self) -> str:
        return f"{self.product_type}:{self.product_id} -> {self.quantity}"

