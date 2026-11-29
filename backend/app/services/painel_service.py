from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core import clock
from app.models.agendamento import STATUS_QUE_OCUPAM, StatusAgendamento
from app.models.usuario import Perfil
from app.repositories.agendamento_repository import AgendamentoRepository
from app.repositories.plano_repository import PlanoRepository
from app.repositories.usuario_repository import UsuarioRepository
from app.schemas.painel import AtendimentosBarbeiro, FaltasCliente, FaturamentoServico, MovimentoHora, PainelSemana
from app.services.faltas import processar_faltas


class PainelService:
    """Métricas semanais para o dono (RF22 a RF25)."""

    def __init__(self, db: Session):
        self.agendamentos = AgendamentoRepository(db)
        self.usuarios = UsuarioRepository(db)
        self.planos = PlanoRepository(db)

    def semana(self, inicio: date | None = None) -> PainelSemana:
        processar_faltas(self.agendamentos)
        hoje = clock.hoje()
        inicio = inicio or hoje - timedelta(days=hoje.weekday())  # segunda-feira da semana
        fim = inicio + timedelta(days=6)
        agendamentos = self.agendamentos.listar(datetime.combine(inicio, time.min), datetime.combine(fim + timedelta(days=1), time.min))
        concluidos = [a for a in agendamentos if a.status == StatusAgendamento.CONCLUIDO]

        # RF22: atendimentos concluídos por barbeiro
        por_barbeiro = Counter(a.barbeiro_id for a in concluidos)
        barbeiros = [
            AtendimentosBarbeiro(barbeiro_id=b.id, barbeiro_nome=b.nome, atendimentos=por_barbeiro.get(b.id, 0))
            for b in self.usuarios.listar(perfil=Perfil.BARBEIRO)
            if b.ativo or por_barbeiro.get(b.id)
        ]
        barbeiros.sort(key=lambda item: (-item.atendimentos, item.barbeiro_nome))

        # RF23: horários de maior movimento
        por_hora = Counter(a.inicio.hour for a in agendamentos if a.status in STATUS_QUE_OCUPAM)
        pico = [MovimentoHora(hora=f"{hora:02d}h", atendimentos=total) for hora, total in por_hora.most_common(5)]

        # RF24: faturamento por serviço (atendimentos pagos à parte) e planos vendidos
        faturamento: dict[str, list] = defaultdict(lambda: [0, Decimal("0.00")])
        for a in concluidos:
            if not a.usa_plano:
                faturamento[a.servico.nome][0] += 1
                faturamento[a.servico.nome][1] += a.preco
        por_servico = sorted(
            (FaturamentoServico(servico=nome, atendimentos=qtd, total=total) for nome, (qtd, total) in faturamento.items()),
            key=lambda item: -item.total,
        )
        vendidos = self.planos.assinaturas_vendidas_entre(inicio, fim)

        return PainelSemana(
            inicio=inicio,
            fim=fim,
            atendimentos_por_barbeiro=barbeiros,
            horarios_de_pico=pico,
            faturamento_por_servico=por_servico,
            faturamento_servicos_total=sum((item.total for item in por_servico), Decimal("0.00")),
            planos_vendidos=len(vendidos),
            receita_planos=sum((a.preco_pago for a in vendidos), Decimal("0.00")),
            assinantes_ativos=len({a.cliente_id for a in self.planos.assinaturas_vigentes(hoje)}),
            faltas=sum(1 for a in agendamentos if a.status == StatusAgendamento.FALTA),
        )

    def faltas_por_cliente(self) -> list[FaltasCliente]:
        """RF25: histórico de faltas por cliente (RN07: a falta não bloqueia, só fica registrada)."""
        processar_faltas(self.agendamentos)
        faltas = [a for a in self.agendamentos.listar(status=(StatusAgendamento.FALTA,)) if a.cliente_id]
        contagem = Counter((a.cliente_id, a.cliente.nome) for a in faltas)
        return [FaltasCliente(cliente_id=cid, cliente_nome=nome, faltas=total) for (cid, nome), total in contagem.most_common()]
