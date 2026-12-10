from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from millos_api.database import get_db
from millos_api.models import Membership, MillRole, Tenant, User
from millos_api.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


@dataclass(frozen=True)
class MillContext:
    user: User
    tenant_id: UUID
    role: str


def get_context(
    token: str = Depends(oauth2_scheme),
    requested_mill_id: UUID | None = Header(default=None, alias="X-Mill-ID"),
    db: Session = Depends(get_db),
) -> MillContext:
    user_id = decode_access_token(token)
    if db.bind is not None and db.bind.dialect.name == "postgresql":
        db.execute(
            text("SELECT set_config('millos.user_id', :user_id, true)"), {"user_id": str(user_id)}
        )
    user = db.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is unavailable"
        )

    memberships = db.scalars(
        select(Membership).where(Membership.user_id == user_id, Membership.is_active.is_(True))
    ).all()
    if requested_mill_id is None:
        if len(memberships) != 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Select one of your authorized mills using X-Mill-ID",
            )
        membership = memberships[0]
    else:
        membership = next((m for m in memberships if m.tenant_id == requested_mill_id), None)
        if membership is None:
            # Do not disclose whether an inaccessible mill exists.
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mill not found")

    tenant = db.scalar(select(Tenant).where(Tenant.id == membership.tenant_id))
    if tenant is None or tenant.status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Mill is unavailable")
    if membership.role not in {role.value for role in MillRole}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")

    if db.bind is not None and db.bind.dialect.name == "postgresql":
        db.execute(
            text("SELECT set_config('millos.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(membership.tenant_id)},
        )
    return MillContext(user=user, tenant_id=membership.tenant_id, role=membership.role)


def require_roles(*roles: str):
    def check(context: MillContext = Depends(get_context)) -> MillContext:
        if context.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission"
            )
        return context

    return check


OWNER_MANAGER = ("mill_owner", "factory_manager")
ENGINEERING = (*OWNER_MANAGER, "department_manager", "chief_engineer", "engineer")
MAINTENANCE = (*ENGINEERING, "maintenance_technician")
PRODUCTION_ENTRY = (*ENGINEERING, "operator")
PRODUCTION_REVIEW = (*OWNER_MANAGER, "department_manager")
