"""Database-backed workspace discovery; never create a workspace during a read."""

from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from millos_api.database import get_db
from millos_api.dependencies import oauth2_scheme
from millos_api.models import Membership, MillRole, Tenant, User
from millos_api.security import decode_access_token

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def identity(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    user_id = decode_access_token(token)
    if db.bind.dialect.name == "postgresql":
        db.execute(text("SELECT set_config('millos.user_id', :id, true)"), {"id": str(user_id)})
    user = db.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))
    if user is None:
        raise HTTPException(401, "Account is unavailable")
    return user


def existing(db, user_id, selected=None):
    rows = db.execute(
        select(Tenant, Membership.role)
        .join(Membership, Membership.tenant_id == Tenant.id)
        .where(Membership.user_id == user_id, Membership.is_active.is_(True))
        .order_by(Tenant.created_at, Tenant.id)
    ).all()
    if not rows:
        return None
    usable = [(t, role) for t, role in rows if t.status == "active" and role in set(MillRole)]
    if not usable:
        raise HTTPException(403, "Your workspace is unavailable. Contact its administrator.")
    tenant, role = next(((t, r) for t, r in usable if t.id == selected), usable[0])
    return {"id": tenant.id, "name": tenant.name, "role": role, "timezone": tenant.timezone}


@router.get("/me")
def mine(
    user: User = Depends(identity),
    db: Session = Depends(get_db),
    selected: UUID | None = Header(None, alias="X-Mill-ID"),
):
    return {"workspace": existing(db, user.id, selected)}


class WorkspaceInput(BaseModel):
    name: str = Field(min_length=2, max_length=160)


@router.post("/me")
def create(payload: WorkspaceInput, user: User = Depends(identity), db: Session = Depends(get_db)):
    # Serialize requests for the same user. Registration already has a unique email constraint.
    db.scalar(select(User).where(User.id == user.id).with_for_update())
    if db.bind.dialect.name == "sqlite":
        db.execute(update(User).where(User.id == user.id).values(display_name=User.display_name))
    workspace = existing(db, user.id)
    if workspace:
        return {"workspace": workspace}
    if db.bind.dialect.name == "postgresql":
        db.execute(text("SELECT set_config('millos.bootstrap', 'true', true)"))
    tenant = Tenant(name=payload.name.strip())
    db.add(tenant)
    db.flush()
    db.add(Membership(tenant_id=tenant.id, user_id=user.id, role=MillRole.OWNER.value))
    db.commit()
    return {"workspace": {"id": tenant.id, "name": tenant.name, "role": MillRole.OWNER.value}}
