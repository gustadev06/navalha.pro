from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PlanoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    preco: Decimal = Field(examples=["160.00"])
    cortes_por_mes: int
    duracao_dias: int


class PlanoAtualizar(BaseModel):
    preco: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2, examples=[160.00])
    cortes_por_mes: int | None = Field(default=None, ge=1, le=31, examples=[5])


class AssinaturaCriar(BaseModel):
    cliente_id: int = Field(examples=[9])


class AssinaturaOut(BaseModel):
    id: int
    cliente_id: int
    cliente_nome: str
    inicio: date
    vencimento: date
    ativa: bool
    preco_pago: Decimal = Field(examples=["160.00"])
    cortes_por_mes: int
    cortes_usados: int = Field(description="Cortes concluídos ou perdidos por falta no período (RN11).")
    cortes_reservados: int = Field(description="Cortes já agendados e ainda não realizados.")
    cortes_disponiveis: int
