from fastapi import APIRouter, Depends

from app.core.dependencies import require_roles
from app.models.user import User, UserRole

router = APIRouter(prefix="/access-check", tags=["Authorization Demo"])


@router.get("/customer", summary="Customer-accessible protected test endpoint")
async def customer_access_check(
    current_user: User = Depends(
        require_roles(UserRole.CUSTOMER, UserRole.STAFF, UserRole.ADMIN)
    ),
) -> dict[str, str]:
    """Accessible to authenticated customers, staff, and administrators."""
    return {
        "status": "ok",
        "scope": "customer",
        "user_id": str(current_user.id),
        "role": current_user.role,
    }


@router.get("/staff", summary="Staff-accessible protected test endpoint")
async def staff_access_check(
    current_user: User = Depends(require_roles(UserRole.STAFF, UserRole.ADMIN)),
) -> dict[str, str]:
    """Accessible to staff members and administrators."""
    return {
        "status": "ok",
        "scope": "staff",
        "user_id": str(current_user.id),
        "role": current_user.role,
    }


@router.get("/admin", summary="Admin-only protected test endpoint")
async def admin_access_check(
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, str]:
    """Accessible exclusively to administrators."""
    return {
        "status": "ok",
        "scope": "admin",
        "user_id": str(current_user.id),
        "role": current_user.role,
    }
