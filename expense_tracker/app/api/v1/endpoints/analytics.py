"""Analytics endpoints."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.v1.deps import AnalyticsServiceDep, CurrentUser
from app.models.enums import TransactionType
from app.schemas.analytics import (
    CategoryTotal,
    Granularity,
    MonthlyPoint,
    PeriodPoint,
    SavingsPoint,
    SummaryResponse,
)
from app.schemas.common import ErrorResponse

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
    responses={401: {"model": ErrorResponse}},
)

MonthParam = Annotated[int | None, Query(ge=1, le=12)]
YearParam = Annotated[int | None, Query(ge=2000, le=2100)]


@router.get("/summary", response_model=SummaryResponse)
def summary(
    user: CurrentUser,
    service: AnalyticsServiceDep,
    month: MonthParam = None,
    year: YearParam = None,
    start_date: date | None = None,
    end_date: date | None = None,
):
    """Income, expenses, savings, balance and top spending category."""
    return service.summary(
        user.id, month=month, year=year, start_date=start_date, end_date=end_date
    )


@router.get("/monthly", response_model=list[MonthlyPoint])
def monthly(
    user: CurrentUser,
    service: AnalyticsServiceDep,
    year: YearParam = None,
    category_id: Annotated[int | None, Query(gt=0)] = None,
):
    """Income and expenses for each month of a year (defaults to this year)."""
    return service.monthly(user.id, year or date.today().year, category_id)


@router.get("/categories", response_model=list[CategoryTotal])
def categories(
    user: CurrentUser,
    service: AnalyticsServiceDep,
    transaction_type: TransactionType = TransactionType.EXPENSE,
    month: MonthParam = None,
    year: YearParam = None,
    start_date: date | None = None,
    end_date: date | None = None,
):
    """Category-wise breakdown with each category's share of the total."""
    return service.categories(
        user.id,
        transaction_type=transaction_type,
        month=month,
        year=year,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/savings", response_model=list[SavingsPoint])
def savings(user: CurrentUser, service: AnalyticsServiceDep, year: YearParam = None):
    """Monthly and cumulative savings for a year (defaults to this year)."""
    return service.savings(user.id, year or date.today().year)


@router.get("/periodic", response_model=list[PeriodPoint])
def periodic(
    user: CurrentUser,
    service: AnalyticsServiceDep,
    granularity: Granularity = Granularity.MONTHLY,
    start_date: date | None = None,
    end_date: date | None = None,
    category_id: Annotated[int | None, Query(gt=0)] = None,
):
    """Daily, weekly or monthly income/expense summaries for a date range."""
    return service.periodic(
        user.id,
        granularity=granularity,
        start_date=start_date,
        end_date=end_date,
        category_id=category_id,
    )
