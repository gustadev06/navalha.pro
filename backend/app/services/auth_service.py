from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import Conflito, NaoAutenticado
from app.core.security import criar_token, gerar_hash_senha, verificar_senha
from app.models.usuario import Perfil, Usuario
from app.repositories.usuario_repository import UsuarioRepository
from app.schemas.auth import Token
from app.schemas.usuario import CadastroCliente, UsuarioOut


class AuthService:
    """Cadastro de clientes e login (RF01 e RF02)."""

    def __init__(self, db: Session):
        self.usuarios = UsuarioRepository(db)

    def registrar_cliente(self, dados: CadastroCliente) -> Usuario:
        if self.usuarios.buscar_por_email(dados.email):
            raise Conflito("Já existe uma conta com este e-mail.")
        cliente = Usuario(
            nome=dados.nome.strip(),
            email=dados.email.lower(),
            telefone=dados.telefone,
            senha_hash=gerar_hash_senha(dados.senha),
            perfil=Perfil.CLIENTE,
        )
        return self.usuarios.salvar(cliente)

    def autenticar(self, email: str, senha: str) -> Token:
        usuario = self.usuarios.buscar_por_email(email)
        # A mesma mensagem para e-mail inexistente e senha errada: não revela quem tem conta (CA01).
        if not usuario or not usuario.ativo or not verificar_senha(senha, usuario.senha_hash):
            raise NaoAutenticado("E-mail ou senha inválidos.")
        return Token(
            access_token=criar_token(usuario.id, usuario.perfil.value),
            expira_em_minutos=get_settings().jwt_expira_minutos,
            usuario=UsuarioOut.model_validate(usuario),
        )
