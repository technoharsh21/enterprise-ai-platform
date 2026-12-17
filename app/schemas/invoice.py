
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


InvoiceStatus = Literal["pending", "overdue", "paid", "cancelled"]


class InvoiceCreate(BaseModel):
    invoice_number: str = Field(min_length=1, max_length=100)
    customer_name: str = Field(min_length=2, max_length=255)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    due_date: date | None = None

    @field_validator("invoice_number", "customer_name")
    @classmethod
    def validate_required_strings(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty.")
        return value

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        value = value.strip().upper()
        if len(value) != 3 or not value.isalpha():
            raise ValueError("Currency must be a three-letter code.")
        return value


class InvoiceUpdate(BaseModel):
    invoice_number: str | None = Field(
        default=None, min_length=1, max_length=100
    )
    customer_name: str | None = Field(
        default=None, min_length=2, max_length=255
    )
    amount: Decimal | None = Field(
        default=None, gt=0, max_digits=12, decimal_places=2
    )
    currency: str | None = Field(
        default=None, min_length=3, max_length=3
    )
    due_date: date | None = None

    @field_validator("invoice_number", "customer_name")
    @classmethod
    def validate_optional_strings(cls, value: str | None):
        if value is None:
            return value

        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty.")

        return value

    @field_validator("currency")
    @classmethod
    def validate_optional_currency(cls, value: str | None):
        if value is None:
            return value

        value = value.strip().upper()
        if len(value) != 3 or not value.isalpha():
            raise ValueError("Currency must be a three-letter code.")

        return value

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update.")

        for field in (
            "invoice_number",
            "customer_name",
            "amount",
            "currency",
        ):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")

        return self


class InvoiceStatusUpdate(BaseModel):
    status: Literal["overdue", "cancelled"]


class InvoiceResponse(BaseModel):
    id: int
    tenant_id: int
    invoice_number: str
    customer_name: str
    amount: Decimal
    currency: str
    status: InvoiceStatus
    due_date: date | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
