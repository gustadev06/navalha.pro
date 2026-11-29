from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import usuario_logado
from app.api.routes.erros_doc import E401, E409
from app.db.session import get_db
from app.models.usuario import Usuario
from app.schemas.auth import Token
from app.schemas.usuario import CadastroCliente, MeuPerfilAtualizar, UsuarioOut
from app.services.auth_service import AuthService
from app.services.usuario_service import UsuarioService

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post(
    "/registrar",
    response_model=UsuarioOut,
    status_code=status.HTTP_201_CREATED,
    summary="Criar conta de cliente",
    description="RF01. Cria a conta do cliente. A senha é guardada com hash bcrypt (RNF01).",
    responses=E409,
)
def registrar(dados: CadastroCliente, db: Session = Depends(get_db)):
    return AuthService(db).registrar_cliente(dados)


@router.post(
    "/login",
    response_model=Token,
    summary="Fazer login",
    description=(
        "RF02. Envie **username** (o e-mail) e **password** como formulário. "
        "Devolve o token JWT, válido por 60 minutos (RNF02). "
        "No Swagger, use o botão **Authorize** com o mesmo e-mail e senha."
    ),
    responses=E401,
)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    return AuthService(db).autenticar(form.username, form.password)


@router.get("/me", response_model=UsuarioOut, summary="Ver meus dados", responses=E401)
def meus_dados(usuario: Usuario = Depends(usuario_logado)):
    return usuario


@router.put(
    "/me",
    response_model=UsuarioOut,
    summary="Editar meus dados ou trocar a senha",
    description="RF05. Para trocar a senha, informe `senha_atual` e `nova_senha`.",
    responses=E401,
)
def atualizar_meus_dados(dados: MeuPerfilAtualizar, usuario: Usuario = Depends(usuario_logado), db: Session = Depends(get_db)):
    return UsuarioService(db).atualizar_meu_perfil(usuario, dados)
