from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict


class UserRole(str, Enum):
    ADMIN = "admin"
    EMPLOYEE = "employee"


class UserModel:
    """MongoDB persistence helper for the users collection."""

    collection_name = "users"

    @staticmethod
    def build_document(
        name: str,
        email: str,
        password_hash: str,
        role: str = UserRole.EMPLOYEE.value,
        department: str = "Operations",
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        return {
            "name": name.strip(),
            "email": email.strip().lower(),
            "password_hash": password_hash,
            "role": role,
            "department": department.strip() or "Operations",
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        }

    @staticmethod
    def serialize(doc: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": str(doc["_id"]),
            "name": doc["name"],
            "email": doc["email"],
            "role": doc.get("role", UserRole.EMPLOYEE.value),
            "department": doc.get("department", "Operations"),
            "is_active": doc.get("is_active", True),
            "created_at": doc["created_at"],
            "updated_at": doc.get("updated_at", doc["created_at"]),
        }
