from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core import clock
from app.db.session import Base
from app.models.usuario import Usuario


class Plano(Base):
    """Configuração do plano mensal da barbearia (RN08 e RN09). Existe um só."""

    __tablename__ = "planos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(60))
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    cortes_por_mes: Mapped[int]
    duracao_dias: Mapped[int] = mapped_column(default=30)


class Assinatura(Base):
    """Um período do plano mensal de um cliente (cada renovação cria uma nova)."""

    __tablename__ = "assinaturas"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    plano_id: Mapped[int] = mapped_column(ForeignKey("planos.id"))
    inicio: Mapped[date]
    vencimento: Mapped[date]
    preco_pago: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    criado_em: Mapped[datetime] = mapped_column(default=clock.agora)

    cliente: Mapped[Usuario] = relationship(lazy="joined")
    plano: Mapped[Plano] = relationship(lazy="joined")
