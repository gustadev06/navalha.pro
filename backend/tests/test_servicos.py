"""CRUD de serviços pelo dono (RF06, RN13)."""

from tests.conftest import agendar


def test_crud_completo_de_servico(client, dono):
    criado = client.post("/servicos", json={"nome": "Luzes", "preco": 80, "duracao_min": 60}, headers=dono)
    assert criado.status_code == 201
    servico_id = criado.json()["id"]

    lido = client.get(f"/servicos/{servico_id}", headers=dono)
    assert lido.json()["nome"] == "Luzes"

    alterado = client.put(f"/servicos/{servico_id}", json={"preco": 90.5}, headers=dono)
    assert alterado.status_code == 200
    assert alterado.json()["preco"] == "90.50"

    excluido = client.delete(f"/servicos/{servico_id}", headers=dono)
    assert excluido.status_code == 204
    assert client.get(f"/servicos/{servico_id}", headers=dono).status_code == 404


def test_servico_com_agendamentos_nao_pode_ser_excluido(client, dono, cliente, ids):
    agendar(client, cliente, ids["carlos"], ids["barba"], "2026-12-01T10:00:00")

    resposta = client.delete(f"/servicos/{ids['barba']}", headers=dono)

    assert resposta.status_code == 409
    assert "Desative-o" in resposta.json()["erro"]["mensagem"]
