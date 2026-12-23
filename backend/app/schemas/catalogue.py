from datetime import datetime
from decimal import Decimal
import re
from typing import Any, Generic, TypeVar
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

T = TypeVar("T")

_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _slugify(raw: str) -> str:
    """Convert a display name into a clean lowercase kebab-case slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", raw.strip().lower()).strip("-")
    if not slug:
        raise ValueError("Unable to derive a valid slug from the provided value.")
    return slug


def _normalize_slug(value: str) -> str:
    """Validate and normalize an explicit slug value."""
    cleaned = value.strip().lower()
    if not cleaned or not _SLUG_RE.match(cleaned):
        raise ValueError(
            "Slug must contain lowercase letters, numbers, and hyphens only."
        )
    return cleaned


def _validate_non_negative_price(value: Decimal, field_name: str) -> Decimal:
    """Ensure monetary values are non-negative Decimals with max 2 decimal places."""
    if value < Decimal("0"):
        raise ValueError(f"{field_name} cannot be negative.")
    quantized = value.quantize(Decimal("0.01"))
    if quantized != value and value.as_tuple().exponent < -2:
        raise ValueError(f"{field_name} cannot have more than 2 decimal places.")
    return quantized


class PaginationMeta(BaseModel):
    """Pagination metadata returned by list endpoints."""

    page: int
    page_size: int
    total_items: int
    total_pages: int


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated response envelope."""

    data: list[T]
    meta: PaginationMeta


# ---------------------------------------------------------------------------
# Category Schemas
# ---------------------------------------------------------------------------


class CategorySummaryResponse(BaseModel):
    """Compact category representation embedded in product responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str


class CategoryCreate(BaseModel):
    """Payload to create a product category."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=120)
    slug: str | None = Field(default=None, min_length=1, max_length=140)
    description: str | None = None
    parent_id: uuid.UUID | None = None
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category name cannot be blank.")
        return cleaned

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, value: str | None) -> str | None:
        return _normalize_slug(value) if value is not None else None

    @model_validator(mode="after")
    def ensure_slug(self) -> "CategoryCreate":
        if self.slug is None:
            self.slug = _slugify(self.name)[:140]
        return self


class CategoryUpdate(BaseModel):
    """Payload to update a product category (preserves omitted fields)."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    slug: str | None = Field(default=None, min_length=1, max_length=140)
    description: str | None = None
    parent_id: uuid.UUID | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category name cannot be blank.")
        return cleaned

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, value: str | None) -> str | None:
        return _normalize_slug(value) if value is not None else None


class CategoryResponse(BaseModel):
    """Category details returned by API endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    parent_id: uuid.UUID | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Brand Schemas
# ---------------------------------------------------------------------------


class BrandSummaryResponse(BaseModel):
    """Compact brand representation embedded in product responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    logo_url: str | None


class BrandCreate(BaseModel):
    """Payload to create a brand."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=120)
    slug: str | None = Field(default=None, min_length=1, max_length=140)
    description: str | None = None
    logo_url: str | None = Field(default=None, max_length=500)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Brand name cannot be blank.")
        return cleaned

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, value: str | None) -> str | None:
        return _normalize_slug(value) if value is not None else None

    @model_validator(mode="after")
    def ensure_slug(self) -> "BrandCreate":
        if self.slug is None:
            self.slug = _slugify(self.name)[:140]
        return self


class BrandUpdate(BaseModel):
    """Payload to update a brand (preserves omitted fields)."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    slug: str | None = Field(default=None, min_length=1, max_length=140)
    description: str | None = None
    logo_url: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Brand name cannot be blank.")
        return cleaned

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, value: str | None) -> str | None:
        return _normalize_slug(value) if value is not None else None


class BrandResponse(BaseModel):
    """Brand details returned by API endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    logo_url: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Product Schemas
# ---------------------------------------------------------------------------


class ProductCreate(BaseModel):
    """Payload to create a catalogue product."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=200)
    slug: str | None = Field(default=None, min_length=1, max_length=220)
    sku: str = Field(..., min_length=1, max_length=64)
    model_number: str | None = Field(default=None, max_length=100)
    description: str | None = None
    category_id: uuid.UUID
    brand_id: uuid.UUID | None = None
    mrp: Decimal
    selling_price: Decimal
    specifications: dict[str, Any] = Field(default_factory=dict)
    warranty_information: str | None = None
    is_active: bool = True

    @field_validator("name", "sku")
    @classmethod
    def clean_required_str(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("model_number")
    @classmethod
    def clean_model_number(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, value: str | None) -> str | None:
        return _normalize_slug(value) if value is not None else None

    @field_validator("mrp")
    @classmethod
    def validate_mrp(cls, value: Decimal) -> Decimal:
        return _validate_non_negative_price(value, "mrp")

    @field_validator("selling_price")
    @classmethod
    def validate_selling_price(cls, value: Decimal) -> Decimal:
        return _validate_non_negative_price(value, "selling_price")

    @model_validator(mode="after")
    def validate_product_rules(self) -> "ProductCreate":
        if self.slug is None:
            self.slug = _slugify(self.name)[:220]
        if self.selling_price > self.mrp:
            raise ValueError("selling_price cannot exceed mrp.")
        return self


class ProductUpdate(BaseModel):
    """Payload to update a catalogue product (preserves omitted fields)."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=200)
    slug: str | None = Field(default=None, min_length=1, max_length=220)
    sku: str | None = Field(default=None, min_length=1, max_length=64)
    model_number: str | None = Field(default=None, max_length=100)
    description: str | None = None
    category_id: uuid.UUID | None = None
    brand_id: uuid.UUID | None = None
    mrp: Decimal | None = None
    selling_price: Decimal | None = None
    specifications: dict[str, Any] | None = None
    warranty_information: str | None = None
    is_active: bool | None = None

    @field_validator("name", "sku")
    @classmethod
    def clean_optional_str(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("model_number")
    @classmethod
    def clean_model_number(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None

    @field_validator("slug")
    @classmethod
    def clean_slug(cls, value: str | None) -> str | None:
        return _normalize_slug(value) if value is not None else None

    @field_validator("mrp")
    @classmethod
    def validate_mrp(cls, value: Decimal | None) -> Decimal | None:
        return (
            _validate_non_negative_price(value, "mrp")
            if value is not None
            else None
        )

    @field_validator("selling_price")
    @classmethod
    def validate_selling_price(cls, value: Decimal | None) -> Decimal | None:
        return (
            _validate_non_negative_price(value, "selling_price")
            if value is not None
            else None
        )

    @model_validator(mode="after")
    def validate_pair_when_both_provided(self) -> "ProductUpdate":
        if (
            self.mrp is not None
            and self.selling_price is not None
            and self.selling_price > self.mrp
        ):
            raise ValueError("selling_price cannot exceed mrp.")
        return self


class ProductListItemResponse(BaseModel):
    """Public/admin product summary item for paginated catalogue listings."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    sku: str
    model_number: str | None
    category_id: uuid.UUID
    brand_id: uuid.UUID | None
    mrp: Decimal
    selling_price: Decimal
    is_active: bool
    created_at: datetime
    updated_at: datetime
    category: CategorySummaryResponse
    brand: BrandSummaryResponse | None


class ProductDetailResponse(ProductListItemResponse):
    """Full product detail including description, specs, and warranty."""

    description: str | None
    specifications: dict[str, Any]
    warranty_information: str | None
