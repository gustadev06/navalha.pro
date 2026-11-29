"""RN06: quem não chegou até 20 minutos depois do horário vira falta e o horário é liberado.

Não há tarefa rodando em segundo plano: toda consulta que depende da agenda chama
esta função antes, e o banco é atualizado na hora.
"""

from app.core import clock
from app.core.funcionamento import TOLERANCIA_ATRASO
from app.repositories.agendamento_repository import AgendamentoRepository


def processar_faltas(agendamentos: AgendamentoRepository) -> int:
    return agendamentos.marcar_faltas(clock.agora() - TOLERANCIA_ATRASO)
