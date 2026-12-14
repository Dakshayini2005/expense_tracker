"""Transaction schemas."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.models.enums import PaymentMethod, TransactionType

Amount = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]

MIN_TRANSACTION_DATE = date(2000, 1, 1)


def validate_transaction_date(value: date) -> date:
    """Reject dates before 2000 or in the future.

    One day of slack is allowed so users in time zones ahead of the server can
    still record "today".
    """
    if value < MIN_TRANSACTION_DATE:
        raise ValueError("transaction_date cannot be before 2000-01-01")
    if value > date.today() + timedelta(days=1):
        raise ValueError("transaction_date cannot be in the future")
    return value


class TransactionCreate(BaseModel):
    """Payload for recording a new transaction."""

    amount: Amount
    category_id: int = Field(gt=0)
    transaction_type: TransactionType
    description: Description
    transaction_date: date
    payment_method: PaymentMethod = PaymentMethod.OTHER

    @model_validator(mode="after")
    def _check_date(self) -> Self:
        validate_transaction_date(self.transaction_date)
        return self


class TransactionUpdate(BaseModel):
    """Payload for editing a transaction. Omitted fields stay unchanged."""

    amount: Amount | None = None
    category_id: int | None = Field(default=None, gt=0)
    transaction_type: TransactionType | None = None
    description: Description | None = None
    transaction_date: date | None = None
    payment_method: PaymentMethod | None = None

    @model_validator(mode="after")
    def _validate(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        if self.transaction_date is not None:
            validate_transaction_date(self.transaction_date)
        return self


class TransactionRead(BaseModel):
    """Transaction data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: Decimal
    category_id: int
    category_name: str
    transaction_type: TransactionType
    description: str
    transaction_date: date
    payment_method: PaymentMethod
    created_at: datetime
    updated_at: datetime


class SortField(StrEnum):
    """Columns a transaction list can be sorted by."""

    DATE = "transaction_date"
    AMOUNT = "amount"
    CREATED = "created_at"


class SortOrder(StrEnum):
    """Sort direction."""

    ASC = "asc"
    DESC = "desc"


class TransactionFilterParams(BaseModel):
    """Query parameters for listing transactions."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE)
    start_date: date | None = None
    end_date: date | None = None
    category_id: int | None = Field(default=None, gt=0)
    transaction_type: TransactionType | None = None
    payment_method: PaymentMethod | None = None
    search: str | None = Field(default=None, max_length=100)
    sort_by: SortField = SortField.DATE
    order: SortOrder = SortOrder.DESC

    @model_validator(mode="after")
    def _check_range(self) -> Self:
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date must be on or before end_date")
        return self
