import os
from typing import Any, Dict, List, Optional

import requests
from django.contrib.auth import authenticate, get_user_model
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Cart, CartItem


def _get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default)


def call_json(
    method: str,
    url: str,
    *,
    params: Optional[Dict[str, Any]] = None,
    json: Optional[Dict[str, Any]] = None,
    timeout: int = 6,
) -> Dict[str, Any]:
    resp = requests.request(method=method, url=url, params=params, json=json, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"status": "ok"})


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        password = request.data.get("password") or ""
        first_name = (request.data.get("first_name") or "").strip()
        last_name = (request.data.get("last_name") or "").strip()

        if not email or not password:
            return Response({"detail": "email and password are required"}, status=400)

        UserModel = get_user_model()
        if UserModel.objects.filter(username=email).exists():
            return Response({"detail": "User already exists"}, status=409)

        user = UserModel.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )
        Cart.objects.get_or_create(user=user)
        return Response({"id": user.id, "email": user.email}, status=201)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        password = request.data.get("password") or ""

        if not email or not password:
            return Response({"detail": "email and password are required"}, status=400)

        user = authenticate(username=email, password=password)
        if not user:
            return Response({"detail": "Invalid credentials"}, status=401)

        refresh = RefreshToken.for_user(user)
        return Response({"access": str(refresh.access_token), "refresh": str(refresh)})


class ProductSearchView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        q = (request.query_params.get("q") or "").strip()
        limit = int(request.query_params.get("limit") or 20)
        limit = max(1, min(limit, 50))

        laptop_base = _get_env("LAPTOP_SERVICE_URL", "http://laptop-service:8000")
        mobile_base = _get_env("MOBILE_SERVICE_URL", "http://mobile-service:8000")

        laptops_url = f"{laptop_base}/api/catalog/laptops/search/"
        mobiles_url = f"{mobile_base}/api/catalog/mobiles/search/"

        try:
            laptop_data = call_json("GET", laptops_url, params={"q": q, "limit": str(limit)}, timeout=6)
            mobile_data = call_json("GET", mobiles_url, params={"q": q, "limit": str(limit)}, timeout=6)
        except requests.RequestException as exc:
            return Response({"detail": f"Catalog service error: {exc}"}, status=502)

        laptop_items = laptop_data.get("items", [])
        mobile_items = mobile_data.get("items", [])

        combined: List[Dict[str, Any]] = []
        for item in laptop_items:
            combined.append({"product_type": "laptop", "product": item})
        for item in mobile_items:
            combined.append({"product_type": "mobile", "product": item})

        return Response({"items": combined})


class LaptopDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, product_id: int):
        laptop_base = _get_env("LAPTOP_SERVICE_URL", "http://laptop-service:8000")
        recommend_base = _get_env("RECOMMEND_SERVICE_URL", "http://recommend-service:8000")

        laptop_url = f"{laptop_base}/api/catalog/laptops/{product_id}/"
        reviews_url = f"{recommend_base}/api/reviews/"

        try:
            laptop_data = call_json("GET", laptop_url, timeout=6)
            reviews_data = call_json(
                "GET",
                reviews_url,
                params={"product_type": "laptop", "product_id": str(product_id)},
                timeout=6,
            )
        except requests.RequestException as exc:
            return Response({"detail": f"Service error: {exc}"}, status=502)

        return Response(
            {
                "product_type": "laptop",
                "product": laptop_data.get("item"),
                "rating_summary": reviews_data.get("rating_summary"),
                "comments": reviews_data.get("comments"),
            }
        )


class MobileDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, product_id: int):
        mobile_base = _get_env("MOBILE_SERVICE_URL", "http://mobile-service:8000")
        recommend_base = _get_env("RECOMMEND_SERVICE_URL", "http://recommend-service:8000")

        mobile_url = f"{mobile_base}/api/catalog/mobiles/{product_id}/"
        reviews_url = f"{recommend_base}/api/reviews/"

        try:
            mobile_data = call_json("GET", mobile_url, timeout=6)
            reviews_data = call_json(
                "GET",
                reviews_url,
                params={"product_type": "mobile", "product_id": str(product_id)},
                timeout=6,
            )
        except requests.RequestException as exc:
            return Response({"detail": f"Service error: {exc}"}, status=502)

        return Response(
            {
                "product_type": "mobile",
                "product": mobile_data.get("item"),
                "rating_summary": reviews_data.get("rating_summary"),
                "comments": reviews_data.get("comments"),
            }
        )


class CartItemsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        items = [
            {
                "product_type": it.product_type,
                "product_id": it.product_id,
                "qty": it.qty,
            }
            for it in cart.items.all().order_by("-updated_at")
        ]
        return Response({"items": items})

    def post(self, request):
        product_type = request.data.get("product_type")
        product_id = request.data.get("product_id")
        qty = request.data.get("qty", 1)

        if product_type not in ("laptop", "mobile"):
            return Response({"detail": "Invalid product_type"}, status=400)

        try:
            product_id = int(product_id)
            qty = int(qty)
        except (TypeError, ValueError):
            return Response({"detail": "Invalid product_id/qty"}, status=400)

        if product_id <= 0:
            return Response({"detail": "product_id must be > 0"}, status=400)
        if qty <= 0:
            return Response({"detail": "qty must be > 0"}, status=400)

        cart, _ = Cart.objects.get_or_create(user=request.user)

        item, created = CartItem.objects.get_or_create(
            cart=cart,
            product_type=product_type,
            product_id=product_id,
            defaults={"qty": 0},
        )

        # Inventory check to avoid overselling.
        # Staff service is the source of truth for stock quantities.
        staff_base = _get_env("STAFF_SERVICE_URL", "http://staff-service:8000")
        inventory_url = f"{staff_base}/api/staff/inventory/"
        try:
            inv_data = call_json(
                "GET",
                inventory_url,
                params={"product_type": product_type, "product_id": str(product_id)},
                timeout=4,
            )
        except requests.RequestException as exc:
            return Response({"detail": f"Inventory service error: {exc}"}, status=502)

        available_qty = int(inv_data.get("quantity") or 0)
        desired_qty = int(item.qty) + qty
        if desired_qty > available_qty:
            return Response(
                {
                    "detail": "Not enough stock",
                    "available_qty": available_qty,
                    "requested_qty": desired_qty,
                },
                status=409,
            )

        item.qty = desired_qty
        item.save(update_fields=["qty", "updated_at"])

        cart_items = [
            {"product_type": it.product_type, "product_id": it.product_id, "qty": it.qty}
            for it in cart.items.all()
        ]

        # Trigger recommendation right after cart modification.
        recommend_base = _get_env("RECOMMEND_SERVICE_URL", "http://recommend-service:8000")
        reco_url = f"{recommend_base}/api/recommendations/"

        try:
            reco_data = call_json(
                "POST",
                reco_url,
                json={"user_id": request.user.id, "cart_items": cart_items},
                timeout=8,
            )
        except requests.RequestException as exc:
            # Still return cart successfully even if recommendation fails.
            reco_data = {"recommendations": [], "detail": str(exc)}

        return Response(
            {
                "cart": {"items": cart_items},
                "recommendations": reco_data.get("recommendations", []),
            },
            status=201,
        )

