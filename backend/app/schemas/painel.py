from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class AtendimentosBarbeiro(BaseModel):
    barbeiro_id: int
    barbeiro_nome: str
    atendimentos: int


class MovimentoHora(BaseModel):
    hora: str
    atendimentos: int


class FaturamentoServico(BaseModel):
    servico: str
    atendimentos: int
    total: Decimal = Field(examples=["350.00"])


class PainelSemana(BaseModel):
    inicio: date
    fim: date
    atendimentos_por_barbeiro: list[AtendimentosBarbeiro]
    horarios_de_pico: list[MovimentoHora]
    faturamento_por_servico: list[FaturamentoServico]
    faturamento_servicos_total: Decimal = Field(examples=["1250.00"])
    planos_vendidos: int
    receita_planos: Decimal = Field(examples=["320.00"])
    assinantes_ativos: int
    faltas: int


class FaltasCliente(BaseModel):
    cliente_id: int
    cliente_nome: str
    faltas: int
