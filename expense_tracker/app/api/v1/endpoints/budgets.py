"""Budget endpoints."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.v1.deps import BudgetServiceDep, CurrentUser
from app.schemas.budget import BudgetCreate, BudgetRead, BudgetUpdate
from app.schemas.common import ErrorResponse

router = APIRouter(
    prefix="/budgets",
    tags=["Budgets"],
    responses={401: {"model": ErrorResponse}},
)


@router.post(
    "",
    response_model=BudgetRead,
    status_code=status.HTTP_201_CREATED,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def create_budget(data: BudgetCreate, user: CurrentUser, service: BudgetServiceDep):
    """Set an overall budget (omit category_id) or a category budget for a month."""
    return service.create(user.id, data)


@router.get("", response_model=list[BudgetRead])
def list_budgets(
    user: CurrentUser,
    service: BudgetServiceDep,
    month: Annotated[int | None, Query(ge=1, le=12)] = None,
    year: Annotated[int | None, Query(ge=2000, le=2100)] = None,
):
    """List a month's budgets with spent, remaining and utilization (defaults to this month)."""
    today = date.today()
    return service.list_budgets(user.id, month or today.month, year or today.year)


@router.put(
    "/{budget_id}",
    response_model=BudgetRead,
    responses={404: {"model": ErrorResponse}},
)
def update_budget(budget_id: int, data: BudgetUpdate, user: CurrentUser, service: BudgetServiceDep):
    """Change a budget's amount."""
    return service.update(user.id, budget_id, data)


@router.delete(
    "/{budget_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse}},
)
def delete_budget(budget_id: int, user: CurrentUser, service: BudgetServiceDep):
    """Delete a budget."""
    service.delete(user.id, budget_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
