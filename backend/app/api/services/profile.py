import uuid

from fastapi import HTTPException, status
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from backend.app.auth.models import User
from backend.app.auth.schema import RoleChoicesSchema
from backend.app.core.logging import get_logger
from backend.app.user_profile.enums import ImageTypeEnum
from backend.app.user_profile.models import Profile
from backend.app.user_profile.schema import ProfileCreateSchema, ProfileUpdateSchema

logger = get_logger(__name__)

# Only these fields may be set by update_user_profile — the *_photo_url
# fields are excluded on purpose, they're only writable through the
# upload pipeline (update_profile_image_url below). ProfileUpdateSchema
# already omits these fields entirely (Stage 4.2), so this is a second,
# defense-in-depth layer.
_PHOTO_URL_FIELDS = {"profile_photo_url", "id_photo_url", "signature_photo_url"}

async def get_user_profile(user_id: uuid.UUID, session: AsyncSession) -> Profile | None:
    try:
        statement = select(Profile).where(Profile.user_id == user_id)
        result = await session.exec(statement)
        return result.first()
    except Exception as e:
        logger.error(f"Error fetching user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"status": "error", "message": "Failed to fetch user profile"},
        )


async def create_user_profile(
    user_id: uuid.UUID, profile_data: ProfileCreateSchema, session: AsyncSession
) -> Profile:
    try:
        existing_profile = await get_user_profile(user_id, session)
        if existing_profile:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"status": "error", "message": "Profile already exists for this user"},
            )

        profile = Profile(user_id=user_id, **profile_data.model_dump())
        session.add(profile)
        await session.commit()
        await session.refresh(profile)

        logger.info(f"Created profile for user {user_id}")
        return profile
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"status": "error", "message": "Failed to create user profile"},
        )

async def update_user_profile(
    user_id: uuid.UUID, profile_data: ProfileUpdateSchema, session: AsyncSession
) -> Profile:
    try:
        profile = await get_user_profile(user_id, session)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "status": "error",
                    "message": "Profile not found",
                    "action": "Please create a profile first",
                },
            )

        update_data = profile_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if field not in _PHOTO_URL_FIELDS:
                setattr(profile, field, value)

        await session.commit()
        await session.refresh(profile)

        logger.info(f"Updated profile for user {user_id}")
        return profile
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"status": "error", "message": "Failed to update user profile"},
        )

def initiate_image_upload(
    file_content: bytes,
    image_type: ImageTypeEnum,
    content_type: str,
    user_id: uuid.UUID,
) -> str:
    # .delay() itself is non-blocking (just publishes a message to
    # RabbitMQ), so this doesn't need to be async.
    try:
        from backend.app.core.tasks.image_upload import upload_profile_image_task

        task = upload_profile_image_task.delay(
            file_content, image_type.value, str(user_id), content_type
        )
        return task.id
    except Exception as e:
        logger.error(f"Error initiating image upload: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"status": "error", "message": "Failed to initiate image upload"},
        )

async def update_profile_image_url(
    user_id: uuid.UUID,
    image_type: ImageTypeEnum,
    image_url: str,
    session: AsyncSession,
) -> Profile:
    try:
        profile = await get_user_profile(user_id, session)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "status": "error",
                    "message": "Profile not found",
                    "action": "Please create a profile first",
                },
            )

        field_mapping = {
            ImageTypeEnum.PROFILE_PHOTO: "profile_photo_url",
            ImageTypeEnum.ID_PHOTO: "id_photo_url",
            ImageTypeEnum.SIGNATURE_PHOTO: "signature_photo_url",
        }
        field_name = field_mapping.get(image_type)
        if not field_name:
            raise ValueError(f"Invalid image type: {image_type}")

        setattr(profile, field_name, image_url)
        await session.commit()
        await session.refresh(profile)
        return profile
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating profile image url: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"status": "error", "message": "Failed to update profile image url"},
        )

async def get_user_with_profile(user_id: uuid.UUID, session: AsyncSession) -> User:
    try:
        statement = select(User).where(User.id == user_id)
        result = await session.exec(statement)
        user = result.first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"status": "error", "message": "User not found"},
            )
        # No manual refresh needed — User.profile uses lazy="selectin"
        # (Stage 4.4), so `profile` is already loaded here.
        return user
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching user with profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"status": "error", "message": "Failed to fetch user with profile."},
        )

async def get_all_user_profiles(
    session: AsyncSession,
    current_user: User,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[User], int]:
    try:
        if current_user.role != RoleChoicesSchema.BRANCH_MANAGER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "status": "error",
                    "message": "Access denied",
                    "action": "Only branch managers can access all profiles",
                },
            )

        count_result = await session.exec(select(User))
        total_count = len(count_result.all())

        statement = select(User).offset(skip).limit(limit).order_by(col(User.created_at).desc())
        result = await session.exec(statement)
        # No per-user refresh loop needed — lazy="selectin" already
        # eager-loads every user's profile in one extra query (Stage 4.4).
        # A per-user session.refresh(user, ["profile"]) here would defeat
        # that entirely and reintroduce N+1.
        users = list(result.all())

        return users, total_count
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching all user profiles: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "status": "error",
                "message": "Failed to fetch user profiles",
                "action": "Please try again later",
            },)