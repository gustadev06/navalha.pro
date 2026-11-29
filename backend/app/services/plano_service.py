from datetime import date, datetime, time, timedelta

from sqlalchemy.orm import Session

from app.core import clock
from app.core.exceptions import NaoEncontrado, RegraDeNegocioViolada
from app.models.agendamento import StatusAgendamento
from app.models.plano import Assinatura, Plano
from app.models.servico import Servico
from app.models.usuario import Perfil, Usuario
from app.repositories.agendamento_repository import AgendamentoRepository
from app.repositories.plano_repository import PlanoRepository
from app.repositories.usuario_repository import UsuarioRepository
from app.schemas.plano import AssinaturaOut, PlanoAtualizar
from app.services.faltas import processar_faltas

CORTES_USADOS = (StatusAgendamento.CONCLUIDO, StatusAgendamento.FALTA)  # RN11: falta também consome o corte
CORTES_RESERVADOS = (StatusAgendamento.AGENDADO, StatusAgendamento.CHEGOU)


class PlanoService:
    """Plano mensal e assinaturas dos clientes (RF17 a RF21, RN08 a RN12)."""

    def __init__(self, db: Session):
        self.planos = PlanoRepository(db)
        self.agendamentos = AgendamentoRepository(db)
        self.usuarios = UsuarioRepository(db)

    # ---------------------------------------------------------------- plano
    def obter_plano(self) -> Plano:
        plano = self.planos.obter_plano()
        if not plano:
            raise NaoEncontrado("O plano mensal ainda não foi configurado.")
        return plano

    def atualizar_plano(self, dados: PlanoAtualizar) -> Plano:
        plano = self.obter_plano()
        for campo, valor in dados.model_dump(exclude_unset=True).items():
            setattr(plano, campo, valor)
        return self.planos.salvar_plano(plano)

    # ---------------------------------------------------------- assinaturas
    def ativar_ou_renovar(self, cliente_id: int) -> AssinaturaOut:
        """Ativa o plano ou, se o cliente já tem um vigente, cria o próximo período logo após o vencimento."""
        cliente = self.usuarios.buscar_por_id(cliente_id)
        if not cliente or cliente.perfil != Perfil.CLIENTE:
            raise NaoEncontrado("Cliente não encontrado.")
        processar_faltas(self.agendamentos)
        plano = self.obter_plano()
        hoje = clock.hoje()
        ultima = self.planos.ultima_assinatura(cliente_id)
        inicio = ultima.vencimento + timedelta(days=1) if ultima and ultima.vencimento >= hoje else hoje
        assinatura = Assinatura(
            cliente_id=cliente.id,
            plano_id=plano.id,
            inicio=inicio,
            vencimento=inicio + timedelta(days=plano.duracao_dias - 1),
            preco_pago=plano.preco,
        )
        return self.resumo(self.planos.salvar_assinatura(assinatura))

    def minha_assinatura(self, cliente: Usuario) -> AssinaturaOut:
        processar_faltas(self.agendamentos)
        assinatura = self.planos.assinatura_vigente(cliente.id, clock.hoje()) or self.planos.ultima_assinatura(cliente.id)
        if not assinatura:
            raise NaoEncontrado("Você ainda não tem o plano mensal. Fale com a recepção para ativar.")
        return self.resumo(assinatura)

    def listar(self) -> list[AssinaturaOut]:
        processar_faltas(self.agendamentos)
        return [self.resumo(a) for a in self.planos.listar_assinaturas()]

    def resumo(self, assinatura: Assinatura, ignorar_agendamento_id: int | None = None) -> AssinaturaOut:
        """Saldo de cortes do período da assinatura (RF20)."""
        de = datetime.combine(assinatura.inicio, time.min)
        ate = datetime.combine(assinatura.vencimento + timedelta(days=1), time.min)
        usados = self.agendamentos.contar_do_plano(assinatura.cliente_id, de, ate, CORTES_USADOS)
        reservados = self.agendamentos.contar_do_plano(assinatura.cliente_id, de, ate, CORTES_RESERVADOS, ignorar_id=ignorar_agendamento_id)
        limite = assinatura.plano.cortes_por_mes
        hoje = clock.hoje()
        return AssinaturaOut(
            id=assinatura.id,
            cliente_id=assinatura.cliente_id,
            cliente_nome=assinatura.cliente.nome,
            inicio=assinatura.inicio,
            vencimento=assinatura.vencimento,
            ativa=assinatura.inicio <= hoje <= assinatura.vencimento,
            preco_pago=assinatura.preco_pago,
            cortes_por_mes=limite,
            cortes_usados=usados,
            cortes_reservados=reservados,
            cortes_disponiveis=max(limite - usados - reservados, 0),
        )

    def validar_uso(self, cliente_id: int, servico: Servico, inicio: datetime, ignorar_agendamento_id: int | None = None) -> None:
        """Confere se o cliente pode usar o plano neste agendamento (RN09, RN10 e RN12)."""
        if not servico.coberto_pelo_plano:
            raise RegraDeNegocioViolada("O plano mensal cobre apenas cortes. Este serviço é cobrado à parte.")
        assinatura = self.planos.assinatura_vigente(cliente_id, inicio.date())
        if not assinatura:
            raise RegraDeNegocioViolada("O cliente não tem plano mensal válido para esta data. Renove o plano para usar os cortes.")
        if self.resumo(assinatura, ignorar_agendamento_id).cortes_disponiveis <= 0:
            raise RegraDeNegocioViolada("Os cortes do plano deste mês já foram usados.")

    def vigente_em(self, cliente_id: int, dia: date) -> Assinatura | None:
        return self.planos.assinatura_vigente(cliente_id, dia)
