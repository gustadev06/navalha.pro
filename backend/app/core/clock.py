"""Relógio da aplicação.

Todas as regras que dependem de "agora" (passado/futuro, tolerância de atraso,
falta) chamam esta função. Assim os testes conseguem simular qualquer data e hora.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.core.config import get_settings


def agora() -> datetime:
    """Data e hora atuais no fuso de Brasília, sem fuso anexado (é assim que gravamos no banco)."""
    return datetime.now(ZoneInfo(get_settings().fuso_horario)).replace(tzinfo=None, microsecond=0)


def hoje() -> date:
    return agora().date()
