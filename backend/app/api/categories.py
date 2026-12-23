import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.user import User, UserRole
from app.schemas.catalogue import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    PaginatedResponse,
)
from app.services.catalogue_service import (
    create_category,
    deactivate_category,
    get_active_category,
    list_active_categories,
    update_category,
)

router = APIRouter(prefix="/categories", tags=["Categories"])
_manage_catalogue = require_roles(UserRole.ADMIN, UserRole.STAFF)


@router.get(
    "",
    response_model=PaginatedResponse[CategoryResponse],
    summary="List active product categories",
)
async def list_categories(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[CategoryResponse]:
    """Return paginated active categories."""
    items, meta = await list_active_categories(db, page=page, page_size=page_size)
    return PaginatedResponse(
        data=[CategoryResponse.model_validate(item) for item in items],
        meta=meta,
    )


@router.get(
    "/{category_id}",
    response_model=CategoryResponse,
    summary="Get active category details",
)
async def get_category(
    category_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    """Return details for an active category."""
    category = await get_active_category(db, category_id)
    return CategoryResponse.model_validate(category)


@router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a product category",
)
async def create_category_endpoint(
    payload: CategoryCreate,
    _current_user: User = Depends(_manage_catalogue),
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    """Create a new category (ADMIN/STAFF only)."""
    category = await create_category(db, payload)
    return CategoryResponse.model_validate(category)


@router.put(
    "/{category_id}",
    response_model=CategoryResponse,
    summary="Update a product category",
)
async def update_category_endpoint(
    category_id: uuid.UUID,
    payload: CategoryUpdate,
    _current_user: User = Depends(_manage_catalogue),
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    """Update an existing category (ADMIN/STAFF only)."""
    category = await update_category(db, category_id, payload)
    return CategoryResponse.model_validate(category)


@router.delete(
    "/{category_id}",
    response_model=CategoryResponse,
    summary="Soft-deactivate a product category",
)
async def delete_category_endpoint(
    category_id: uuid.UUID,
    _current_user: User = Depends(_manage_catalogue),
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    """Deactivate a category when no active products or subcategories depend on it."""
    category = await deactivate_category(db, category_id)
    return CategoryResponse.model_validate(category)
