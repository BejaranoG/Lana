from fastapi import APIRouter, HTTPException

from ..auth import check_password, create_token
from ..schemas import LoginIn, TokenOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn):
    if not check_password(body.password):
        raise HTTPException(status_code=401, detail="Contraseña incorrecta")
    return TokenOut(token=create_token())
