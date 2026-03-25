from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Optional


ProductType = Literal["laptop", "mobile"]


@dataclass(frozen=True)
class ReviewDocument:
    """
    Lightweight schema for MongoDB review documents.

    Stored in MongoDB (recommend-service DB).
    """

    product_type: ProductType
    product_id: int
    user_id: int
    rating: int  # 1..5
    comment: str
    created_at: datetime

    # MongoDB uses _id internally; we keep it optional for type clarity.
    mongo_id: Optional[str] = None

