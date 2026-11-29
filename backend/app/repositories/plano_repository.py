from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.plano import Assinatura, Plano


class PlanoRepository:
    """Acesso aos dados das tabelas planos e assinaturas."""

    def __init__(self, db: Session):
        self.db = db

    def obter_plano(self) -> Plano | None:
        return self.db.scalar(select(Plano).order_by(Plano.id).limit(1))

    def salvar_plano(self, plano: Plano) -> Plano:
        self.db.add(plano)
        self.db.commit()
        self.db.refresh(plano)
        return plano

    def assinatura_vigente(self, cliente_id: int, dia: date) -> Assinatura | None:
        return self.db.scalar(
            select(Assinatura)
            .where(Assinatura.cliente_id == cliente_id, Assinatura.inicio <= dia, Assinatura.vencimento >= dia)
            .order_by(Assinatura.inicio.desc())
            .limit(1)
        )

    def ultima_assinatura(self, cliente_id: int) -> Assinatura | None:
        return self.db.scalar(select(Assinatura).where(Assinatura.cliente_id == cliente_id).order_by(Assinatura.vencimento.desc()).limit(1))

    def listar_assinaturas(self) -> list[Assinatura]:
        return list(self.db.scalars(select(Assinatura).order_by(Assinatura.vencimento.desc())).unique())

    def assinaturas_vigentes(self, dia: date) -> list[Assinatura]:
        return list(self.db.scalars(select(Assinatura).where(Assinatura.inicio <= dia, Assinatura.vencimento >= dia)).unique())

    def assinaturas_vendidas_entre(self, de: date, ate: date) -> list[Assinatura]:
        """Assinaturas com início no período [de, ate]."""
        return list(self.db.scalars(select(Assinatura).where(Assinatura.inicio >= de, Assinatura.inicio <= ate)).unique())

    def salvar_assinatura(self, assinatura: Assinatura) -> Assinatura:
        self.db.add(assinatura)
        self.db.commit()
        self.db.refresh(assinatura)
        return assinatura
