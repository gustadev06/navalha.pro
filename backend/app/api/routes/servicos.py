from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import apenas_dono, usuario_logado
from app.api.routes.erros_doc import E404, E409, PROTEGIDA
from app.db.session import get_db
from app.models.usuario import Perfil, Usuario
from app.schemas.servico import ServicoAtualizar, ServicoCriar, ServicoOut
from app.services.servico_service import ServicoService

router = APIRouter(prefix="/servicos", tags=["Serviços"])


@router.get(
    "",
    response_model=list[ServicoOut],
    summary="Listar serviços",
    description="RF07. `incluir_inativos` só tem efeito para o dono.",
)
def listar(incluir_inativos: bool = False, usuario: Usuario = Depends(usuario_logado), db: Session = Depends(get_db)):
    apenas_ativos = not (incluir_inativos and usuario.perfil == Perfil.DONO)
    return ServicoService(db).listar(apenas_ativos=apenas_ativos)


@router.get("/{servico_id}", response_model=ServicoOut, summary="Ver um serviço", responses=E404)
def ver(servico_id: int, _: Usuario = Depends(usuario_logado), db: Session = Depends(get_db)):
    return ServicoService(db).buscar(servico_id)


@router.post(
    "",
    response_model=ServicoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar serviço",
    description="RF06. Somente o dono (RN13).",
    responses={**PROTEGIDA, **E409},
)
def criar(dados: ServicoCriar, _: Usuario = Depends(apenas_dono), db: Session = Depends(get_db)):
    return ServicoService(db).criar(dados)


@router.put(
    "/{servico_id}",
    response_model=ServicoOut,
    summary="Editar serviço (preço, duração, ativo)",
    responses={**PROTEGIDA, **E404, **E409},
)
def editar(servico_id: int, dados: ServicoAtualizar, _: Usuario = Depends(apenas_dono), db: Session = Depends(get_db)):
    return ServicoService(db).atualizar(servico_id, dados)


@router.delete(
    "/{servico_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir serviço",
    description="Exclui o serviço. Se ele já tiver agendamentos, responde 409 e sugere desativar.",
    responses={**PROTEGIDA, **E404, **E409},
)
def excluir(servico_id: int, _: Usuario = Depends(apenas_dono), db: Session = Depends(get_db)):
    ServicoService(db).excluir(servico_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
