"""Transaction endpoints."""

from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.v1.deps import CurrentUser, TransactionServiceDep
from app.schemas.common import ErrorResponse, Page
from app.schemas.transaction import (
    TransactionCreate,
    TransactionFilterParams,
    TransactionRead,
    TransactionUpdate,
)

router = APIRouter(
    prefix="/transactions",
    tags=["Transactions"],
    responses={401: {"model": ErrorResponse}},
)


@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
def create_transaction(data: TransactionCreate, user: CurrentUser, service: TransactionServiceDep):
    """Record an income or expense."""
    return service.create(user.id, data)


@router.get("", response_model=Page[TransactionRead])
def list_transactions(
    filters: Annotated[TransactionFilterParams, Query()],
    user: CurrentUser,
    service: TransactionServiceDep,
):
    """List transactions with filters, search, sorting and pagination."""
    result = service.list_transactions(user.id, filters)
    return Page[TransactionRead].model_validate(
        {
            "items": result.items,
            "total": result.total,
            "page": filters.page,
            "page_size": filters.page_size,
        },
        from_attributes=True,
    )


@router.get(
    "/{transaction_id}",
    response_model=TransactionRead,
    responses={404: {"model": ErrorResponse}},
)
def get_transaction(transaction_id: int, user: CurrentUser, service: TransactionServiceDep):
    """Fetch one transaction."""
    return service.get(user.id, transaction_id)


@router.put(
    "/{transaction_id}",
    response_model=TransactionRead,
    responses={404: {"model": ErrorResponse}},
)
def update_transaction(
    transaction_id: int,
    data: TransactionUpdate,
    user: CurrentUser,
    service: TransactionServiceDep,
):
    """Update a transaction. Fields you leave out stay unchanged."""
    return service.update(user.id, transaction_id, data)


@router.delete(
    "/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse}},
)
def delete_transaction(transaction_id: int, user: CurrentUser, service: TransactionServiceDep):
    """Delete a transaction."""
    service.delete(user.id, transaction_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
