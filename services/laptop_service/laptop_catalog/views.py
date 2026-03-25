from typing import List

from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Laptop


class LaptopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Laptop
        fields = ["id", "name", "brand", "price", "specs", "created_at"]


class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"status": "ok"})


class LaptopSearchView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        q = (request.query_params.get("q") or "").strip()
        limit = int(request.query_params.get("limit") or 20)
        limit = max(1, min(limit, 50))

        qs = Laptop.objects.all()
        if q:
            qs = qs.filter(name__icontains=q) | qs.filter(brand__icontains=q)

        qs = qs.distinct()[:limit]
        return Response({"items": LaptopSerializer(qs, many=True).data})


class LaptopDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, product_id: int):
        try:
            laptop = Laptop.objects.get(pk=product_id)
        except Laptop.DoesNotExist:
            return Response({"detail": "Laptop not found"}, status=404)
        return Response({"item": LaptopSerializer(laptop).data})


class LaptopBulkView(APIView):
    """
    Bulk fetch by ids for recommendation/review flows.

    Example: GET /api/catalog/laptops/bulk/?ids=1,2,3
    """

    permission_classes = [AllowAny]

    def get(self, request):
        ids_raw = request.query_params.get("ids") or ""
        ids: List[int] = []
        for part in ids_raw.split(","):
            part = part.strip()
            if not part:
                continue
            try:
                ids.append(int(part))
            except ValueError:
                pass

        if not ids:
            return Response({"items": []})

        qs = Laptop.objects.filter(pk__in=ids).order_by("-created_at")
        return Response({"items": LaptopSerializer(qs, many=True).data})

