import json
import os
from datetime import datetime
from typing import Any, Dict, List, Tuple

import redis
import requests
from pymongo import MongoClient
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


def _get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default)


def get_redis_client() -> redis.Redis:
    host = _get_env("REDIS_HOST", "redis")
    port = int(_get_env("REDIS_PORT", "6379"))
    # decode_responses=True => stored values are returned as str.
    return redis.Redis(host=host, port=port, decode_responses=True)


def get_mongo_collection():
    host = _get_env("MONGO_HOST", "mongo-reviews")
    port = int(_get_env("MONGO_PORT", "27017"))
    db_name = _get_env("MONGO_DB", "reviews_db")
    client = MongoClient(host=host, port=port, serverSelectionTimeoutMS=3000)
    db = client[db_name]
    # One collection for all product reviews.
    return db["reviews"]


def fetch_catalog_items(base_url: str, category: str, limit: int = 50) -> List[Dict[str, Any]]:
    """
    Fetch catalog items from laptop/mobile services.

    category: "laptops" or "mobiles"
    """
    url = f"{base_url}/api/catalog/{category}/search/"
    params = {"limit": str(limit), "q": ""}
    resp = requests.get(url, params=params, timeout=5)
    resp.raise_for_status()
    data = resp.json()
    return data.get("items", [])


class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"status": "ok"})


class ReviewsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        product_type = request.query_params.get("product_type")
        product_id = request.query_params.get("product_id")

        if product_type not in ("laptop", "mobile"):
            return Response({"detail": "Invalid product_type"}, status=400)
        try:
            product_id = int(product_id)
        except (TypeError, ValueError):
            return Response({"detail": "Invalid product_id"}, status=400)

        collection = get_mongo_collection()

        # rating summary via aggregation
        summary = list(
            collection.aggregate(
                [
                    {"$match": {"product_type": product_type, "product_id": product_id}},
                    {
                        "$group": {
                            "_id": None,
                            "avg_rating": {"$avg": "$rating"},
                            "count": {"$sum": 1},
                        }
                    },
                ]
            )
        )

        if summary:
            avg_rating = float(summary[0].get("avg_rating") or 0.0)
            count = int(summary[0].get("count") or 0)
        else:
            avg_rating = 0.0
            count = 0

        comments_cursor = collection.find(
            {"product_type": product_type, "product_id": product_id},
            {"_id": 0, "user_id": 1, "rating": 1, "comment": 1, "created_at": 1},
        ).sort("created_at", -1).limit(30)

        comments = list(comments_cursor)
        # Mongo returns datetime objects; DRF Response serializes them as ISO strings.
        return Response(
            {
                "rating_summary": {"avg_rating": avg_rating, "count": count},
                "comments": comments,
            }
        )

    def post(self, request):
        """
        Add a review document into MongoDB.

        Request JSON:
        {
          "product_type": "laptop" | "mobile",
          "product_id": 1,
          "user_id": 10,
          "rating": 1..5,
          "comment": "text"
        }
        """
        payload = request.data
        product_type = payload.get("product_type")
        product_id = payload.get("product_id")
        user_id = payload.get("user_id")
        rating = payload.get("rating")
        comment = payload.get("comment") or ""

        if product_type not in ("laptop", "mobile"):
            return Response({"detail": "Invalid product_type"}, status=400)
        try:
            product_id = int(product_id)
            user_id = int(user_id)
            rating = int(rating)
        except (TypeError, ValueError):
            return Response({"detail": "Invalid product_id/user_id/rating"}, status=400)

        if rating < 1 or rating > 5:
            return Response({"detail": "rating must be 1..5"}, status=400)

        collection = get_mongo_collection()
        doc = {
            "product_type": product_type,
            "product_id": product_id,
            "user_id": user_id,
            "rating": rating,
            "comment": comment,
            "created_at": datetime.utcnow(),
        }
        inserted = collection.insert_one(doc)
        return Response({"id": str(inserted.inserted_id)})


class RecommendationsView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        user_id = request.data.get("user_id")
        cart_items = request.data.get("cart_items") or []

        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            return Response({"detail": "Invalid user_id"}, status=400)

        cache_key = f"reco:{user_id}"
        r = get_redis_client()
        cached = r.get(cache_key)
        if cached:
            try:
                return Response(json.loads(cached))
            except json.JSONDecodeError:
                pass

        cart_set: set[Tuple[str, int]] = set()
        has_laptop = False
        has_mobile = False
        for it in cart_items:
            ptype = it.get("product_type")
            pid = it.get("product_id")
            if ptype not in ("laptop", "mobile"):
                continue
            try:
                pid = int(pid)
            except (TypeError, ValueError):
                continue
            cart_set.add((ptype, pid))
            if ptype == "laptop":
                has_laptop = True
            if ptype == "mobile":
                has_mobile = True

        laptop_base = _get_env("LAPTOP_SERVICE_URL", "http://laptop-service:8000")
        mobile_base = _get_env("MOBILE_SERVICE_URL", "http://mobile-service:8000")

        # Pull catalog lists (simple heuristic demo).
        laptops = fetch_catalog_items(laptop_base, "laptops", limit=50)
        mobiles = fetch_catalog_items(mobile_base, "mobiles", limit=50)

        recommended: List[Dict[str, Any]] = []
        limit_each = 5

        def add_from(items: List[Dict[str, Any]], product_type: str):
            nonlocal recommended
            for item in items:
                pid = item.get("id")
                if pid is None:
                    continue
                if (product_type, int(pid)) in cart_set:
                    continue
                recommended.append({"product_type": product_type, "product": item})
                if len([x for x in recommended if x["product_type"] == product_type]) >= limit_each:
                    break

        # Cross-category logic
        if has_laptop and not has_mobile:
            add_from(mobiles, "mobile")
        elif has_mobile and not has_laptop:
            add_from(laptops, "laptop")
        else:
            # If user has both categories (or none), recommend both.
            add_from(mobiles, "mobile")
            add_from(laptops, "laptop")

        payload_out = {"recommendations": recommended}
        # Cache for a short window to reduce load.
        r.setex(cache_key, 60, json.dumps(payload_out))
        return Response(payload_out)

