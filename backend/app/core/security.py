"""Segurança: hash de senha (RNF01) e token JWT (RNF02)."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import get_settings
from app.core.exceptions import NaoAutenticado


def gerar_hash_senha(senha: str) -> str:
    """Transforma a senha em um hash bcrypt. O banco nunca guarda a senha em texto."""
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_senha(senha: str, senha_hash: str) -> bool:
    """Confere se a senha digitada corresponde ao hash salvo."""
    try:
        return bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("utf-8"))
    except ValueError:
        return False


def criar_token(usuario_id: int, perfil: str) -> str:
    """Gera o token JWT que o frontend envia em cada requisição (cabeçalho Authorization)."""
    settings = get_settings()
    agora_utc = datetime.now(timezone.utc)
    payload = {
        "sub": str(usuario_id),
        "perfil": perfil,
        "iat": agora_utc,
        "exp": agora_utc + timedelta(minutes=settings.jwt_expira_minutos),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algoritmo)


def decodificar_token(token: str) -> dict:
    """Valida a assinatura e a validade do token. Token inválido ou vencido gera 401."""
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algoritmo])
    except jwt.ExpiredSignatureError as erro:
        raise NaoAutenticado("Sua sessão expirou. Faça login novamente.") from erro
    except jwt.InvalidTokenError as erro:
        raise NaoAutenticado("Token de acesso inválido.") from erro
