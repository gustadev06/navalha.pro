"""Tratamento de erros padronizado (RNF13).

Toda resposta de erro da API tem o mesmo formato:

    {"erro": {"codigo": "conflito", "mensagem": "Texto claro para o usuário", "detalhes": ...}}

Os serviços lançam as exceções abaixo, e os handlers registrados no app as
transformam na resposta HTTP certa. Erros inesperados viram 500 sem expor
detalhes internos.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("navalha_pro")


class ErroDaAplicacao(Exception):
    """Base de todos os erros conhecidos da aplicação."""

    status_code = 400
    codigo = "requisicao_invalida"

    def __init__(self, mensagem: str, detalhes: dict | list | None = None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.detalhes = detalhes


class RegraDeNegocioViolada(ErroDaAplicacao):
    status_code = 400
    codigo = "regra_de_negocio"


class NaoAutenticado(ErroDaAplicacao):
    status_code = 401
    codigo = "nao_autenticado"


class SemPermissao(ErroDaAplicacao):
    status_code = 403
    codigo = "sem_permissao"


class NaoEncontrado(ErroDaAplicacao):
    status_code = 404
    codigo = "nao_encontrado"


class Conflito(ErroDaAplicacao):
    status_code = 409
    codigo = "conflito"


def _traduzir(erro: dict) -> str:
    """Mensagens de validação do Pydantic em português."""
    tipo, ctx, msg = erro.get("type", ""), erro.get("ctx") or {}, erro.get("msg", "")
    if tipo == "missing":
        return "Campo obrigatório."
    if tipo == "string_too_short":
        return f"Deve ter pelo menos {ctx.get('min_length')} caracteres."
    if tipo == "string_too_long":
        return f"Deve ter no máximo {ctx.get('max_length')} caracteres."
    if tipo in ("int_parsing", "int_type"):
        return "Deve ser um número inteiro."
    if tipo in ("decimal_parsing", "float_parsing", "decimal_type"):
        return "Deve ser um número."
    if tipo in ("greater_than", "greater_than_equal", "less_than", "less_than_equal"):
        sinal = {"greater_than": "maior que", "greater_than_equal": "no mínimo", "less_than": "menor que", "less_than_equal": "no máximo"}[
            tipo
        ]
        limite = next(iter(ctx.values()), "")
        return f"Deve ser {sinal} {limite}."
    if tipo.startswith("datetime") or tipo.startswith("date"):
        return "Data inválida. Use o formato AAAA-MM-DD (com hora: AAAA-MM-DDTHH:MM:SS)."
    if tipo == "bool_parsing":
        return "Deve ser true ou false."
    if tipo == "literal_error":
        return f"Valor inválido. Use: {ctx.get('expected')}."
    if tipo == "value_error" and "email" in msg.lower():
        return "E-mail inválido."
    if tipo == "value_error":
        return msg.removeprefix("Value error, ")
    if tipo.startswith("decimal_"):
        return "Use no máximo 2 casas decimais."
    return msg


def _resposta(status_code: int, codigo: str, mensagem: str, detalhes=None, headers=None) -> JSONResponse:
    corpo = {"erro": {"codigo": codigo, "mensagem": mensagem}}
    if detalhes is not None:
        corpo["erro"]["detalhes"] = detalhes
    return JSONResponse(status_code=status_code, content=corpo, headers=headers)


def registrar_handlers(app: FastAPI) -> None:
    @app.exception_handler(ErroDaAplicacao)
    async def erro_da_aplicacao(_: Request, exc: ErroDaAplicacao):
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return _resposta(exc.status_code, exc.codigo, exc.mensagem, exc.detalhes, headers)

    @app.exception_handler(RequestValidationError)
    async def dados_invalidos(_: Request, exc: RequestValidationError):
        detalhes = [
            {"campo": ".".join(str(parte) for parte in erro["loc"] if parte != "body"), "problema": _traduzir(erro)}
            for erro in exc.errors()
        ]
        return _resposta(422, "dados_invalidos", "Os dados enviados são inválidos. Confira os campos.", detalhes)

    @app.exception_handler(StarletteHTTPException)
    async def erro_http(_: Request, exc: StarletteHTTPException):
        mensagens = {404: "Recurso não encontrado.", 405: "Método não permitido para este endereço."}
        if exc.status_code in mensagens or not isinstance(exc.detail, str):
            mensagem = mensagens.get(exc.status_code, str(exc.detail))
        else:
            mensagem = exc.detail
        return _resposta(exc.status_code, f"http_{exc.status_code}", mensagem, headers=getattr(exc, "headers", None))

    @app.exception_handler(Exception)
    async def erro_inesperado(_: Request, exc: Exception):
        logger.exception("Erro inesperado", exc_info=exc)
        return _resposta(500, "erro_interno", "Ocorreu um erro inesperado. Tente novamente em instantes.")
