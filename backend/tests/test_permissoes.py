"""Controle de acesso por perfil (RF03, RNF03, RN15, CA02)."""

from tests.conftest import agendar, login


def test_rota_protegida_sem_token_responde_401(client):
    resposta = client.get("/agendamentos")

    assert resposta.status_code == 401
    assert resposta.json()["erro"]["mensagem"] == "Faça login para acessar este recurso."


def test_cliente_nao_acessa_rota_do_dono(client, cliente):
    painel = client.get("/painel/semana", headers=cliente)
    novo_servico = client.post("/servicos", json={"nome": "Teste", "preco": 10}, headers=cliente)

    assert painel.status_code == 403
    assert novo_servico.status_code == 403
    assert painel.json()["erro"]["codigo"] == "sem_permissao"


def test_cliente_nao_ve_agendamento_de_outro_cliente(client, cliente, ids):
    client.post(
        "/auth/registrar", json={"nome": "Outra Pessoa", "email": "outra@email.com", "telefone": "61966665555", "senha": "segredo123"}
    )
    outro = login(client, "outra@email.com", "segredo123")
    agendamento = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-01T10:00:00").json()

    resposta = client.get(f"/agendamentos/{agendamento['id']}", headers=outro)

    assert resposta.status_code == 404
