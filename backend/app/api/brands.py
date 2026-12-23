import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.user import User, UserRole
from app.schemas.catalogue import (
    BrandCreate,
    BrandResponse,
    BrandUpdate,
    PaginatedResponse,
)
from app.services.catalogue_service import (
    create_brand,
    deactivate_brand,
    get_active_brand,
    list_active_brands,
    update_brand,
)

router = APIRouter(prefix="/brands", tags=["Brands"])
_manage_catalogue = require_roles(UserRole.ADMIN, UserRole.STAFF)


@router.get(
    "",
    response_model=PaginatedResponse[BrandResponse],
    summary="List active brands",
)
async def list_brands(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[BrandResponse]:
    """Return paginated active brands."""
    items, meta = await list_active_brands(db, page=page, page_size=page_size)
    return PaginatedResponse(
        data=[BrandResponse.model_validate(item) for item in items],
        meta=meta,
    )


@router.get(
    "/{brand_id}",
    response_model=BrandResponse,
    summary="Get active brand details",
)
async def get_brand(
    brand_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> BrandResponse:
    """Return details for an active brand."""
    brand = await get_active_brand(db, brand_id)
    return BrandResponse.model_validate(brand)


@router.post(
    "",
    response_model=BrandResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a brand",
)
async def create_brand_endpoint(
    payload: BrandCreate,
    _current_user: User = Depends(_manage_catalogue),
    db: AsyncSession = Depends(get_db),
) -> BrandResponse:
    """Create a new brand (ADMIN/STAFF only)."""
    brand = await create_brand(db, payload)
    return BrandResponse.model_validate(brand)


@router.put(
    "/{brand_id}",
    response_model=BrandResponse,
    summary="Update a brand",
)
async def update_brand_endpoint(
    brand_id: uuid.UUID,
    payload: BrandUpdate,
    _current_user: User = Depends(_manage_catalogue),
    db: AsyncSession = Depends(get_db),
) -> BrandResponse:
    """Update an existing brand (ADMIN/STAFF only)."""
    brand = await update_brand(db, brand_id, payload)
    return BrandResponse.model_validate(brand)


@router.delete(
    "/{brand_id}",
    response_model=BrandResponse,
    summary="Soft-deactivate a brand",
)
async def delete_brand_endpoint(
    brand_id: uuid.UUID,
    _current_user: User = Depends(_manage_catalogue),
    db: AsyncSession = Depends(get_db),
) -> BrandResponse:
    """Deactivate a brand while preserving existing product relationships."""
    brand = await deactivate_brand(db, brand_id)
    return BrandResponse.model_validate(brand)
