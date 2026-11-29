from decimal import Decimal

from sqlalchemy import Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Servico(Base):
    __tablename__ = "servicos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(80), unique=True)
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    duracao_min: Mapped[int] = mapped_column(default=40)  # RN02
    coberto_pelo_plano: Mapped[bool] = mapped_column(default=False)  # RN10: só cortes
    ativo: Mapped[bool] = mapped_column(default=True)
