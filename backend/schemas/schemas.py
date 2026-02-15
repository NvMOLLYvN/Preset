from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from datetime import datetime
from decimal import Decimal
from enum import Enum


class OrderStatusEnum(str, Enum):
    PENDING = "pending"
    COOKING = "cooking"
    SHIPPING = "shipping"
    COMPLETED = "completed"


# ============ Product Schemas ============
class ProductBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: Decimal = Field(..., ge=0, decimal_places=2)
    image_url: Optional[str] = None
    is_available: bool = True
    calories: Optional[int] = None


class ProductCreate(ProductBase):
    category_id: int


class ProductResponse(ProductBase):
    id: int
    category_id: int

    class Config:
        from_attributes = True


# ============ Category Schemas ============
class CategoryBase(BaseModel):
    name: str
    slug: str


class CategoryCreate(CategoryBase):
    pass


class CategoryResponse(CategoryBase):
    id: int

    class Config:
        from_attributes = True


class CategoryWithProducts(CategoryResponse):
    products: List[ProductResponse] = []

    class Config:
        from_attributes = True


# ============ Order Item Schemas ============
class OrderItemBase(BaseModel):
    product_id: int
    quantity: int = Field(..., ge=1)


class OrderItemCreate(OrderItemBase):
    pass


class OrderItemResponse(OrderItemBase):
    id: int
    price_at_time: Decimal
    product: Optional[ProductResponse] = None

    class Config:
        from_attributes = True


# ============ Order Schemas ============
class OrderBase(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=200)
    phone: str = Field(..., min_length=10, max_length=20)
    address: str = Field(..., min_length=10)


class OrderCreate(OrderBase):
    items: List[OrderItemCreate]

    @field_validator('items')
    @classmethod
    def validate_items(cls, v):
        if not v:
            raise ValueError('Order must have at least one item')
        return v


class OrderResponse(OrderBase):
    id: int
    total_price: Decimal
    status: OrderStatusEnum
    created_at: datetime
    items: List[OrderItemResponse] = []

    class Config:
        from_attributes = True


class OrderStatusResponse(BaseModel):
    id: int
    status: OrderStatusEnum
    total_price: Decimal
    created_at: datetime

    class Config:
        from_attributes = True


# ============ Menu Response ============
class MenuResponse(BaseModel):
    categories: List[CategoryWithProducts]
