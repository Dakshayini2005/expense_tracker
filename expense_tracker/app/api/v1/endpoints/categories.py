"""Category endpoints."""

from fastapi import APIRouter, Response, status

from app.api.v1.deps import CategoryServiceDep, CurrentUser
from app.models.enums import TransactionType
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate
from app.schemas.common import ErrorResponse

router = APIRouter(
    prefix="/categories",
    tags=["Categories"],
    responses={401: {"model": ErrorResponse}},
)


@router.post(
    "",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse}},
)
def create_category(data: CategoryCreate, user: CurrentUser, service: CategoryServiceDep):
    """Create a custom category."""
    return service.create_category(user.id, data)


@router.get("", response_model=list[CategoryRead])
def list_categories(
    user: CurrentUser,
    service: CategoryServiceDep,
    type: TransactionType | None = None,
):
    """List your categories, optionally only income or expense ones."""
    return service.list_categories(user.id, type)


@router.put(
    "/{category_id}",
    response_model=CategoryRead,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def update_category(
    category_id: int, data: CategoryUpdate, user: CurrentUser, service: CategoryServiceDep
):
    """Rename a category or change its description."""
    return service.update_category(user.id, category_id, data)


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def delete_category(category_id: int, user: CurrentUser, service: CategoryServiceDep):
    """Delete a category. Fails with 409 if transactions still use it."""
    service.delete_category(user.id, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
