import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from pydantic import computed_field
from sqlalchemy import func, text
from sqlalchemy.dialects import postgresql as pg
from sqlmodel import Column, Field, Relationship

from backend.app.auth.schema import BaseUserSchema, RoleChoicesSchema

# Relationships to Transaction will be added here once that module
# exists (Stage 7) — see model_registry.py notes on why table discovery
# makes this safe to grow incrementally.
if TYPE_CHECKING:
    from backend.app.bank_account.models import BankAccount
    from backend.app.next_of_kin.models import NextOfKin
    from backend.app.user_profile.models import Profile


class User(BaseUserSchema, table=True):
    id: uuid.UUID = Field(
        sa_column=Column(
            pg.UUID(as_uuid=True),
            primary_key=True,
        ),
        default_factory=uuid.uuid4,
    )
    hashed_password: str

    # Lockout tracking lives on the user row (not Redis) for persistence +
    # audit — see NOTES.md Stage 3.2.
    failed_login_attempts: int = Field(default=0, sa_type=pg.SMALLINT)
    last_failed_login: datetime | None = Field(
        default=None, sa_column=Column(pg.TIMESTAMP(timezone=True))
    )

    # Same reasoning applies to OTP: it's part of the durable user record,
    # not an ephemeral cache entry.
    otp: str = Field(max_length=6, default="")
    otp_expiry_time: datetime | None = Field(
        default=None, sa_column=Column(pg.TIMESTAMP(timezone=True))
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            pg.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=text("CURRENT_TIMESTAMP"),
        ),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(
            pg.TIMESTAMP(timezone=True),
            nullable=False,
            onupdate=func.current_timestamp(),
        ),
    )

    # uselist=False: this is a one-to-one relationship (one Profile per
    # User), not a list. lazy="selectin": eager-load the profile in the
    # same query as the user — avoids an N+1 query every time user.profile
    # is accessed (e.g. when serializing ProfileResponseSchema).
    profile: "Profile" = Relationship(
        back_populates="user",
        sa_relationship_kwargs={"uselist": False, "lazy": "selectin"},
    )

    # One-to-many, unlike profile above — a user can have several next of
    # kin (business rule: up to 3, enforced in the service layer, not
    # here — see NOTES.md Stage 5). No uselist=False needed: a list is
    # the correct default shape for this relationship.
    next_of_kins: list["NextOfKin"] = Relationship(back_populates="user")

    # One-to-many — a user can hold several accounts (checking, savings,
    # different currencies, ...).
    bank_accounts: list["BankAccount"] = Relationship(back_populates="user")

    @computed_field
    @property
    def full_name(self) -> str:
        full_name = f"{self.first_name} {self.middle_name + ' ' if self.middle_name else ''}{self.last_name}"
        return full_name.title().strip()

    def has_role(self, role: RoleChoicesSchema) -> bool:
        return self.role.value == role.value