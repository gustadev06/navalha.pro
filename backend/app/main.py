"""Ponto de entrada da API do Navalha Pro."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401  (registra as tabelas no Base)
from app.api.routes import agendamentos, auth, painel, planos, servicos, usuarios
from app.core.config import get_settings
from app.core.exceptions import registrar_handlers
from app.db.session import Base, SessionLocal, engine
from app.seed import popular_banco

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("navalha_pro")

STATIC_DIR = Path(__file__).parent / "static"

DESCRICAO = """
API do **Navalha Pro**, sistema de agendamento para barbearias.

**Como testar aqui no Swagger**
1. Clique em **Authorize** e entre com um usuário de demonstração
   (ex.: `cliente@navalhapro.com` / `Navalha@123`; também há `dono@`, `recepcao@` e `carlos@navalhapro.com`).
2. Consulte `/servicos` e `/barbeiros`, veja os horários em `/agendamentos/horarios-livres` e agende em `POST /agendamentos`.

**Erros** seguem sempre o formato `{"erro": {"codigo": "...", "mensagem": "..."}}`:
400 regra de negócio · 401 não autenticado · 403 sem permissão · 404 não encontrado · 409 conflito · 422 dados inválidos.
"""

TAGS = [
    {"name": "Autenticação", "description": "Cadastro de cliente, login (JWT) e dados do usuário logado."},
    {"name": "Usuários", "description": "Barbeiros, clientes e funcionários (CRUD do dono)."},
    {"name": "Serviços", "description": "Catálogo de serviços e preços (CRUD do dono)."},
    {"name": "Agendamentos", "description": "Horários livres, agendamento, encaixe, remarcação, cancelamento, chegada e conclusão."},
    {"name": "Plano mensal", "description": "Configuração do plano e assinaturas dos clientes."},
    {"name": "Painel do dono", "description": "Métricas semanais e faltas por cliente."},
    {"name": "Sistema", "description": "Verificação de saúde da API."},
]


EXEMPLO_422 = {
    "description": "Dados inválidos",
    "content": {
        "application/json": {
            "example": {
                "erro": {
                    "codigo": "dados_invalidos",
                    "mensagem": "Os dados enviados são inválidos. Confira os campos.",
                    "detalhes": [{"campo": "email", "problema": "E-mail inválido."}],
                }
            }
        }
    },
}


def _openapi_padronizado(app: FastAPI) -> dict:
    """Mostra no Swagger o erro 422 no mesmo formato que a API realmente devolve."""
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(title=app.title, version=app.version, description=app.description, routes=app.routes, tags=app.openapi_tags)
    for operacoes in schema["paths"].values():
        for operacao in operacoes.values():
            if "422" in operacao.get("responses", {}):
                operacao["responses"]["422"] = EXEMPLO_422
    for nome in ("HTTPValidationError", "ValidationError"):
        schema.get("components", {}).get("schemas", {}).pop(nome, None)
    app.openapi_schema = schema
    return schema


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    if get_settings().seed_dados_iniciais:
        with SessionLocal() as db:
            if popular_banco(db):
                logger.info("Banco vazio: dados de demonstração criados.")
    yield


def criar_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Navalha Pro API",
        version="1.0.0",
        description=DESCRICAO,
        openapi_tags=TAGS,
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    registrar_handlers(app)

    for modulo in (auth, usuarios, servicos, agendamentos, planos, painel):
        app.include_router(modulo.router)
    app.openapi = lambda: _openapi_padronizado(app)

    # Swagger servido com arquivos locais: a documentação funciona mesmo sem internet.
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/docs", include_in_schema=False)
    def documentacao():
        return get_swagger_ui_html(
            openapi_url=app.openapi_url,
            title="Navalha Pro API · Swagger",
            swagger_js_url="/static/swagger/swagger-ui-bundle.js",
            swagger_css_url="/static/swagger/swagger-ui.css",
            swagger_favicon_url="/static/swagger/favicon-32x32.png",
            swagger_ui_parameters={"persistAuthorization": True, "docExpansion": "list", "defaultModelsExpandDepth": 0},
        )

    @app.get("/saude", tags=["Sistema"], summary="Verificar se a API está no ar")
    def saude():
        return {"status": "ok", "app": settings.app_nome}

    if settings.frontend_dir.is_dir():
        app.mount("/app", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")

        @app.get("/", include_in_schema=False)
        def inicio():
            return RedirectResponse(url="/app/")

    return app


app = criar_app()
