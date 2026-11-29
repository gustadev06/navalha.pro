from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.agendamento import Agendamento
from app.models.servico import Servico


class ServicoRepository:
    """Acesso aos dados da tabela servicos."""

    def __init__(self, db: Session):
        self.db = db

    def buscar_por_id(self, servico_id: int) -> Servico | None:
        return self.db.get(Servico, servico_id)

    def buscar_por_nome(self, nome: str) -> Servico | None:
        return self.db.scalar(select(Servico).where(func.lower(Servico.nome) == nome.lower()))

    def listar(self, apenas_ativos: bool = False) -> list[Servico]:
        consulta = select(Servico).order_by(Servico.nome)
        if apenas_ativos:
            consulta = consulta.where(Servico.ativo.is_(True))
        return list(self.db.scalars(consulta))

    def possui_agendamentos(self, servico_id: int) -> bool:
        return self.db.scalar(select(Agendamento.id).where(Agendamento.servico_id == servico_id).limit(1)) is not None

    def salvar(self, servico: Servico) -> Servico:
        self.db.add(servico)
        self.db.commit()
        self.db.refresh(servico)
        return servico

    def excluir(self, servico: Servico) -> None:
        self.db.delete(servico)
        self.db.commit()
