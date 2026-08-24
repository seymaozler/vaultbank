from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession

from backend.app.api.routes.auth.deps import CurrentUser
from backend.app.api.services.bank_account import create_bank_account
from backend.app.bank_account.schema import BankAccountCreateSchema, BankAccountReadSchema
from backend.app.core.db import get_session
from backend.app.core.logging import get_logger
from backend.app.core.services.bank_account_created_email import send_account_created_email

logger = get_logger(__name__)

router = APIRouter(prefix="/bank-account")


@router.post(
    "/create",
    response_model=BankAccountReadSchema,
    status_code=status.HTTP_201_CREATED,
    description=(
        "Create a new bank account. Requires completed profile and at least "
        "one next of kin. Maximum accounts per user is capped (see settings)."
    ),
)
async def create_account(
    account_data: BankAccountCreateSchema,
    current_user: CurrentUser,
    session: AsyncSession = Depends(get_session),
) -> BankAccountReadSchema:
    try:
        account = await create_bank_account(
            user_id=current_user.id, account_data=account_data, session=session
        )

        # Email failure never invalidates a successfully created account —
        # log and move on. account_number missing here would be a real
        # bug in create_bank_account itself, so it's a warning, not a
        # (silently swallowed) HTTPException — see NOTES.md Stage 6.5.
        if not account.account_number:
            logger.warning(f"Account {account.id} created without an account_number")
        else:
            try:
                await send_account_created_email(
                    email=current_user.email,
                    full_name=current_user.full_name,
                    account_number=account.account_number,
                    account_name=account.account_name,
                    account_type=account.account_type.value,
                    currency=account.currency.value,
                    identification_type=current_user.profile.means_of_identification.value,
                )
            except Exception as e:
                logger.error(f"Failed to send account creation email: {e}")

        logger.info(f"Created account for user {current_user.email}")
        return BankAccountReadSchema.model_validate(account)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create account: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": "Failed to create account",
                "action": "Please try again later",
            },
        )
