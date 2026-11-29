from pydantic import BaseModel

from app.schemas.usuario import UsuarioOut


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expira_em_minutos: int
    usuario: UsuarioOut
