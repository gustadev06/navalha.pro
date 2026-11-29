from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.usuario import Perfil, Usuario


class UsuarioRepository:
    """Acesso aos dados da tabela usuarios."""

    def __init__(self, db: Session):
        self.db = db

    def buscar_por_id(self, usuario_id: int) -> Usuario | None:
        return self.db.get(Usuario, usuario_id)

    def buscar_por_email(self, email: str) -> Usuario | None:
        return self.db.scalar(select(Usuario).where(Usuario.email == email.lower()))

    def listar(self, perfil: Perfil | None = None, apenas_ativos: bool = False) -> list[Usuario]:
        consulta = select(Usuario).order_by(Usuario.nome)
        if perfil:
            consulta = consulta.where(Usuario.perfil == perfil)
        if apenas_ativos:
            consulta = consulta.where(Usuario.ativo.is_(True))
        return list(self.db.scalars(consulta))

    def existe_algum(self) -> bool:
        return self.db.scalar(select(Usuario.id).limit(1)) is not None

    def salvar(self, usuario: Usuario) -> Usuario:
        self.db.add(usuario)
        self.db.commit()
        self.db.refresh(usuario)
        return usuario
