from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlmodel import Field, SQLModel

from backend.app.bank_account.enums import (
    AccountCurrencyEnum,
    AccountStatusEnum,
    AccountTypeEnum,
)

class BankAccountBaseSchema(SQLModel):
    account_type: AccountTypeEnum
    currency: AccountCurrencyEnum
    account_status: AccountStatusEnum = Field(default=AccountStatusEnum.Pending)
    account_number: str | None = Field(default=None, unique=True, index=True)
    account_name: str
    # Decimal, not float — money is never approximated. See NOTES.md
    # Stage 6.1 for why the reference project's `balance: float` was a
    # real bug given Stage 6.2's own Decimal-for-money principle.
    balance: Decimal = Field(default=Decimal("0.00"))
    is_primary: bool = Field(default=False)
    kyc_submitted: bool = Field(default=False)
    kyc_verified: bool = Field(default=False)
    kyc_verified_by: UUID | None = Field(default=None)
    interest_rate: Decimal = Field(default=Decimal("0.00"))


class BankAccountCreateSchema(BankAccountBaseSchema):
    account_number: str | None = None

class BankAccountReadSchema(BankAccountBaseSchema):
    id: UUID
    user_id: UUID
    account_number: str | None = None
    created_at: datetime
    updated_at: datetime


class BankAccountUpdateSchema(SQLModel):
    # Deliberately minimal: only fields a user may change through the
    # generic update endpoint. account_status/kyc_*/balance/interest_rate
    # are excluded on purpose — those change through dedicated, authorized
    # flows (activation, KYC review, deposit/withdrawal/transfer), never
    # a blanket PATCH. See NOTES.md Stage 6.1 for the mass-assignment risk
    # this avoids (the reference project's version inherited every field).
    account_name: str | None = None
    is_primary: bool | None = None