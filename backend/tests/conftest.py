"""Configuração dos testes.

- Cada teste roda com um banco SQLite novo, em memória, com os dados de demonstração.
- O relógio da aplicação é "congelado" em terça-feira, 01/12/2026, às 8h. Assim dá para
  testar atraso, falta e passado/futuro sem depender da hora real.
"""

import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SEED_DADOS_INICIAIS"] = "false"
os.environ["JWT_SECRET"] = "chave-usada-somente-nos-testes-automatizados"

from datetime import datetime  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core import clock  # noqa: E402
from app.db.session import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import popular_banco  # noqa: E402

AGORA_INICIAL = datetime(2026, 12, 1, 8, 0)  # terça-feira, antes de a barbearia abrir
SENHA = "Navalha@123"


class Relogio:
    def __init__(self, inicial: datetime):
        self.atual = inicial

    def ir_para(self, momento: datetime) -> None:
        self.atual = momento


@pytest.fixture
def relogio(monkeypatch) -> Relogio:
    relogio = Relogio(AGORA_INICIAL)
    monkeypatch.setattr(clock, "agora", lambda: relogio.atual)
    monkeypatch.setattr(clock, "hoje", lambda: relogio.atual.date())
    return relogio


@pytest.fixture
def sessao_factory():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    fabrica = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with fabrica() as sessao:
        popular_banco(sessao)
    yield fabrica
    engine.dispose()


@pytest.fixture
def db(sessao_factory):
    with sessao_factory() as sessao:
        yield sessao


@pytest.fixture
def client(sessao_factory, relogio) -> TestClient:
    def get_db_de_teste():
        with sessao_factory() as sessao:
            yield sessao

    app.dependency_overrides[get_db] = get_db_de_teste
    yield TestClient(app)
    app.dependency_overrides.clear()


def login(client: TestClient, email: str, senha: str = SENHA) -> dict:
    resposta = client.post("/auth/login", data={"username": email, "password": senha})
    assert resposta.status_code == 200, resposta.text
    return {"Authorization": f"Bearer {resposta.json()['access_token']}"}


@pytest.fixture
def cliente(client):
    return login(client, "cliente@navalhapro.com")


@pytest.fixture
def dono(client):
    return login(client, "dono@navalhapro.com")


@pytest.fixture
def recepcao(client):
    return login(client, "recepcao@navalhapro.com")


@pytest.fixture
def barbeiro(client):
    """Login do barbeiro Carlos Lima."""
    return login(client, "carlos@navalhapro.com")


@pytest.fixture
def ids(client, cliente) -> dict:
    """Ids úteis: barbeiros e serviços pelo nome, e o id do cliente de demonstração."""
    barbeiros = {b["nome"]: b["id"] for b in client.get("/barbeiros", headers=cliente).json()}
    servicos = {s["nome"]: s["id"] for s in client.get("/servicos", headers=cliente).json()}
    meu_id = client.get("/auth/me", headers=cliente).json()["id"]
    return {
        "carlos": barbeiros["Carlos Lima"],
        "diego": barbeiros["Diego Souza"],
        "corte": servicos["Corte simples"],
        "barba": servicos["Barba"],
        "cliente": meu_id,
    }


def agendar(client, headers, barbeiro_id, servico_id, inicio: str, **extra):
    corpo = {"barbeiro_id": barbeiro_id, "servico_id": servico_id, "inicio": inicio, **extra}
    return client.post("/agendamentos", json=corpo, headers=headers)
