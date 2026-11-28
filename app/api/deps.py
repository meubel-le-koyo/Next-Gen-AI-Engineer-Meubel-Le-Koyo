from fastapi import Header, HTTPException, status
from typing import Optional
from app.config import get_settings

settings = get_settings()

def verify_internal_auth(x_internal_key: Optional[str] = Header(default=None, alias="x-internal-key")):
    """
    Validates internal service-to-service key if configured in environment.
    Allows seamless local testing when INTERNAL_API_KEY is unset.
    """
    if settings.internal_api_key:
        if not x_internal_key or x_internal_key != settings.internal_api_key:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Akses ditolak: Header 'x-internal-key' tidak valid."
            )
    return True
