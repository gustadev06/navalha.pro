"""Modelos do banco. Importar tudo aqui garante que todas as tabelas sejam criadas."""

from app.models.agendamento import Agendamento, OrigemAgendamento, StatusAgendamento
from app.models.plano import Assinatura, Plano
from app.models.servico import Servico
from app.models.usuario import Perfil, Usuario

__all__ = [
    "Agendamento",
    "Assinatura",
    "OrigemAgendamento",
    "Perfil",
    "Plano",
    "Servico",
    "StatusAgendamento",
    "Usuario",
]
