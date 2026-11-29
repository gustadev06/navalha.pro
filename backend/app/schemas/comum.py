"""Validações reaproveitadas por vários schemas."""

import re
from datetime import datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import AfterValidator

from app.core.config import get_settings


def _validar_senha(senha: str) -> str:
    if len(senha) < 6:
        raise ValueError("A senha deve ter pelo menos 6 caracteres.")
    if len(senha.encode("utf-8")) > 72:
        raise ValueError("A senha deve ter no máximo 72 caracteres.")
    return senha


def _validar_telefone(telefone: str) -> str:
    digitos = re.sub(r"\D", "", telefone)
    if not 10 <= len(digitos) <= 11:
        raise ValueError("Informe o telefone com DDD (10 ou 11 dígitos).")
    return digitos


def _para_horario_local(valor: datetime) -> datetime:
    """Datas com fuso (ex.: ...Z) são convertidas para o horário de Brasília (RNF15)."""
    if valor.tzinfo is not None:
        valor = valor.astimezone(ZoneInfo(get_settings().fuso_horario)).replace(tzinfo=None)
    return valor.replace(second=0, microsecond=0)


Senha = Annotated[str, AfterValidator(_validar_senha)]
Telefone = Annotated[str, AfterValidator(_validar_telefone)]
DataHoraLocal = Annotated[datetime, AfterValidator(_para_horario_local)]
