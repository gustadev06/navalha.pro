from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.agendamento import Agendamento, OrigemAgendamento, StatusAgendamento
from app.schemas.comum import DataHoraLocal


class AgendamentoCriar(BaseModel):
    barbeiro_id: int = Field(examples=[2])
    servico_id: int = Field(examples=[2])
    inicio: DataHoraLocal = Field(examples=["2026-12-01T14:00:00"], description="Data e hora de início, no horário de Brasília.")
    usa_plano: bool = Field(default=False, description="Usar um corte do plano mensal.")
    cliente_id: int | None = Field(default=None, description="Só para a recepção: cliente cadastrado do encaixe.")
    nome_cliente_avulso: str | None = Field(
        default=None, max_length=120, description="Só para a recepção: nome de quem chegou sem cadastro."
    )


class AgendamentoRemarcar(BaseModel):
    inicio: DataHoraLocal = Field(examples=["2026-12-02T10:00:00"])
    barbeiro_id: int | None = Field(default=None, description="Opcional: trocar de barbeiro.")


class AgendamentoOut(BaseModel):
    id: int
    cliente_id: int | None
    cliente_nome: str
    barbeiro_id: int
    barbeiro_nome: str
    servico_id: int
    servico_nome: str
    inicio: datetime
    fim: datetime
    status: StatusAgendamento
    origem: OrigemAgendamento
    usa_plano: bool
    preco: Decimal = Field(examples=["35.00"])

    @classmethod
    def de_modelo(cls, ag: Agendamento) -> "AgendamentoOut":
        return cls(
            id=ag.id,
            cliente_id=ag.cliente_id,
            cliente_nome=ag.nome_do_cliente,
            barbeiro_id=ag.barbeiro_id,
            barbeiro_nome=ag.barbeiro.nome,
            servico_id=ag.servico_id,
            servico_nome=ag.servico.nome,
            inicio=ag.inicio,
            fim=ag.fim,
            status=ag.status,
            origem=ag.origem,
            usa_plano=ag.usa_plano,
            preco=ag.preco,
        )


class HorariosLivres(BaseModel):
    data: date
    barbeiro_id: int
    servico_id: int
    duracao_min: int
    horarios: list[str] = Field(examples=[["09:00", "09:20", "09:40"]])
