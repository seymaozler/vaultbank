from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession

from backend.app.api.services.user_auth import user_auth_service
from backend.app.auth.schema import AccountStatusSchema, EmailRequestSchema
from backend.app.auth.utils import create_activation_token
from backend.app.core.config import settings
from backend.app.core.db import get_session
from backend.app.core.logging import get_logger
from backend.app.core.services.activation_email import send_activation_email

logger = get_logger(__name__)

router = APIRouter(prefix="/auth")


@router.get("/activate/{token}", status_code=status.HTTP_200_OK)
async def activate_user(token: str, session: AsyncSession = Depends(get_session)):
    try:
        user = await user_auth_service.activate_user_account(token, session)
        return {"message": "Account activated successfully", "email": user.email}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to activate user account: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": "Failed to activate user account",
                "action": "Please try again later",
            },
        )
@router.post("/resend-activation-link", status_code=status.HTTP_200_OK)
async def resend_activation_link(
    email_data: EmailRequestSchema, session: AsyncSession = Depends(get_session)
):
    generic_message = {
        "message": "If an account exists with this email, please check your inbox for the activation link"
    }
    try:
        user = await user_auth_service.get_user_by_email(
            email_data.email, session, include_inactive=True
        )

        # Enumeration defence: same response whether the user exists,
        # is already active, or the email is unknown — see NOTES.md 3.8.
        if not user or user.is_active or user.account_status == AccountStatusSchema.ACTIVE:
            return generic_message

        activation_token = create_activation_token(user.id)
        await send_activation_email(user.email, activation_token)

        return generic_message
    except Exception as e:
        logger.error(f"Failed to resend activation link: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": "Failed to resend activation link",
                "action": "Please try again later or contact support if the issue persists",
            },
        )
