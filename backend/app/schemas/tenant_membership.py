
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


MemberRole = Literal["admin", "member"]


class TenantMemberCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    role: MemberRole = "member"


class TenantMemberUpdate(BaseModel):
    role: MemberRole


class TenantMemberResponse(BaseModel):
    user_id: int
    email: str
    role: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
