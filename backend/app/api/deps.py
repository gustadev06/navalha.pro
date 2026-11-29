"""Dependências das rotas: usuário logado e controle de acesso por perfil (RF03, RNF03)."""

from collections.abc import Callable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.exceptions import NaoAutenticado, SemPermissao
from app.core.security import decodificar_token
from app.db.session import get_db
from app.models.usuario import Perfil, Usuario
from app.repositories.usuario_repository import UsuarioRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def usuario_logado(token: str | None = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> Usuario:
    """Lê o token do cabeçalho Authorization e devolve o usuário dono dele. Sem token válido: 401."""
    if not token:
        raise NaoAutenticado("Faça login para acessar este recurso.")
    payload = decodificar_token(token)
    usuario = UsuarioRepository(db).buscar_por_id(int(payload["sub"]))
    if not usuario or not usuario.ativo:
        raise NaoAutenticado("Usuário inválido ou desativado.")
    return usuario


def exigir_perfis(*perfis: Perfil) -> Callable[..., Usuario]:
    """Libera a rota só para os perfis informados. Outro perfil logado: 403."""

    def verificar(usuario: Usuario = Depends(usuario_logado)) -> Usuario:
        if usuario.perfil not in perfis:
            raise SemPermissao("Seu perfil não tem permissão para esta ação.")
        return usuario

    return verificar


apenas_dono = exigir_perfis(Perfil.DONO)
equipe_recepcao = exigir_perfis(Perfil.RECEPCIONISTA, Perfil.DONO)
apenas_cliente = exigir_perfis(Perfil.CLIENTE)
