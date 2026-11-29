from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ServicoCriar(BaseModel):
    nome: str = Field(min_length=2, max_length=80, examples=["Corte simples"])
    preco: Decimal = Field(gt=0, max_digits=8, decimal_places=2, examples=[35.00])
    duracao_min: int = Field(default=40, ge=10, le=240, examples=[40])
    coberto_pelo_plano: bool = Field(default=False, description="True se o serviço é um corte coberto pelo plano mensal (RN10).")


class ServicoAtualizar(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=80)
    preco: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    duracao_min: int | None = Field(default=None, ge=10, le=240)
    coberto_pelo_plano: bool | None = None
    ativo: bool | None = None


class ServicoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    preco: Decimal = Field(examples=["35.00"])
    duracao_min: int
    coberto_pelo_plano: bool
    ativo: bool
