"""Plano mensal: saldo de cortes, plano vencido e serviços cobertos (RN08 a RN12, CA09, CA10)."""

from datetime import datetime

from tests.conftest import agendar


def ativar_plano(client, recepcao, cliente_id):
    resposta = client.post("/assinaturas", json={"cliente_id": cliente_id}, headers=recepcao)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def test_corte_concluido_e_falta_descontam_do_saldo_do_plano(client, cliente, recepcao, barbeiro, ids, relogio):
    plano = ativar_plano(client, recepcao, ids["cliente"])
    assert (plano["inicio"], plano["vencimento"], plano["cortes_disponiveis"]) == ("2026-12-01", "2026-12-30", 5)

    a = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-01T10:00:00", usa_plano=True).json()
    agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-02T10:00:00", usa_plano=True)
    assert a["preco"] == "0.00"

    relogio.ir_para(datetime(2026, 12, 1, 10, 5))
    client.patch(f"/agendamentos/{a['id']}/chegada", headers=recepcao)  # cliente chegou
    relogio.ir_para(datetime(2026, 12, 1, 10, 40))
    assert client.patch(f"/agendamentos/{a['id']}/concluir", headers=barbeiro).json()["status"] == "concluido"
    relogio.ir_para(datetime(2026, 12, 2, 10, 25))  # passou da tolerância: falta

    saldo = client.get("/assinaturas/minha", headers=cliente).json()
    assert saldo["cortes_usados"] == 2  # 1 concluído + 1 falta (RN11)
    assert saldo["cortes_reservados"] == 0
    assert saldo["cortes_disponiveis"] == 3


def test_sem_cortes_disponiveis_o_agendamento_pelo_plano_e_recusado(client, cliente, recepcao, dono, ids):
    client.put("/plano", json={"cortes_por_mes": 2}, headers=dono)
    ativar_plano(client, recepcao, ids["cliente"])
    agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-03T10:00:00", usa_plano=True)
    agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-04T10:00:00", usa_plano=True)

    terceiro = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-05T10:00:00", usa_plano=True)
    pago_a_parte = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-05T10:00:00")

    assert terceiro.status_code == 400
    assert terceiro.json()["erro"]["mensagem"] == "Os cortes do plano deste mês já foram usados."
    assert pago_a_parte.status_code == 201
    assert pago_a_parte.json()["preco"] == "35.00"


def test_plano_vencido_nao_pode_ser_usado(client, cliente, recepcao, ids):
    ativar_plano(client, recepcao, ids["cliente"])  # vale de 01/12 a 30/12

    depois_do_vencimento = agendar(client, cliente, ids["carlos"], ids["corte"], "2027-01-04T10:00:00", usa_plano=True)

    assert depois_do_vencimento.status_code == 400
    assert "não tem plano mensal válido" in depois_do_vencimento.json()["erro"]["mensagem"]


def test_plano_cobre_apenas_cortes(client, cliente, recepcao, ids):
    ativar_plano(client, recepcao, ids["cliente"])

    barba_pelo_plano = agendar(client, cliente, ids["carlos"], ids["barba"], "2026-12-03T10:00:00", usa_plano=True)

    assert barba_pelo_plano.status_code == 400
    assert "cobre apenas cortes" in barba_pelo_plano.json()["erro"]["mensagem"]
