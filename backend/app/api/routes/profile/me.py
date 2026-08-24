from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession

from backend.app.api.routes.auth.deps import CurrentUser
from backend.app.api.services.profile import get_user_with_profile
from backend.app.core.db import get_session
from backend.app.core.logging import get_logger
from backend.app.user_profile.schema import ProfileResponseSchema

logger = get_logger(__name__)

router = APIRouter(prefix="/profile")

@router.get("/me", response_model=ProfileResponseSchema, status_code=status.HTTP_200_OK)
async def get_my_profile(current_user: CurrentUser, session: AsyncSession = Depends(get_session)):
    try:
        user = await get_user_with_profile(current_user.id, session)
        response = ProfileResponseSchema(
            username=user.username or "",
            first_name=user.first_name,
            middle_name=user.middle_name,
            last_name=user.last_name,
            email=user.email,
            id_no=user.id_no,
            role=user.role,
            profile=user.profile,
        )
        logger.debug(f"Successfully fetched profile for user {user.id}")
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error getting profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": "Failed to fetch user profile",
                "action": "Please try again later",
            },
        )