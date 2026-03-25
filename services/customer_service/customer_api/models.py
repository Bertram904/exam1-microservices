from django.conf import settings
from django.db import models


class Cart(models.Model):
    """
    Customer cart stored in MySQL (customer-service DB).

    It references Django's built-in User model.
    """

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "customer_cart"


class CartItem(models.Model):
    class ProductType(models.TextChoices):
        LAPTOP = "laptop"
        MOBILE = "mobile"

    cart = models.ForeignKey(Cart, related_name="items", on_delete=models.CASCADE)
    product_type = models.CharField(max_length=16, choices=ProductType.choices)
    product_id = models.PositiveIntegerField()
    qty = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "customer_cart_items"
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "product_type", "product_id"],
                name="uniq_cart_item",
            )
        ]

