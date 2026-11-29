from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core import clock
from app.core.exceptions import Conflito, NaoEncontrado, RegraDeNegocioViolada, SemPermissao
from app.core.funcionamento import INTERVALO_GRADE, TOLERANCIA_ATRASO, dentro_do_funcionamento, janela_do_dia
from app.models.agendamento import Agendamento, OrigemAgendamento, StatusAgendamento
from app.models.servico import Servico
from app.models.usuario import Perfil, Usuario
from app.repositories.agendamento_repository import AgendamentoRepository
from app.repositories.servico_repository import ServicoRepository
from app.repositories.usuario_repository import UsuarioRepository
from app.schemas.agendamento import AgendamentoCriar, AgendamentoRemarcar, HorariosLivres
from app.services.faltas import processar_faltas
from app.services.plano_service import PlanoService

EQUIPE_DA_RECEPCAO = (Perfil.RECEPCIONISTA, Perfil.DONO)

MSG_FORA_DO_HORARIO = (
    "Fora do horário de funcionamento. A barbearia atende de segunda a sábado, das 9h às 21h, e aos domingos, das 9h às 14h."
)


class AgendamentoService:
    """Agenda da barbearia: horários livres, agendamento, encaixe, cancelamento, falta (RF09 a RF16)."""

    def __init__(self, db: Session):
        self.agendamentos = AgendamentoRepository(db)
        self.usuarios = UsuarioRepository(db)
        self.servicos = ServicoRepository(db)
        self.planos = PlanoService(db)

    # ------------------------------------------------------------ consultas
    def processar_faltas(self) -> int:
        """RN06: quem não chegou até 20 minutos depois do horário vira falta e o horário é liberado."""
        return processar_faltas(self.agendamentos)

    def horarios_livres(self, barbeiro_id: int, servico_id: int, dia: date) -> HorariosLivres:
        barbeiro = self._barbeiro_ativo(barbeiro_id)
        servico = self._servico_ativo(servico_id)
        self.processar_faltas()

        abre, fecha = janela_do_dia(dia)
        duracao = timedelta(minutes=servico.duracao_min)
        ocupados = self.agendamentos.conflitos(barbeiro.id, abre, fecha)
        agora = clock.agora()

        horarios: list[str] = []
        inicio = abre
        while inicio + duracao <= fecha:
            fim = inicio + duracao
            livre = all(not (o.inicio < fim and o.fim > inicio) for o in ocupados)
            if inicio > agora and livre:
                horarios.append(inicio.strftime("%H:%M"))
            inicio += INTERVALO_GRADE
        return HorariosLivres(data=dia, barbeiro_id=barbeiro.id, servico_id=servico.id, duracao_min=servico.duracao_min, horarios=horarios)

    def listar(self, usuario: Usuario, dia: date | None = None, barbeiro_id: int | None = None) -> list[Agendamento]:
        """Cada perfil vê só o que pode ver (RN15)."""
        self.processar_faltas()
        de = datetime.combine(dia, time.min) if dia else None
        ate = de + timedelta(days=1) if de else None
        if usuario.perfil == Perfil.CLIENTE:
            return self.agendamentos.listar(de, ate, cliente_id=usuario.id)
        if usuario.perfil == Perfil.BARBEIRO:
            return self.agendamentos.listar(de, ate, barbeiro_id=usuario.id)
        return self.agendamentos.listar(de, ate, barbeiro_id=barbeiro_id)

    def buscar(self, usuario: Usuario, agendamento_id: int) -> Agendamento:
        self.processar_faltas()
        return self._carregar(usuario, agendamento_id)

    def _carregar(self, usuario: Usuario, agendamento_id: int) -> Agendamento:
        agendamento = self.agendamentos.buscar_por_id(agendamento_id)
        if not agendamento or not self._pode_ver(usuario, agendamento):
            raise NaoEncontrado("Agendamento não encontrado.")
        return agendamento

    # ------------------------------------------------------------- criação
    def criar(self, usuario: Usuario, dados: AgendamentoCriar) -> Agendamento:
        self.processar_faltas()
        barbeiro = self._barbeiro_ativo(dados.barbeiro_id)
        servico = self._servico_ativo(dados.servico_id)
        agora = clock.agora()

        if usuario.perfil == Perfil.CLIENTE:
            # RF10: o cliente agenda online, sempre para si mesmo
            if dados.cliente_id not in (None, usuario.id) or dados.nome_cliente_avulso:
                raise SemPermissao("Clientes só podem agendar para si mesmos.")
            if dados.inicio <= agora:
                raise RegraDeNegocioViolada("Escolha um horário no futuro.")
            cliente_id, nome_avulso, origem = usuario.id, None, OrigemAgendamento.ONLINE
        elif usuario.perfil in EQUIPE_DA_RECEPCAO:
            # RF11: a recepção encaixa quem chegou sem horário
            cliente_id, nome_avulso = self._cliente_do_encaixe(dados)
            if dados.inicio < agora - TOLERANCIA_ATRASO:
                raise RegraDeNegocioViolada("Não é possível registrar um atendimento no passado.")
            origem = OrigemAgendamento.ENCAIXE
        else:
            raise SemPermissao("Barbeiros não criam agendamentos.")

        fim = dados.inicio + timedelta(minutes=servico.duracao_min)  # RN02
        self._validar_horario(barbeiro.id, dados.inicio, fim)  # RN01, RN03, RN04

        if dados.usa_plano:
            if not cliente_id:
                raise RegraDeNegocioViolada("Só clientes cadastrados podem usar o plano mensal.")
            self.planos.validar_uso(cliente_id, servico, dados.inicio)  # RN09, RN10, RN12

        agendamento = Agendamento(
            cliente_id=cliente_id,
            nome_cliente_avulso=nome_avulso,
            barbeiro_id=barbeiro.id,
            servico_id=servico.id,
            inicio=dados.inicio,
            fim=fim,
            status=StatusAgendamento.AGENDADO,
            origem=origem,
            usa_plano=dados.usa_plano,
            preco=Decimal("0.00") if dados.usa_plano else servico.preco,
        )
        return self.agendamentos.salvar(agendamento)

    # ---------------------------------------------------------- alterações
    def remarcar(self, usuario: Usuario, agendamento_id: int, dados: AgendamentoRemarcar) -> Agendamento:
        """RN05: pode remarcar a qualquer momento antes do atendimento, sem custo."""
        self.processar_faltas()
        agendamento = self._carregar(usuario, agendamento_id)
        if usuario.perfil == Perfil.BARBEIRO:
            raise SemPermissao("Barbeiros não remarcam agendamentos.")
        agora = clock.agora()
        if agendamento.status != StatusAgendamento.AGENDADO or agendamento.inicio <= agora:
            raise RegraDeNegocioViolada("Só é possível remarcar antes do horário do atendimento.")
        if dados.inicio <= agora:
            raise RegraDeNegocioViolada("Escolha um horário no futuro.")

        barbeiro = self._barbeiro_ativo(dados.barbeiro_id or agendamento.barbeiro_id)
        fim = dados.inicio + timedelta(minutes=agendamento.servico.duracao_min)
        self._validar_horario(barbeiro.id, dados.inicio, fim, ignorar_id=agendamento.id)
        if agendamento.usa_plano and agendamento.cliente_id:
            self.planos.validar_uso(agendamento.cliente_id, agendamento.servico, dados.inicio, agendamento.id)

        agendamento.barbeiro = barbeiro
        agendamento.inicio = dados.inicio
        agendamento.fim = fim
        return self.agendamentos.salvar(agendamento)

    def cancelar(self, usuario: Usuario, agendamento_id: int) -> Agendamento:
        self.processar_faltas()
        agendamento = self._carregar(usuario, agendamento_id)
        if usuario.perfil == Perfil.BARBEIRO:
            raise SemPermissao("Barbeiros não cancelam agendamentos.")
        if agendamento.status not in (StatusAgendamento.AGENDADO, StatusAgendamento.CHEGOU):
            raise RegraDeNegocioViolada(f"Este agendamento não pode ser cancelado (situação: {agendamento.status.value}).")
        if usuario.perfil == Perfil.CLIENTE and agendamento.inicio <= clock.agora():
            raise RegraDeNegocioViolada("O horário já começou. Não é mais possível cancelar.")
        agendamento.status = StatusAgendamento.CANCELADO
        return self.agendamentos.salvar(agendamento)

    def registrar_chegada(self, usuario: Usuario, agendamento_id: int) -> Agendamento:
        """RF13: a recepção registra que o cliente chegou."""
        self.processar_faltas()
        agendamento = self._carregar(usuario, agendamento_id)
        if agendamento.status != StatusAgendamento.AGENDADO:
            raise RegraDeNegocioViolada(f"Não é possível registrar a chegada: o agendamento está como '{agendamento.status.value}'.")
        agendamento.status = StatusAgendamento.CHEGOU
        return self.agendamentos.salvar(agendamento)

    def concluir(self, usuario: Usuario, agendamento_id: int) -> Agendamento:
        """RF15: o barbeiro marca o atendimento como concluído."""
        self.processar_faltas()
        agendamento = self._carregar(usuario, agendamento_id)
        if usuario.perfil == Perfil.CLIENTE:
            raise SemPermissao("Somente a equipe da barbearia conclui atendimentos.")
        if agendamento.status not in (StatusAgendamento.AGENDADO, StatusAgendamento.CHEGOU):
            raise RegraDeNegocioViolada(f"Não é possível concluir: o agendamento está como '{agendamento.status.value}'.")
        if clock.agora() < agendamento.inicio:
            raise RegraDeNegocioViolada("O atendimento ainda não começou.")
        agendamento.status = StatusAgendamento.CONCLUIDO
        return self.agendamentos.salvar(agendamento)

    # -------------------------------------------------------------- apoio
    def _validar_horario(self, barbeiro_id: int, inicio: datetime, fim: datetime, ignorar_id: int | None = None) -> None:
        if not dentro_do_funcionamento(inicio, fim):
            raise RegraDeNegocioViolada(MSG_FORA_DO_HORARIO)
        if self.agendamentos.conflitos(barbeiro_id, inicio, fim, ignorar_id):
            raise Conflito("O barbeiro já tem um atendimento nesse horário. Escolha outro horário.")

    def _cliente_do_encaixe(self, dados: AgendamentoCriar) -> tuple[int | None, str | None]:
        if dados.cliente_id:
            cliente = self.usuarios.buscar_por_id(dados.cliente_id)
            if not cliente or cliente.perfil != Perfil.CLIENTE:
                raise NaoEncontrado("Cliente não encontrado.")
            return cliente.id, None
        if dados.nome_cliente_avulso and dados.nome_cliente_avulso.strip():
            return None, dados.nome_cliente_avulso.strip()
        raise RegraDeNegocioViolada("Informe o cliente cadastrado (cliente_id) ou o nome de quem chegou (nome_cliente_avulso).")

    def _barbeiro_ativo(self, barbeiro_id: int) -> Usuario:
        barbeiro = self.usuarios.buscar_por_id(barbeiro_id)
        if not barbeiro or barbeiro.perfil != Perfil.BARBEIRO or not barbeiro.ativo:
            raise NaoEncontrado("Barbeiro não encontrado.")
        return barbeiro

    def _servico_ativo(self, servico_id: int) -> Servico:
        servico = self.servicos.buscar_por_id(servico_id)
        if not servico or not servico.ativo:
            raise NaoEncontrado("Serviço não encontrado.")
        return servico

    @staticmethod
    def _pode_ver(usuario: Usuario, agendamento: Agendamento) -> bool:
        if usuario.perfil == Perfil.CLIENTE:
            return agendamento.cliente_id == usuario.id
        if usuario.perfil == Perfil.BARBEIRO:
            return agendamento.barbeiro_id == usuario.id
        return True
