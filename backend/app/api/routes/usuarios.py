from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import apenas_dono, equipe_recepcao, usuario_logado
from app.api.routes.erros_doc import E404, E409, PROTEGIDA
from app.db.session import get_db
from app.models.usuario import Perfil, Usuario
from app.schemas.usuario import BarbeiroPublico, FuncionarioAtualizar, FuncionarioCriar, UsuarioOut
from app.services.usuario_service import UsuarioService

router = APIRouter(tags=["Usuários"])


@router.get("/barbeiros", response_model=list[BarbeiroPublico], summary="Listar barbeiros ativos", description="RF07.")
def listar_barbeiros(_: Usuario = Depends(usuario_logado), db: Session = Depends(get_db)):
    return UsuarioService(db).listar_barbeiros_ativos()


@router.get(
    "/clientes",
    response_model=list[UsuarioOut],
    summary="Listar clientes",
    description="Para a recepção escolher o cliente de um encaixe ou ativar o plano.",
    responses=PROTEGIDA,
)
def listar_clientes(_: Usuario = Depends(equipe_recepcao), db: Session = Depends(get_db)):
    return UsuarioService(db).listar(perfil=Perfil.CLIENTE)


@router.post(
    "/funcionarios",
    response_model=UsuarioOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar barbeiro ou recepcionista",
    description="RF04. Somente o dono (RN14).",
    responses={**PROTEGIDA, **E409},
)
def criar_funcionario(dados: FuncionarioCriar, _: Usuario = Depends(apenas_dono), db: Session = Depends(get_db)):
    return UsuarioService(db).criar_funcionario(dados)


@router.get("/funcionarios", response_model=list[UsuarioOut], summary="Listar funcionários", responses=PROTEGIDA)
def listar_funcionarios(_: Usuario = Depends(apenas_dono), db: Session = Depends(get_db)):
    servico = UsuarioService(db)
    return servico.listar(perfil=Perfil.BARBEIRO) + servico.listar(perfil=Perfil.RECEPCIONISTA)


@router.get("/funcionarios/{usuario_id}", response_model=UsuarioOut, summary="Ver um funcionário", responses={**PROTEGIDA, **E404})
def ver_funcionario(usuario_id: int, _: Usuario = Depends(apenas_dono), db: Session = Depends(get_db)):
    return UsuarioService(db).buscar_funcionario(usuario_id)


@router.put("/funcionarios/{usuario_id}", response_model=UsuarioOut, summary="Editar um funcionário", responses={**PROTEGIDA, **E404})
def editar_funcionario(usuario_id: int, dados: FuncionarioAtualizar, _: Usuario = Depends(apenas_dono), db: Session = Depends(get_db)):
    return UsuarioService(db).atualizar_funcionario(usuario_id, dados)


@router.delete(
    "/funcionarios/{usuario_id}",
    response_model=UsuarioOut,
    summary="Desativar um funcionário",
    description="Exclusão lógica: o funcionário perde o acesso, mas o histórico de atendimentos é mantido.",
    responses={**PROTEGIDA, **E404},
)
def desativar_funcionario(usuario_id: int, _: Usuario = Depends(apenas_dono), db: Session = Depends(get_db)):
    return UsuarioService(db).desativar_funcionario(usuario_id)
