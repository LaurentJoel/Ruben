import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import decode_token

bearer = HTTPBearer(auto_error=True)


def _payload(credentials: HTTPAuthorizationCredentials) -> dict:
    try:
        return decode_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expirée")
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session invalide")


def require_ets(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> dict:
    p = _payload(credentials)
    if p.get("role") != "ets":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Accès réservé aux responsables d'établissement")
    return p


def require_admin(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> dict:
    p = _payload(credentials)
    if p.get("role") != "super_admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Accès réservé au Super Admin")
    return p
