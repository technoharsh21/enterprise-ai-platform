
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PaymentRequestCreate(BaseModel):
    invoice_id: int = Field(gt=0)


class PaymentApprovalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    invoice_id: int
    requested_by: int
    amount: Decimal
    currency: str
    status: str
    approved_by: int | None
    approved_at: datetime | None
    executed_at: datetime | None
    idempotency_key: str
    created_at: datetime
    updated_at: datetime


class PaymentActionResponse(BaseModel):
    message: str
    approval: PaymentApprovalResponse


class PaymentListResponse(BaseModel):
    items: list[PaymentApprovalResponse]
    total: int
    limit: int
    offset: int


class PaymentExecutionResponse(BaseModel):
    message: str
    approval: PaymentApprovalResponse
    invoice_status: Literal["paid"]
