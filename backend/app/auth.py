from fastapi import Depends, Header, HTTPException, status

from app.config import settings


def require_bearer_auth(authorization: str | None = Header(default=None)) -> None:
    if not settings.enable_auth:
        return

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
        )

    token = authorization.removeprefix("Bearer ").strip()
    if not settings.api_bearer_token or token != settings.api_bearer_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token",
        )


AuthDependency = Depends(require_bearer_auth)
