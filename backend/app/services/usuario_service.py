from sqlalchemy.orm import Session

from app.core.exceptions import Conflito, NaoEncontrado, RegraDeNegocioViolada
from app.core.security import gerar_hash_senha, verificar_senha
from app.models.usuario import Perfil, Usuario
from app.repositories.usuario_repository import UsuarioRepository
from app.schemas.usuario import FuncionarioAtualizar, FuncionarioCriar, MeuPerfilAtualizar


class UsuarioService:
    """Gestão de usuários: funcionários (RF04) e o próprio perfil (RF05)."""

    def __init__(self, db: Session):
        self.usuarios = UsuarioRepository(db)

    def buscar(self, usuario_id: int) -> Usuario:
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if not usuario:
            raise NaoEncontrado("Usuário não encontrado.")
        return usuario

    def listar(self, perfil: Perfil | None = None) -> list[Usuario]:
        return self.usuarios.listar(perfil=perfil)

    def listar_barbeiros_ativos(self) -> list[Usuario]:
        return self.usuarios.listar(perfil=Perfil.BARBEIRO, apenas_ativos=True)

    def criar_funcionario(self, dados: FuncionarioCriar) -> Usuario:
        if self.usuarios.buscar_por_email(dados.email):
            raise Conflito("Já existe uma conta com este e-mail.")
        funcionario = Usuario(
            nome=dados.nome.strip(),
            email=dados.email.lower(),
            telefone=dados.telefone,
            senha_hash=gerar_hash_senha(dados.senha),
            perfil=Perfil(dados.perfil),
        )
        return self.usuarios.salvar(funcionario)

    def atualizar_funcionario(self, usuario_id: int, dados: FuncionarioAtualizar) -> Usuario:
        funcionario = self.buscar_funcionario(usuario_id)
        for campo, valor in dados.model_dump(exclude_unset=True).items():
            setattr(funcionario, campo, valor)
        return self.usuarios.salvar(funcionario)

    def desativar_funcionario(self, usuario_id: int) -> Usuario:
        """Exclusão lógica: o funcionário some do sistema, mas o histórico de atendimentos fica."""
        funcionario = self.buscar_funcionario(usuario_id)
        funcionario.ativo = False
        return self.usuarios.salvar(funcionario)

    def atualizar_meu_perfil(self, usuario: Usuario, dados: MeuPerfilAtualizar) -> Usuario:
        if dados.nova_senha:
            if not dados.senha_atual or not verificar_senha(dados.senha_atual, usuario.senha_hash):
                raise RegraDeNegocioViolada("Para trocar a senha, informe a senha atual correta.")
            usuario.senha_hash = gerar_hash_senha(dados.nova_senha)
        if dados.nome:
            usuario.nome = dados.nome.strip()
        if dados.telefone:
            usuario.telefone = dados.telefone
        return self.usuarios.salvar(usuario)

    def buscar_funcionario(self, usuario_id: int) -> Usuario:
        usuario = self.buscar(usuario_id)
        if usuario.perfil not in (Perfil.BARBEIRO, Perfil.RECEPCIONISTA):
            raise NaoEncontrado("Funcionário não encontrado.")
        return usuario
