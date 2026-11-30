from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from app.models.user import UserModel, UserRole
from app.schemas.auth import (
    PasswordChangeRequest,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    UserRoleUpdateRequest,
)
from app.services.activity_service import ActivityService
from app.utils.security import create_access_token, hash_password, verify_password
from app.utils.validators import parse_object_id


class AuthService:
    """Handles user registration, authentication, profile updates, and RBAC."""

    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self.db = db
        self.collection = db[UserModel.collection_name]
        self.activity = ActivityService(db)

    async def register_user(self, payload: UserRegisterRequest) -> Dict[str, Any]:
        normalized_email = payload.email.strip().lower()
        existing = await self.collection.find_one({"email": normalized_email})
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        # First registered user is promoted to admin if none exist yet, unless explicitly chosen
        total_users = await self.collection.count_documents({})
        assigned_role = (
            UserRole.ADMIN.value if total_users == 0 else payload.role.value
        )

        doc = UserModel.build_document(
            name=payload.name,
            email=normalized_email,
            password_hash=hash_password(payload.password),
            role=assigned_role,
            department=payload.department,
        )
        try:
            result = await self.collection.insert_one(doc)
        except DuplicateKeyError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        doc["_id"] = result.inserted_id
        user = UserModel.serialize(doc)
        token = create_access_token(subject=user["id"], role=user["role"])

        await self.activity.record(
            action="user_registered",
            resource_type="user",
            resource_id=user["id"],
            actor_id=user["id"],
            actor_name=user["name"],
            message=f"{user['name']} registered as {user['role']} ({user['department']}).",
        )
        return {"access_token": token, "token_type": "bearer", "user": user}

    async def authenticate_user(self, payload: UserLoginRequest) -> Dict[str, Any]:
        normalized_email = payload.email.strip().lower()
        doc = await self.collection.find_one({"email": normalized_email})
        if not doc or not verify_password(payload.password, doc.get("password_hash", "")):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        if not doc.get("is_active", True):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This user account is deactivated.",
            )

        user = UserModel.serialize(doc)
        token = create_access_token(subject=user["id"], role=user["role"])
        await self.activity.record(
            action="user_login",
            resource_type="user",
            resource_id=user["id"],
            actor_id=user["id"],
            actor_name=user["name"],
            message=f"{user['name']} signed in.",
        )
        return {"access_token": token, "token_type": "bearer", "user": user}

    async def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        oid = parse_object_id(user_id, "user_id")
        doc = await self.collection.find_one({"_id": oid})
        return UserModel.serialize(doc) if doc else None

    async def list_users(self, department: Optional[str] = None) -> List[Dict[str, Any]]:
        query: Dict[str, Any] = {}
        if department:
            query["department"] = department
        cursor = self.collection.find(query).sort("name", 1)
        return [UserModel.serialize(doc) async for doc in cursor]

    async def update_profile(
        self, user_id: str, payload: UserProfileUpdateRequest
    ) -> Dict[str, Any]:
        oid = parse_object_id(user_id, "user_id")
        updates: Dict[str, Any] = {}
        if payload.name is not None:
            updates["name"] = payload.name.strip()
        if payload.department is not None:
            updates["department"] = payload.department.strip()

        if not updates:
            existing = await self.get_user_by_id(user_id)
            if not existing:
                raise HTTPException(status_code=404, detail="User not found.")
            return existing

        updates["updated_at"] = datetime.now(timezone.utc)
        doc = await self.collection.find_one_and_update(
            {"_id": oid},
            {"$set": updates},
            return_document=True,
        )
        if not doc:
            raise HTTPException(status_code=404, detail="User not found.")
        return UserModel.serialize(doc)

    async def change_password(
        self, user_id: str, payload: PasswordChangeRequest
    ) -> None:
        oid = parse_object_id(user_id, "user_id")
        doc = await self.collection.find_one({"_id": oid})
        if not doc:
            raise HTTPException(status_code=404, detail="User not found.")
        if not verify_password(payload.current_password, doc.get("password_hash", "")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )
        await self.collection.update_one(
            {"_id": oid},
            {
                "$set": {
                    "password_hash": hash_password(payload.new_password),
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )

    async def update_user_role(
        self, target_user_id: str, payload: UserRoleUpdateRequest, actor: Dict[str, Any]
    ) -> Dict[str, Any]:
        oid = parse_object_id(target_user_id, "user_id")
        updates: Dict[str, Any] = {
            "role": payload.role.value,
            "updated_at": datetime.now(timezone.utc),
        }
        if payload.is_active is not None:
            updates["is_active"] = payload.is_active

        doc = await self.collection.find_one_and_update(
            {"_id": oid},
            {"$set": updates},
            return_document=True,
        )
        if not doc:
            raise HTTPException(status_code=404, detail="User not found.")
        updated = UserModel.serialize(doc)
        await self.activity.record(
            action="user_role_updated",
            resource_type="user",
            resource_id=updated["id"],
            actor_id=actor["id"],
            actor_name=actor["name"],
            message=f"Updated {updated['name']} role to {updated['role']}.",
        )
        return updated
