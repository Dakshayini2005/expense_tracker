"""Category schemas."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from app.models.enums import TransactionType

CategoryName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
CategoryDescription = Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)]


class CategoryCreate(BaseModel):
    """Payload for creating a custom category."""

    name: CategoryName
    type: TransactionType
    description: CategoryDescription | None = None


class CategoryUpdate(BaseModel):
    """Payload for editing a category. The type cannot change once created."""

    name: CategoryName | None = None
    description: CategoryDescription | None = None

    @model_validator(mode="after")
    def _at_least_one_field(self) -> "CategoryUpdate":
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name cannot be null")
        return self


class CategoryRead(BaseModel):
    """Category data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    type: TransactionType
    description: str | None
    created_at: datetime
