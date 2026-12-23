from decimal import Decimal
import math
from typing import Any
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.brand import Brand
from app.models.category import Category
from app.models.product import Product
from app.schemas.catalogue import (
    BrandCreate,
    BrandUpdate,
    CategoryCreate,
    CategoryUpdate,
    PaginationMeta,
    ProductCreate,
    ProductUpdate,
)

_PRODUCT_SORT_MAP: dict[str, Any] = {
    "newest": Product.created_at.desc(),
    "name": Product.name.asc(),
    "name_asc": Product.name.asc(),
    "name_desc": Product.name.desc(),
    "price": Product.selling_price.asc(),
    "price_asc": Product.selling_price.asc(),
    "price_desc": Product.selling_price.desc(),
}


class CatalogueServiceError(Exception):
    """Base error raised by catalogue operations."""

    def __init__(self, detail: str, status_code: int) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class CatalogueNotFoundError(CatalogueServiceError):
    """Raised when a category, brand, or product does not exist or is inactive."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail=detail, status_code=404)


class CatalogueConflictError(CatalogueServiceError):
    """Raised on duplicate uniqueness violations or unsafe deactivation."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail=detail, status_code=409)


class CatalogueValidationError(CatalogueServiceError):
    """Raised on invalid foreign-key references or domain validation errors."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail=detail, status_code=400)


async def _paginate_query(
    db: AsyncSession,
    items_stmt: Any,
    count_stmt: Any,
    page: int,
    page_size: int,
) -> tuple[list[Any], PaginationMeta]:
    """Execute SQL count + offset/limit pagination without loading entire tables."""
    total_items = int(await db.scalar(count_stmt) or 0)
    total_pages = math.ceil(total_items / page_size) if total_items > 0 else 0
    offset = (page - 1) * page_size
    result = await db.scalars(items_stmt.offset(offset).limit(page_size))
    items = list(result.all())
    meta = PaginationMeta(
        page=page,
        page_size=page_size,
        total_items=total_items,
        total_pages=total_pages,
    )
    return items, meta


async def _commit_or_conflict(db: AsyncSession, conflict_message: str) -> None:
    """Commit transaction and map unexpected DB IntegrityError to 409 Conflict."""
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise CatalogueConflictError(conflict_message) from exc


async def _ensure_category_reference(
    db: AsyncSession, category_id: uuid.UUID
) -> Category:
    """Verify category_id refers to an existing, active category."""
    category = await db.scalar(
        select(Category).where(
            Category.id == category_id,
            Category.is_active.is_(True),
        )
    )
    if category is None:
        raise CatalogueValidationError("Invalid or inactive category_id.")
    return category


async def _ensure_brand_reference(
    db: AsyncSession, brand_id: uuid.UUID
) -> Brand:
    """Verify brand_id refers to an existing, active brand."""
    brand = await db.scalar(
        select(Brand).where(
            Brand.id == brand_id,
            Brand.is_active.is_(True),
        )
    )
    if brand is None:
        raise CatalogueValidationError("Invalid or inactive brand_id.")
    return brand


# ---------------------------------------------------------------------------
# Category Operations
# ---------------------------------------------------------------------------


async def list_active_categories(
    db: AsyncSession, *, page: int, page_size: int
) -> tuple[list[Category], PaginationMeta]:
    """Return paginated active categories ordered by name."""
    base_filter = Category.is_active.is_(True)
    items_stmt = select(Category).where(base_filter).order_by(Category.name.asc())
    count_stmt = select(func.count()).select_from(Category).where(base_filter)
    return await _paginate_query(db, items_stmt, count_stmt, page, page_size)


async def get_active_category(
    db: AsyncSession, category_id: uuid.UUID
) -> Category:
    """Return an active category by ID or raise 404."""
    category = await db.scalar(
        select(Category).where(
            Category.id == category_id,
            Category.is_active.is_(True),
        )
    )
    if category is None:
        raise CatalogueNotFoundError("Category not found.")
    return category


async def create_category(db: AsyncSession, payload: CategoryCreate) -> Category:
    """Create a category after validating uniqueness and optional parent_id."""
    duplicate = await db.scalar(
        select(Category.id).where(
            or_(
                func.lower(Category.name) == payload.name.lower(),
                Category.slug == payload.slug,
            )
        )
    )
    if duplicate is not None:
        raise CatalogueConflictError(
            "A category with this name or slug already exists."
        )

    if payload.parent_id is not None:
        await _ensure_category_reference(db, payload.parent_id)

    category = Category(
        name=payload.name,
        slug=payload.slug,
        description=payload.description,
        parent_id=payload.parent_id,
        is_active=payload.is_active,
    )
    db.add(category)
    await _commit_or_conflict(
        db, "A category with this name or slug already exists."
    )
    await db.refresh(category)
    return category


async def update_category(
    db: AsyncSession, category_id: uuid.UUID, payload: CategoryUpdate
) -> Category:
    """Update a category while preserving omitted fields."""
    category = await db.scalar(select(Category).where(Category.id == category_id))
    if category is None:
        raise CatalogueNotFoundError("Category not found.")

    fields = payload.model_fields_set

    if "parent_id" in fields and payload.parent_id is not None:
        if payload.parent_id == category_id:
            raise CatalogueValidationError("Category cannot be its own parent.")
        await _ensure_category_reference(db, payload.parent_id)

    new_name = payload.name if "name" in fields else category.name
    new_slug = payload.slug if "slug" in fields else category.slug
    if "name" in fields or "slug" in fields:
        if new_name is None or new_slug is None:
            raise CatalogueValidationError("Category name and slug cannot be null.")
        duplicate = await db.scalar(
            select(Category.id).where(
                Category.id != category_id,
                or_(
                    func.lower(Category.name) == new_name.lower(),
                    Category.slug == new_slug,
                ),
            )
        )
        if duplicate is not None:
            raise CatalogueConflictError(
                "A category with this name or slug already exists."
            )

    for attr in ("name", "slug", "description", "parent_id", "is_active"):
        if attr in fields:
            val = getattr(payload, attr)
            if attr in ("name", "slug", "is_active") and val is None:
                raise CatalogueValidationError(f"Category {attr} cannot be null.")
            setattr(category, attr, val)

    await _commit_or_conflict(
        db, "A category with this name or slug already exists."
    )
    await db.refresh(category)
    return category


async def deactivate_category(
    db: AsyncSession, category_id: uuid.UUID
) -> Category:
    """Soft-deactivate a category unless active products or subcategories depend on it."""
    category = await db.scalar(select(Category).where(Category.id == category_id))
    if category is None:
        raise CatalogueNotFoundError("Category not found.")

    active_product_id = await db.scalar(
        select(Product.id).where(
            Product.category_id == category_id,
            Product.is_active.is_(True),
        )
    )
    if active_product_id is not None:
        raise CatalogueConflictError(
            "Cannot deactivate category while active products are assigned to it."
        )

    active_child_id = await db.scalar(
        select(Category.id).where(
            Category.parent_id == category_id,
            Category.is_active.is_(True),
        )
    )
    if active_child_id is not None:
        raise CatalogueConflictError(
            "Cannot deactivate category while active subcategories depend on it."
        )

    category.is_active = False
    await db.commit()
    await db.refresh(category)
    return category


# ---------------------------------------------------------------------------
# Brand Operations
# ---------------------------------------------------------------------------


async def list_active_brands(
    db: AsyncSession, *, page: int, page_size: int
) -> tuple[list[Brand], PaginationMeta]:
    """Return paginated active brands ordered by name."""
    base_filter = Brand.is_active.is_(True)
    items_stmt = select(Brand).where(base_filter).order_by(Brand.name.asc())
    count_stmt = select(func.count()).select_from(Brand).where(base_filter)
    return await _paginate_query(db, items_stmt, count_stmt, page, page_size)


async def get_active_brand(db: AsyncSession, brand_id: uuid.UUID) -> Brand:
    """Return an active brand by ID or raise 404."""
    brand = await db.scalar(
        select(Brand).where(
            Brand.id == brand_id,
            Brand.is_active.is_(True),
        )
    )
    if brand is None:
        raise CatalogueNotFoundError("Brand not found.")
    return brand


async def create_brand(db: AsyncSession, payload: BrandCreate) -> Brand:
    """Create a brand after validating name and slug uniqueness."""
    duplicate = await db.scalar(
        select(Brand.id).where(
            or_(
                func.lower(Brand.name) == payload.name.lower(),
                Brand.slug == payload.slug,
            )
        )
    )
    if duplicate is not None:
        raise CatalogueConflictError(
            "A brand with this name or slug already exists."
        )

    brand = Brand(
        name=payload.name,
        slug=payload.slug,
        description=payload.description,
        logo_url=payload.logo_url,
        is_active=payload.is_active,
    )
    db.add(brand)
    await _commit_or_conflict(db, "A brand with this name or slug already exists.")
    await db.refresh(brand)
    return brand


async def update_brand(
    db: AsyncSession, brand_id: uuid.UUID, payload: BrandUpdate
) -> Brand:
    """Update a brand while preserving omitted fields."""
    brand = await db.scalar(select(Brand).where(Brand.id == brand_id))
    if brand is None:
        raise CatalogueNotFoundError("Brand not found.")

    fields = payload.model_fields_set
    new_name = payload.name if "name" in fields else brand.name
    new_slug = payload.slug if "slug" in fields else brand.slug

    if "name" in fields or "slug" in fields:
        if new_name is None or new_slug is None:
            raise CatalogueValidationError("Brand name and slug cannot be null.")
        duplicate = await db.scalar(
            select(Brand.id).where(
                Brand.id != brand_id,
                or_(
                    func.lower(Brand.name) == new_name.lower(),
                    Brand.slug == new_slug,
                ),
            )
        )
        if duplicate is not None:
            raise CatalogueConflictError(
                "A brand with this name or slug already exists."
            )

    for attr in ("name", "slug", "description", "logo_url", "is_active"):
        if attr in fields:
            val = getattr(payload, attr)
            if attr in ("name", "slug", "is_active") and val is None:
                raise CatalogueValidationError(f"Brand {attr} cannot be null.")
            setattr(brand, attr, val)

    await _commit_or_conflict(db, "A brand with this name or slug already exists.")
    await db.refresh(brand)
    return brand


async def deactivate_brand(db: AsyncSession, brand_id: uuid.UUID) -> Brand:
    """Soft-deactivate a brand while preserving all existing product references."""
    brand = await db.scalar(select(Brand).where(Brand.id == brand_id))
    if brand is None:
        raise CatalogueNotFoundError("Brand not found.")

    brand.is_active = False
    await db.commit()
    await db.refresh(brand)
    return brand


# ---------------------------------------------------------------------------
# Product Operations
# ---------------------------------------------------------------------------


async def list_active_products(
    db: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None = None,
    category_id: uuid.UUID | None = None,
    brand_id: uuid.UUID | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    sort: str = "newest",
) -> tuple[list[Product], PaginationMeta]:
    """Query active products with SQL-level filtering, search, sorting, and pagination."""
    if min_price is not None and min_price < Decimal("0"):
        raise CatalogueValidationError("min_price cannot be negative.")
    if max_price is not None and max_price < Decimal("0"):
        raise CatalogueValidationError("max_price cannot be negative.")
    if (
        min_price is not None
        and max_price is not None
        and min_price > max_price
    ):
        raise CatalogueValidationError("min_price cannot exceed max_price.")

    order_clause = _PRODUCT_SORT_MAP.get(sort)
    if order_clause is None:
        allowed = ", ".join(sorted(_PRODUCT_SORT_MAP.keys()))
        raise CatalogueValidationError(
            f"Unsupported sort option. Allowed values: {allowed}."
        )

    filters: list[Any] = [Product.is_active.is_(True)]
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Product.name.ilike(pattern),
                Product.model_number.ilike(pattern),
            )
        )
    if category_id is not None:
        filters.append(Product.category_id == category_id)
    if brand_id is not None:
        filters.append(Product.brand_id == brand_id)
    if min_price is not None:
        filters.append(Product.selling_price >= min_price)
    if max_price is not None:
        filters.append(Product.selling_price <= max_price)

    items_stmt = (
        select(Product)
        .options(selectinload(Product.category), selectinload(Product.brand))
        .where(*filters)
        .order_by(order_clause, Product.id.asc())
    )
    count_stmt = select(func.count()).select_from(Product).where(*filters)
    return await _paginate_query(db, items_stmt, count_stmt, page, page_size)


async def _load_product_with_relations(
    db: AsyncSession, *conditions: Any
) -> Product | None:
    """Fetch a single product with category and brand eagerly loaded."""
    stmt = (
        select(Product)
        .options(selectinload(Product.category), selectinload(Product.brand))
        .where(*conditions)
    )
    return await db.scalar(stmt)


async def get_active_product_by_id(
    db: AsyncSession, product_id: uuid.UUID
) -> Product:
    """Return an active product by ID or raise 404."""
    product = await _load_product_with_relations(
        db,
        Product.id == product_id,
        Product.is_active.is_(True),
    )
    if product is None:
        raise CatalogueNotFoundError("Product not found.")
    return product


async def get_active_product_by_slug(db: AsyncSession, slug: str) -> Product:
    """Return an active product by unique slug or raise 404."""
    normalized_slug = slug.strip().lower()
    product = await _load_product_with_relations(
        db,
        Product.slug == normalized_slug,
        Product.is_active.is_(True),
    )
    if product is None:
        raise CatalogueNotFoundError("Product not found.")
    return product


async def create_product(db: AsyncSession, payload: ProductCreate) -> Product:
    """Create a new product after validating SKU, slug, FKs, and Decimal pricing."""
    await _ensure_category_reference(db, payload.category_id)
    if payload.brand_id is not None:
        await _ensure_brand_reference(db, payload.brand_id)

    duplicate = await db.scalar(
        select(Product.id).where(
            or_(
                Product.sku == payload.sku,
                Product.slug == payload.slug,
            )
        )
    )
    if duplicate is not None:
        raise CatalogueConflictError(
            "A product with this SKU or slug already exists."
        )

    product = Product(
        name=payload.name,
        slug=payload.slug,
        sku=payload.sku,
        model_number=payload.model_number,
        description=payload.description,
        category_id=payload.category_id,
        brand_id=payload.brand_id,
        mrp=payload.mrp,
        selling_price=payload.selling_price,
        specifications=payload.specifications,
        warranty_information=payload.warranty_information,
        is_active=payload.is_active,
    )
    db.add(product)
    await _commit_or_conflict(
        db, "A product with this SKU or slug already exists."
    )
    loaded = await _load_product_with_relations(db, Product.id == product.id)
    assert loaded is not None
    return loaded


async def update_product(
    db: AsyncSession, product_id: uuid.UUID, payload: ProductUpdate
) -> Product:
    """Update a product while preserving omitted fields and validating constraints."""
    product = await _load_product_with_relations(db, Product.id == product_id)
    if product is None:
        raise CatalogueNotFoundError("Product not found.")

    fields = payload.model_fields_set

    if "category_id" in fields:
        if payload.category_id is None:
            raise CatalogueValidationError("category_id cannot be null.")
        await _ensure_category_reference(db, payload.category_id)

    if "brand_id" in fields and payload.brand_id is not None:
        await _ensure_brand_reference(db, payload.brand_id)

    new_sku = payload.sku if "sku" in fields else product.sku
    new_slug = payload.slug if "slug" in fields else product.slug
    if "sku" in fields or "slug" in fields:
        if new_sku is None or new_slug is None:
            raise CatalogueValidationError("Product sku and slug cannot be null.")
        duplicate = await db.scalar(
            select(Product.id).where(
                Product.id != product_id,
                or_(Product.sku == new_sku, Product.slug == new_slug),
            )
        )
        if duplicate is not None:
            raise CatalogueConflictError(
                "A product with this SKU or slug already exists."
            )

    effective_mrp = payload.mrp if "mrp" in fields else product.mrp
    effective_selling = (
        payload.selling_price if "selling_price" in fields else product.selling_price
    )
    if effective_mrp is None or effective_selling is None:
        raise CatalogueValidationError("mrp and selling_price cannot be null.")
    if effective_selling > effective_mrp:
        raise CatalogueValidationError("selling_price cannot exceed mrp.")

    non_nullable = {
        "name",
        "slug",
        "sku",
        "category_id",
        "mrp",
        "selling_price",
        "specifications",
        "is_active",
    }
    for attr in (
        "name",
        "slug",
        "sku",
        "model_number",
        "description",
        "category_id",
        "brand_id",
        "mrp",
        "selling_price",
        "specifications",
        "warranty_information",
        "is_active",
    ):
        if attr in fields:
            val = getattr(payload, attr)
            if attr in non_nullable and val is None:
                raise CatalogueValidationError(f"Product {attr} cannot be null.")
            setattr(product, attr, val)

    await _commit_or_conflict(
        db, "A product with this SKU or slug already exists."
    )
    loaded = await _load_product_with_relations(db, Product.id == product.id)
    assert loaded is not None
    return loaded


async def deactivate_product(db: AsyncSession, product_id: uuid.UUID) -> Product:
    """Soft-deactivate a product so historical references remain intact."""
    product = await _load_product_with_relations(db, Product.id == product_id)
    if product is None:
        raise CatalogueNotFoundError("Product not found.")

    product.is_active = False
    await db.commit()
    loaded = await _load_product_with_relations(db, Product.id == product.id)
    assert loaded is not None
    return loaded
