from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from millos_api.config import get_settings
from millos_api.database import get_db
from millos_api.dependencies import MillContext, get_context
from millos_api.models import Membership, MillRole, Tenant, User
from millos_api.schemas import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from millos_api.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    if get_settings().app_env == "production":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Self-service registration is disabled until email verification is configured",
        )
    email = str(payload.email).strip().lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Account could not be created"
        )
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name.strip(),
    )
    tenant = Tenant(name=payload.tenant_name.strip())
    if db.bind is not None and db.bind.dialect.name == "postgresql":
        db.execute(text("SELECT set_config('millos.bootstrap', 'true', true)"))
    db.add_all([user, tenant])
    try:
        db.flush()
        if db.bind is not None and db.bind.dialect.name == "postgresql":
            db.execute(
                text("SELECT set_config('millos.user_id', :user_id, true)"),
                {"user_id": str(user.id)},
            )
        db.add(Membership(tenant_id=tenant.id, user_id=user.id, role=MillRole.OWNER.value))
        token, duration = create_access_token(user.id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Account could not be created"
        ) from exc
    except HTTPException:
        db.rollback()
        raise
    return TokenResponse(access_token=token, expires_in=duration)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token, duration = create_access_token(user.id)
    return TokenResponse(access_token=token, expires_in=duration)


@router.get("/me", response_model=UserResponse)
def me(context: MillContext = Depends(get_context)) -> UserResponse:
    return UserResponse(
        id=context.user.id, email=context.user.email, display_name=context.user.display_name
    )
