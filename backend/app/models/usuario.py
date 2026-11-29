import enum
from datetime import datetime

from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core import clock
from app.db.session import Base


class Perfil(str, enum.Enum):
    """Os quatro perfis de usuário do sistema (ERS, seção 2.3)."""

    CLIENTE = "cliente"
    BARBEIRO = "barbeiro"
    RECEPCIONISTA = "recepcionista"
    DONO = "dono"


def _valores(enum_cls):
    return [item.value for item in enum_cls]


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    telefone: Mapped[str] = mapped_column(String(20))
    senha_hash: Mapped[str] = mapped_column(String(100))
    perfil: Mapped[Perfil] = mapped_column(Enum(Perfil, native_enum=False, length=20, values_callable=_valores))
    ativo: Mapped[bool] = mapped_column(default=True)
    criado_em: Mapped[datetime] = mapped_column(default=clock.agora)
