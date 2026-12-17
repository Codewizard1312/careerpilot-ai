import logging
import time
import uuid
from dataclasses import dataclass
from typing import Any

import httpx
from fastapi import Depends, Header, HTTPException, Request, status
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models.entities import Profile

logger = logging.getLogger("careerpilot.auth")

_JWKS_CACHE: dict[str, Any] = {"keys": None, "fetched_at": 0.0}
_JWKS_TTL_SECONDS = 3600


@dataclass
class AuthenticatedUser:
    user_id: str
    email: str
    role: str = "user"
    full_name: str = ""


async def _fetch_jwks(supabase_url: str) -> list[dict[str, Any]]:
    now = time.monotonic()
    if _JWKS_CACHE["keys"] is not None and (now - _JWKS_CACHE["fetched_at"]) < _JWKS_TTL_SECONDS:
        return _JWKS_CACHE["keys"]
    jwks_url = f"{supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(jwks_url)
        resp.raise_for_status()
        keys = resp.json().get("keys", [])
        _JWKS_CACHE["keys"] = keys
        _JWKS_CACHE["fetched_at"] = now
        return keys


async def decode_supabase_jwt(token: str, settings: Settings) -> dict[str, Any]:
    unverified_header = jwt.get_unverified_header(token)
    alg = unverified_header.get("alg", "HS256")

    if alg.startswith("HS"):
        if not settings.supabase_jwt_secret:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "AUTH_MISCONFIGURED", "message": "JWT secret not configured"},
            )
        return jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=[alg],
            options={"verify_aud": False},
        )

    if settings.supabase_url:
        keys = await _fetch_jwks(settings.supabase_url)
        kid = unverified_header.get("kid")
        key = next((k for k in keys if k.get("kid") == kid), None) or (keys[0] if keys else None)
        if key:
            return jwt.decode(
                token,
                key,
                algorithms=[alg],
                options={"verify_aud": False},
            )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "INVALID_TOKEN", "message": "Unable to verify authentication token"},
    )


async def _ensure_profile(
    db: AsyncSession, user_id: str, email: str, full_name: str, settings: Settings
) -> Profile:
    stmt = select(Profile).where(Profile.id == user_id)
    res = await db.execute(stmt)
    profile = res.scalar_one_or_none()
    if profile is not None:
        return profile

    role = "admin" if email.lower() in settings.admin_email_set else "user"
    profile = Profile(
        id=user_id,
        email=email,
        full_name=full_name or email.split("@")[0],
        role=role,
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return profile


def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


async def get_optional_user(
    request: Request,
    authorization: str | None = Header(default=None),
    x_dev_user_id: str | None = Header(default=None),
    x_dev_user_email: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> AuthenticatedUser | None:
    settings = get_settings()
    token = _extract_bearer(authorization)

    if token:
        try:
            claims = await decode_supabase_jwt(token, settings)
        except JWTError as exc:
            logger.warning("JWT verification failed: %s", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "INVALID_TOKEN", "message": "Invalid or expired token"},
            ) from exc

        sub = str(claims.get("sub") or "")
        email = str(claims.get("email") or "")
        if not sub or not email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "INVALID_CLAIMS", "message": "Token missing required claims"},
            )
        user_meta = claims.get("user_metadata") or {}
        full_name = str(user_meta.get("full_name") or user_meta.get("name") or "")
        profile = await _ensure_profile(db, sub, email, full_name, settings)
        request.state.user_id = profile.id
        return AuthenticatedUser(
            user_id=profile.id, email=profile.email, role=profile.role, full_name=profile.full_name
        )

    if settings.allow_dev_auth_bypass and settings.environment in {"development", "test"}:
        if x_dev_user_id:
            try:
                normalized_id = str(uuid.UUID(x_dev_user_id))
            except ValueError:
                normalized_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, x_dev_user_id))
            email = x_dev_user_email or f"{x_dev_user_id}@local.careerpilot.dev"
            profile = await _ensure_profile(db, normalized_id, email, "", settings)
            request.state.user_id = profile.id
            return AuthenticatedUser(
                user_id=profile.id,
                email=profile.email,
                role=profile.role,
                full_name=profile.full_name,
            )

    return None


async def get_current_user(
    user: AuthenticatedUser | None = Depends(get_optional_user),
) -> AuthenticatedUser:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Authentication required"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def require_admin(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Administrator privileges required"},
        )
    return user
