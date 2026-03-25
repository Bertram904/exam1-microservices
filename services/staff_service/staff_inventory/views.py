from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import InventoryItem


class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"status": "ok"})


class InventoryUpdateView(APIView):
    """
    Update stock quantity for a product.

    Request JSON:
    {
      "product_type": "laptop" | "mobile",
      "product_id": 123,
      "delta": 5
    }
    """

    permission_classes = [AllowAny]

    def post(self, request):
        product_type = request.data.get("product_type")
        product_id = request.data.get("product_id")
        delta = request.data.get("delta")

        if product_type not in ("laptop", "mobile"):
            return Response({"detail": "Invalid product_type"}, status=400)
        try:
            product_id = int(product_id)
            delta = int(delta)
        except (TypeError, ValueError):
            return Response({"detail": "Invalid product_id/delta"}, status=400)

        obj, _ = InventoryItem.objects.get_or_create(
            product_type=product_type,
            product_id=product_id,
            defaults={"quantity": 0},
        )
        next_qty = int(obj.quantity) + delta
        if next_qty < 0:
            return Response({"detail": "Inventory cannot be negative"}, status=409)
        obj.quantity = next_qty
        obj.save(update_fields=["quantity", "updated_at"])

        return Response(
            {
                "product_type": obj.product_type,
                "product_id": obj.product_id,
                "quantity": obj.quantity,
            }
        )


class InventoryGetView(APIView):
    """
    Read current available inventory.

    Query parameters:
      - product_type: "laptop" | "mobile"
      - product_id: integer
    """

    permission_classes = [AllowAny]

    def get(self, request):
        product_type = request.query_params.get("product_type") or ""
        product_id = request.query_params.get("product_id") or ""

        if product_type not in ("laptop", "mobile"):
            return Response({"detail": "Invalid product_type"}, status=400)

        try:
            product_id = int(product_id)
        except (TypeError, ValueError):
            return Response({"detail": "Invalid product_id"}, status=400)

        obj = InventoryItem.objects.filter(product_type=product_type, product_id=product_id).first()
        quantity = int(obj.quantity) if obj else 0

        return Response(
            {
                "product_type": product_type,
                "product_id": product_id,
                "quantity": quantity,
            }
        )


class InventorySetView(APIView):
    """
    Set stock quantity to an absolute value.

    Request JSON:
    {
      "product_type": "laptop" | "mobile",
      "product_id": 123,
      "quantity": 50
    }
    """

    permission_classes = [AllowAny]

    def post(self, request):
        product_type = request.data.get("product_type")
        product_id = request.data.get("product_id")
        quantity = request.data.get("quantity")

        if product_type not in ("laptop", "mobile"):
            return Response({"detail": "Invalid product_type"}, status=400)

        try:
            product_id = int(product_id)
            quantity = int(quantity)
        except (TypeError, ValueError):
            return Response({"detail": "Invalid product_id/quantity"}, status=400)

        if quantity < 0:
            return Response({"detail": "quantity must be >= 0"}, status=400)

        obj, _ = InventoryItem.objects.get_or_create(
            product_type=product_type,
            product_id=product_id,
            defaults={"quantity": 0},
        )
        obj.quantity = quantity
        obj.save(update_fields=["quantity", "updated_at"])

        return Response(
            {
                "product_type": obj.product_type,
                "product_id": obj.product_id,
                "quantity": obj.quantity,
            }
        )

