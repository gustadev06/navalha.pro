from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import apenas_cliente, apenas_dono, equipe_recepcao, usuario_logado
from app.api.routes.erros_doc import E401, E404, PROTEGIDA
from app.db.session import get_db
from app.models.usuario import Usuario
from app.schemas.plano import AssinaturaCriar, AssinaturaOut, PlanoAtualizar, PlanoOut
from app.services.plano_service import PlanoService

router = APIRouter(tags=["Plano mensal"])


@router.get("/plano", response_model=PlanoOut, summary="Ver o plano mensal", responses=E401)
def ver_plano(_: Usuario = Depends(usuario_logado), db: Session = Depends(get_db)):
    return PlanoService(db).obter_plano()


@router.put(
    "/plano",
    response_model=PlanoOut,
    summary="Alterar preço ou cortes do plano",
    description="RF17. Somente o dono (RN08, RN14).",
    responses=PROTEGIDA,
)
def alterar_plano(dados: PlanoAtualizar, _: Usuario = Depends(apenas_dono), db: Session = Depends(get_db)):
    return PlanoService(db).atualizar_plano(dados)


@router.post(
    "/assinaturas",
    response_model=AssinaturaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Ativar ou renovar o plano de um cliente",
    description="RF18. Se o cliente já tem plano vigente, o novo período começa no dia seguinte ao vencimento.",
    responses={**PROTEGIDA, **E404},
)
def ativar_plano(dados: AssinaturaCriar, _: Usuario = Depends(equipe_recepcao), db: Session = Depends(get_db)):
    return PlanoService(db).ativar_ou_renovar(dados.cliente_id)


@router.get("/assinaturas", response_model=list[AssinaturaOut], summary="Listar assinaturas", responses=PROTEGIDA)
def listar_assinaturas(_: Usuario = Depends(equipe_recepcao), db: Session = Depends(get_db)):
    return PlanoService(db).listar()


@router.get(
    "/assinaturas/minha",
    response_model=AssinaturaOut,
    summary="Meu plano e saldo de cortes",
    description="RF20. Mostra quantos cortes restam no mês e o vencimento.",
    responses={**PROTEGIDA, **E404},
)
def minha_assinatura(usuario: Usuario = Depends(apenas_cliente), db: Session = Depends(get_db)):
    return PlanoService(db).minha_assinatura(usuario)
