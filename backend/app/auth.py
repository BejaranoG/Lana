import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import API_TOKEN, APP_PASSWORD, SECRET_KEY, TOKEN_DAYS

bearer = HTTPBearer(auto_error=False)


def check_password(password: str) -> bool:
    return secrets.compare_digest(password, APP_PASSWORD)


def create_token() -> str:
    payload = {
        "sub": "owner",
        "exp": datetime.now(timezone.utc) + timedelta(days=TOKEN_DAYS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


def require_auth(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Falta el token")
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Token inválido o expirado")
    return payload["sub"]


def require_api_token(x_api_token: str = Header(default="")) -> None:
    if not API_TOKEN:
        raise HTTPException(status_code=503, detail="API_TOKEN no está configurado en el servidor")
    if not secrets.compare_digest(x_api_token, API_TOKEN):
        raise HTTPException(status_code=401, detail="Token de API inválido")
