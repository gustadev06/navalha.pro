"""Regras fixas de funcionamento da barbearia (BRD, seção 5.1)."""

from datetime import date, datetime, time, timedelta

# RN01: segunda a sábado das 9h às 21h, domingo das 9h às 14h.
# weekday(): 0 = segunda ... 6 = domingo
HORARIO_FUNCIONAMENTO: dict[int, tuple[time, time]] = {
    0: (time(9), time(21)),
    1: (time(9), time(21)),
    2: (time(9), time(21)),
    3: (time(9), time(21)),
    4: (time(9), time(21)),
    5: (time(9), time(21)),
    6: (time(9), time(14)),
}

# RN06: tolerância de atraso antes de o agendamento virar falta.
TOLERANCIA_ATRASO = timedelta(minutes=20)

# Intervalo entre os horários oferecidos na lista de horários livres.
INTERVALO_GRADE = timedelta(minutes=20)


def janela_do_dia(dia: date) -> tuple[datetime, datetime]:
    """Horário de abertura e de fechamento da barbearia em um dia."""
    abre, fecha = HORARIO_FUNCIONAMENTO[dia.weekday()]
    return datetime.combine(dia, abre), datetime.combine(dia, fecha)


def dentro_do_funcionamento(inicio: datetime, fim: datetime) -> bool:
    """True se o atendimento começa e termina dentro do horário de funcionamento do dia."""
    if inicio.date() != fim.date():
        return False
    abre, fecha = janela_do_dia(inicio.date())
    return abre <= inicio and fim <= fecha
