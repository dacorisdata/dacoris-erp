from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from jose import JWTError, jwt
from app.database import get_db
from app.models.user import User
from app.auth import (verify_password, create_access_token, create_refresh_token,
                      hash_password, ALGORITHM, get_current_user)
from app.config import settings
from app.schemas.auth import LoginRequest, TokenResponse, RefreshRequest, UserOut

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _issue_tokens(user: User) -> TokenResponse:
    user.last_login = datetime.now(timezone.utc)
    return TokenResponse(
        access_token=create_access_token(user.id, user.role, user.institution_id),
        refresh_token=create_refresh_token(user.id),
        user_id=user.id,
        role=user.role,
        institution_id=user.institution_id,
        full_name=f"{user.first_name} {user.last_name}",
    )


def _authenticate(email: str, password: str, db: Session) -> User:
    user = db.query(User).filter(User.email == email, User.is_active == True).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = _authenticate(payload.email, payload.password, db)
    tokens = _issue_tokens(user)
    db.commit()
    return tokens


@router.post("/token", response_model=TokenResponse)
def login_for_swagger(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """OAuth2 password flow for Swagger Authorize (username = email)."""
    user = _authenticate(form_data.username, form_data.password, db)
    tokens = _issue_tokens(user)
    db.commit()
    return tokens

@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        data = jwt.decode(payload.refresh_token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        if data.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = db.query(User).filter(User.id == int(data["sub"]), User.is_active == True).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    return TokenResponse(
        access_token=create_access_token(user.id, user.role, user.institution_id),
        refresh_token=create_refresh_token(user.id),
        user_id=user.id,
        role=user.role,
        institution_id=user.institution_id,
        full_name=f"{user.first_name} {user.last_name}",
    )

@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
