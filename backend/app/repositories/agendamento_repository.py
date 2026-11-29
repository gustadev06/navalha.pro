from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.agendamento import STATUS_QUE_OCUPAM, Agendamento, StatusAgendamento


class AgendamentoRepository:
    """Acesso aos dados da tabela agendamentos."""

    def __init__(self, db: Session):
        self.db = db

    def buscar_por_id(self, agendamento_id: int) -> Agendamento | None:
        return self.db.get(Agendamento, agendamento_id)

    def listar(
        self,
        inicio_de: datetime | None = None,
        inicio_ate: datetime | None = None,
        barbeiro_id: int | None = None,
        cliente_id: int | None = None,
        status: tuple[StatusAgendamento, ...] | None = None,
    ) -> list[Agendamento]:
        consulta = select(Agendamento).order_by(Agendamento.inicio)
        if inicio_de:
            consulta = consulta.where(Agendamento.inicio >= inicio_de)
        if inicio_ate:
            consulta = consulta.where(Agendamento.inicio < inicio_ate)
        if barbeiro_id:
            consulta = consulta.where(Agendamento.barbeiro_id == barbeiro_id)
        if cliente_id:
            consulta = consulta.where(Agendamento.cliente_id == cliente_id)
        if status:
            consulta = consulta.where(Agendamento.status.in_(status))
        return list(self.db.scalars(consulta).unique())

    def conflitos(self, barbeiro_id: int, inicio: datetime, fim: datetime, ignorar_id: int | None = None) -> list[Agendamento]:
        """Agendamentos do barbeiro que se sobrepõem ao intervalo [inicio, fim) (RN03)."""
        consulta = select(Agendamento).where(
            Agendamento.barbeiro_id == barbeiro_id,
            Agendamento.status.in_(STATUS_QUE_OCUPAM),
            Agendamento.inicio < fim,
            Agendamento.fim > inicio,
        )
        if ignorar_id:
            consulta = consulta.where(Agendamento.id != ignorar_id)
        return list(self.db.scalars(consulta).unique())

    def marcar_faltas(self, iniciados_antes_de: datetime) -> int:
        """Marca como falta os agendamentos que passaram da tolerância sem chegada (RN06)."""
        resultado = self.db.execute(
            update(Agendamento)
            .where(Agendamento.status == StatusAgendamento.AGENDADO, Agendamento.inicio < iniciados_antes_de)
            .values(status=StatusAgendamento.FALTA)
        )
        self.db.commit()
        return resultado.rowcount or 0

    def contar_do_plano(
        self,
        cliente_id: int,
        inicio_de: datetime,
        inicio_ate: datetime,
        status: tuple[StatusAgendamento, ...],
        ignorar_id: int | None = None,
    ) -> int:
        consulta = select(func.count(Agendamento.id)).where(
            Agendamento.cliente_id == cliente_id,
            Agendamento.usa_plano.is_(True),
            Agendamento.inicio >= inicio_de,
            Agendamento.inicio < inicio_ate,
            Agendamento.status.in_(status),
        )
        if ignorar_id:
            consulta = consulta.where(Agendamento.id != ignorar_id)
        return self.db.scalar(consulta) or 0

    def salvar(self, agendamento: Agendamento) -> Agendamento:
        self.db.add(agendamento)
        self.db.commit()
        self.db.refresh(agendamento)
        return agendamento
