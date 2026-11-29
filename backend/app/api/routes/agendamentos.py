from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import equipe_recepcao, usuario_logado
from app.api.routes.erros_doc import E400, E401, E404, E409, PROTEGIDA
from app.db.session import get_db
from app.models.usuario import Usuario
from app.schemas.agendamento import AgendamentoCriar, AgendamentoOut, AgendamentoRemarcar, HorariosLivres
from app.services.agendamento_service import AgendamentoService

router = APIRouter(prefix="/agendamentos", tags=["Agendamentos"])


@router.get(
    "/horarios-livres",
    response_model=HorariosLivres,
    summary="Horários livres de um barbeiro",
    description="RF09. Lista os horários em que o serviço cabe inteiro, dentro do funcionamento (RN01) e sem conflito (RN03).",
    responses={**E401, **E404},
)
def horarios_livres(
    barbeiro_id: int,
    servico_id: int,
    data: date = Query(examples=["2026-12-01"]),
    _: Usuario = Depends(usuario_logado),
    db: Session = Depends(get_db),
):
    return AgendamentoService(db).horarios_livres(barbeiro_id, servico_id, data)


@router.get(
    "",
    response_model=list[AgendamentoOut],
    summary="Listar agendamentos",
    description=(
        "Cliente: os próprios agendamentos. Barbeiro: a própria agenda (RF15). "
        "Recepção e dono: todos, com filtro por data e barbeiro (RF16)."
    ),
    responses=E401,
)
def listar(
    data: date | None = None,
    barbeiro_id: int | None = None,
    usuario: Usuario = Depends(usuario_logado),
    db: Session = Depends(get_db),
):
    return [AgendamentoOut.de_modelo(a) for a in AgendamentoService(db).listar(usuario, data, barbeiro_id)]


@router.get("/{agendamento_id}", response_model=AgendamentoOut, summary="Ver um agendamento", responses={**E401, **E404})
def ver(agendamento_id: int, usuario: Usuario = Depends(usuario_logado), db: Session = Depends(get_db)):
    return AgendamentoOut.de_modelo(AgendamentoService(db).buscar(usuario, agendamento_id))


@router.post(
    "",
    response_model=AgendamentoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Agendar horário (cliente) ou registrar encaixe (recepção)",
    description=(
        "RF10 e RF11. O cliente agenda para si. A recepção informa `cliente_id` ou `nome_cliente_avulso`. "
        "Com `usa_plano: true`, usa um corte do plano mensal (RN09, RN10, RN12)."
    ),
    responses={**PROTEGIDA, **E400, **E404, **E409},
)
def criar(dados: AgendamentoCriar, usuario: Usuario = Depends(usuario_logado), db: Session = Depends(get_db)):
    return AgendamentoOut.de_modelo(AgendamentoService(db).criar(usuario, dados))


@router.put(
    "/{agendamento_id}",
    response_model=AgendamentoOut,
    summary="Remarcar agendamento",
    description="RF12 e RN05: a qualquer momento antes do atendimento, sem custo.",
    responses={**PROTEGIDA, **E400, **E404, **E409},
)
def remarcar(agendamento_id: int, dados: AgendamentoRemarcar, usuario: Usuario = Depends(usuario_logado), db: Session = Depends(get_db)):
    return AgendamentoOut.de_modelo(AgendamentoService(db).remarcar(usuario, agendamento_id, dados))


@router.delete(
    "/{agendamento_id}",
    response_model=AgendamentoOut,
    summary="Cancelar agendamento",
    description="RF12 e RN05. O agendamento fica com status `cancelado` e o horário é liberado.",
    responses={**PROTEGIDA, **E400, **E404},
)
def cancelar(agendamento_id: int, usuario: Usuario = Depends(usuario_logado), db: Session = Depends(get_db)):
    return AgendamentoOut.de_modelo(AgendamentoService(db).cancelar(usuario, agendamento_id))


@router.patch(
    "/{agendamento_id}/chegada",
    response_model=AgendamentoOut,
    summary="Registrar chegada do cliente",
    description="RF13. Somente recepção e dono.",
    responses={**PROTEGIDA, **E400, **E404},
)
def registrar_chegada(agendamento_id: int, usuario: Usuario = Depends(equipe_recepcao), db: Session = Depends(get_db)):
    return AgendamentoOut.de_modelo(AgendamentoService(db).registrar_chegada(usuario, agendamento_id))


@router.patch(
    "/{agendamento_id}/concluir",
    response_model=AgendamentoOut,
    summary="Concluir atendimento",
    description="RF15. Se usou o plano, o corte é descontado do saldo do mês (RF19).",
    responses={**PROTEGIDA, **E400, **E404},
)
def concluir(agendamento_id: int, usuario: Usuario = Depends(usuario_logado), db: Session = Depends(get_db)):
    return AgendamentoOut.de_modelo(AgendamentoService(db).concluir(usuario, agendamento_id))
