from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.user import User, UserRole
from app.schemas.catalogue import (
    PaginatedResponse,
    ProductCreate,
    ProductDetailResponse,
    ProductListItemResponse,
    ProductUpdate,
)
from app.services.catalogue_service import (
    create_product,
    deactivate_product,
    get_active_product_by_id,
    get_active_product_by_slug,
    list_active_products,
    update_product,
)

router = APIRouter(prefix="/products", tags=["Products"])
_manage_catalogue = require_roles(UserRole.ADMIN, UserRole.STAFF)


@router.get(
    "",
    response_model=PaginatedResponse[ProductListItemResponse],
    summary="List active products with search, filtering, sorting, and pagination",
)
async def list_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, max_length=150),
    category_id: uuid.UUID | None = Query(default=None),
    brand_id: uuid.UUID | None = Query(default=None),
    min_price: Decimal | None = Query(default=None, ge=Decimal("0")),
    max_price: Decimal | None = Query(default=None, ge=Decimal("0")),
    sort: str = Query(default="newest"),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ProductListItemResponse]:
    """Return paginated active products matching query filters."""
    items, meta = await list_active_products(
        db,
        page=page,
        page_size=page_size,
        search=search,
        category_id=category_id,
        brand_id=brand_id,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
    )
    return PaginatedResponse(
        data=[ProductListItemResponse.model_validate(item) for item in items],
        meta=meta,
    )


@router.get(
    "/slug/{slug}",
    response_model=ProductDetailResponse,
    summary="Get active product details by unique slug",
)
async def get_product_by_slug(
    slug: str,
    db: AsyncSession = Depends(get_db),
) -> ProductDetailResponse:
    """Return details for an active product matched by slug."""
    product = await get_active_product_by_slug(db, slug)
    return ProductDetailResponse.model_validate(product)


@router.get(
    "/{product_id}",
    response_model=ProductDetailResponse,
    summary="Get active product details by ID",
)
async def get_product_by_id(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> ProductDetailResponse:
    """Return details for an active product matched by UUID."""
    product = await get_active_product_by_id(db, product_id)
    return ProductDetailResponse.model_validate(product)


@router.post(
    "",
    response_model=ProductDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a product",
)
async def create_product_endpoint(
    payload: ProductCreate,
    _current_user: User = Depends(_manage_catalogue),
    db: AsyncSession = Depends(get_db),
) -> ProductDetailResponse:
    """Create a new product in the catalogue (ADMIN/STAFF only)."""
    product = await create_product(db, payload)
    return ProductDetailResponse.model_validate(product)


@router.put(
    "/{product_id}",
    response_model=ProductDetailResponse,
    summary="Update a product",
)
async def update_product_endpoint(
    product_id: uuid.UUID,
    payload: ProductUpdate,
    _current_user: User = Depends(_manage_catalogue),
    db: AsyncSession = Depends(get_db),
) -> ProductDetailResponse:
    """Update product fields while preserving omitted attributes (ADMIN/STAFF only)."""
    product = await update_product(db, product_id, payload)
    return ProductDetailResponse.model_validate(product)


@router.delete(
    "/{product_id}",
    response_model=ProductDetailResponse,
    summary="Soft-deactivate a product",
)
async def delete_product_endpoint(
    product_id: uuid.UUID,
    _current_user: User = Depends(_manage_catalogue),
    db: AsyncSession = Depends(get_db),
) -> ProductDetailResponse:
    """Soft-deactivate a product to preserve historical order/accounting integrity."""
    product = await deactivate_product(db, product_id)
    return ProductDetailResponse.model_validate(product)
