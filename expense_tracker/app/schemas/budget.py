"""Budget schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

Amount = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class BudgetCreate(BaseModel):
    """Payload for setting a monthly budget. ``category_id`` null means overall."""

    category_id: int | None = Field(default=None, gt=0)
    amount: Amount
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2000, le=2100)


class BudgetUpdate(BaseModel):
    """Payload for changing a budget's amount."""

    amount: Amount


class BudgetRead(BaseModel):
    """A budget together with how much of it has been used."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    category_id: int | None
    category_name: str | None
    amount: Decimal
    month: int
    year: int
    spent: Decimal
    remaining: Decimal
    utilization_percent: Decimal
    is_overspent: bool
    created_at: datetime
    updated_at: datetime
