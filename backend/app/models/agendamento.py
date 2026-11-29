import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Enum, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core import clock
from app.db.session import Base
from app.models.servico import Servico
from app.models.usuario import Usuario


class StatusAgendamento(str, enum.Enum):
    AGENDADO = "agendado"
    CHEGOU = "chegou"
    CONCLUIDO = "concluido"
    CANCELADO = "cancelado"
    FALTA = "falta"


class OrigemAgendamento(str, enum.Enum):
    ONLINE = "online"  # o cliente agendou pelo sistema
    ENCAIXE = "encaixe"  # a recepção encaixou quem chegou sem horário


def _valores(enum_cls):
    return [item.value for item in enum_cls]


# Status que ocupam a agenda do barbeiro (falta e cancelado liberam o horário).
STATUS_QUE_OCUPAM = (StatusAgendamento.AGENDADO, StatusAgendamento.CHEGOU, StatusAgendamento.CONCLUIDO)


class Agendamento(Base):
    __tablename__ = "agendamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    nome_cliente_avulso: Mapped[str | None] = mapped_column(String(120), nullable=True)
    barbeiro_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    servico_id: Mapped[int] = mapped_column(ForeignKey("servicos.id"))
    inicio: Mapped[datetime] = mapped_column(index=True)
    fim: Mapped[datetime]
    status: Mapped[StatusAgendamento] = mapped_column(
        Enum(StatusAgendamento, native_enum=False, length=20, values_callable=_valores),
        default=StatusAgendamento.AGENDADO,
    )
    origem: Mapped[OrigemAgendamento] = mapped_column(
        Enum(OrigemAgendamento, native_enum=False, length=20, values_callable=_valores),
        default=OrigemAgendamento.ONLINE,
    )
    usa_plano: Mapped[bool] = mapped_column(default=False)
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2))  # preço no momento do agendamento
    criado_em: Mapped[datetime] = mapped_column(default=clock.agora)

    cliente: Mapped[Usuario | None] = relationship(foreign_keys=[cliente_id], lazy="joined")
    barbeiro: Mapped[Usuario] = relationship(foreign_keys=[barbeiro_id], lazy="joined")
    servico: Mapped[Servico] = relationship(lazy="joined")

    @property
    def nome_do_cliente(self) -> str:
        return self.cliente.nome if self.cliente else (self.nome_cliente_avulso or "Cliente avulso")
