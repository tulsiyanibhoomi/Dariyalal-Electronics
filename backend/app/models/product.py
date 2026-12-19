from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Numeric,
    String,
    Text,
    event,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.core.database import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.brand import Brand
    from app.models.category import Category


class Product(TimestampMixin, Base):
    """Core electronics/appliance product record (excludes inventory quantities)."""

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("mrp >= 0", name="mrp_non_negative"),
        CheckConstraint("selling_price >= 0", name="selling_price_non_negative"),
        CheckConstraint(
            "selling_price <= mrp",
            name="selling_price_lte_mrp",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )
    slug: Mapped[str] = mapped_column(
        String(220),
        nullable=False,
        unique=True,
        index=True,
    )
    sku: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
        index=True,
    )
    model_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    brand_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("brands.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    mrp: Mapped[Decimal] = mapped_column(
        Numeric(14, 2, asdecimal=True),
        nullable=False,
    )
    selling_price: Mapped[Decimal] = mapped_column(
        Numeric(14, 2, asdecimal=True),
        nullable=False,
    )
    specifications: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    warranty_information: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
        index=True,
    )

    category: Mapped[Category] = relationship(
        "Category",
        back_populates="products",
    )
    brand: Mapped[Brand | None] = relationship(
        "Brand",
        back_populates="products",
    )

    @validates("mrp", "selling_price")
    def validate_monetary_field(
        self, key: str, value: Decimal | int | str
    ) -> Decimal:
        """Ensure prices use Decimal (never float) and are non-negative."""
        if isinstance(value, float):
            raise TypeError(
                f"{key} must be a Decimal, int, or numeric string; float is not allowed."
            )
        decimal_value = value if isinstance(value, Decimal) else Decimal(str(value))
        if decimal_value < Decimal("0"):
            raise ValueError(f"{key} cannot be negative.")
        return decimal_value

    def validate_pricing(self) -> None:
        """Ensure selling_price does not exceed MRP."""
        if self.mrp is not None and self.selling_price is not None:
            if self.selling_price > self.mrp:
                raise ValueError("selling_price cannot exceed mrp.")

    def __repr__(self) -> str:
        return f"<Product id={self.id} sku={self.sku!r}>"


@event.listens_for(Product, "before_insert")
@event.listens_for(Product, "before_update")
def _validate_product_pricing_before_persist(
    _mapper: Any, _connection: Any, target: Product
) -> None:
    """Enforce selling_price <= mrp before SQLAlchemy flushes Product writes."""
    target.validate_pricing()
