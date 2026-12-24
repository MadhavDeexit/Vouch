from datetime import date, datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    computed_field,
    model_validator,
)


class AuditCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    company: str = Field(min_length=1, max_length=200)
    framework: str = Field(min_length=1, max_length=100)
    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def check_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must not be before start_date")
        return self


class AuditOut(AuditCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    created_at: datetime


class ControlCreate(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    title: str = Field(min_length=1, max_length=300)
    description: str | None = None


class ControlOut(ControlCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    audit_id: int


Role = Literal["admin", "owner", "reviewer"]
Status = Literal["pending", "submitted", "approved", "rejected"]


class UserBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    role: Role


class UserCreate(UserBase):
    password: str = Field(min_length=10, max_length=128)


class UserOut(UserBase):
    model_config = ConfigDict(from_attributes=True)
    mfa_enabled: bool

    id: int
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str


class RequestCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: str | None = None
    due_date: date
    owner_id: int
    reviewer_id: int | None = None


class RequestOut(RequestCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    control_id: int
    status: Status
    created_at: datetime

    @computed_field
    @property
    def is_overdue(self) -> bool:
        return self.due_date < date.today() and self.status != "approved"


class AuditSummary(BaseModel):
    total: int
    pending: int
    submitted: int
    approved: int
    rejected: int
    overdue: int


class FileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    request_id: int
    original_filename: str
    content_type: str | None
    size_bytes: int
    sha256: str
    uploaded_by_id: int
    uploaded_at: datetime


class ReviewCreate(BaseModel):
    decision: Literal["approved", "rejected"]
    comment: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def rejection_needs_comment(self):
        if self.decision == "rejected" and not (self.comment and self.comment.strip()):
            raise ValueError("A comment is required when rejecting evidence")
        return self


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    request_id: int
    reviewer_id: int
    decision: str
    comment: str | None
    created_at: datetime


class LogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_email: str | None
    action: str
    entity_type: str | None
    entity_id: int | None
    details: dict | None
    ip_address: str | None
    created_at: datetime
    hash: str


class ChainStatus(BaseModel):
    ok: bool
    checked: int
    broken_at_id: int | None


class LoginOut(BaseModel):
    access_token: str | None = None
    token_type: str = "bearer"
    mfa_required: bool = False
    mfa_token: str | None = None


class MfaVerify(BaseModel):
    mfa_token: str
    code: str = Field(min_length=6, max_length=32)


class PasswordConfirm(BaseModel):
    password: str = Field(max_length=128)


class MfaSetupOut(BaseModel):
    secret: str
    otpauth_uri: str


class CodeIn(BaseModel):
    code: str = Field(min_length=6, max_length=8)


class BackupCodesOut(BaseModel):
    backup_codes: list[str]


class ForgotPassword(BaseModel):
    email: EmailStr


class ResetPassword(BaseModel):
    token: str = Field(max_length=200)
    new_password: str = Field(min_length=10, max_length=128)