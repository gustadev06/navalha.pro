"""Agenda: horários livres, conflito, funcionamento, cancelamento, falta e encaixe."""

from datetime import datetime

from tests.conftest import agendar


def test_horarios_livres_nao_mostram_horario_ocupado(client, cliente, ids):
    agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-01T10:00:00")

    resposta = client.get(
        "/agendamentos/horarios-livres",
        params={"barbeiro_id": ids["carlos"], "servico_id": ids["corte"], "data": "2026-12-01"},
        headers=cliente,
    )

    horarios = resposta.json()["horarios"]
    assert horarios[0] == "09:00"
    assert horarios[-1] == "20:20"  # último horário em que 40 minutos cabem antes das 21h
    for ocupado in ("09:40", "10:00", "10:20"):  # todos se sobrepõem ao corte das 10:00 às 10:40
        assert ocupado not in horarios
    assert "10:40" in horarios


def test_agendar_horario_ocupado_do_mesmo_barbeiro_responde_409(client, cliente, ids):
    primeiro = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-01T14:00:00")
    choque = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-01T14:20:00")
    outro_barbeiro = agendar(client, cliente, ids["diego"], ids["corte"], "2026-12-01T14:20:00")

    assert primeiro.status_code == 201
    assert primeiro.json()["fim"] == "2026-12-01T14:40:00"
    assert choque.status_code == 409
    assert outro_barbeiro.status_code == 201


def test_agendar_fora_do_horario_de_funcionamento_responde_400(client, cliente, ids):
    domingo_tarde = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-06T14:00:00")
    sabado_noite = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-05T20:40:00")
    domingo_manha = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-06T13:20:00")

    assert domingo_tarde.status_code == 400
    assert sabado_noite.status_code == 400  # terminaria às 21:20
    assert domingo_manha.status_code == 201  # termina exatamente às 14h


def test_cliente_cancela_antes_do_horario_mas_nao_depois(client, cliente, ids, relogio):
    a = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-01T10:00:00").json()
    b = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-01T11:00:00").json()

    cancelado = client.delete(f"/agendamentos/{a['id']}", headers=cliente)
    reagendado = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-01T10:00:00")
    relogio.ir_para(datetime(2026, 12, 1, 11, 5))  # o atendimento das 11h já começou
    tarde_demais = client.delete(f"/agendamentos/{b['id']}", headers=cliente)

    assert cancelado.status_code == 200
    assert cancelado.json()["status"] == "cancelado"
    assert reagendado.status_code == 201  # o horário cancelado voltou a ficar livre
    assert tarde_demais.status_code == 400


def test_sem_chegada_apos_20_minutos_vira_falta_e_libera_o_horario(client, cliente, recepcao, ids, relogio):
    ag = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-01T14:00:00").json()

    relogio.ir_para(datetime(2026, 12, 1, 14, 20))
    dentro_da_tolerancia = client.get(f"/agendamentos/{ag['id']}", headers=cliente).json()["status"]
    relogio.ir_para(datetime(2026, 12, 1, 14, 21))
    depois_da_tolerancia = client.get(f"/agendamentos/{ag['id']}", headers=cliente).json()["status"]
    encaixe = agendar(client, recepcao, ids["carlos"], ids["corte"], "2026-12-01T14:21:00", nome_cliente_avulso="João")

    assert dentro_da_tolerancia == "agendado"
    assert depois_da_tolerancia == "falta"
    assert encaixe.status_code == 201


def test_encaixe_da_recepcao_so_em_horario_livre(client, cliente, recepcao, ids, relogio):
    agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-01T15:00:00")
    relogio.ir_para(datetime(2026, 12, 1, 14, 50))

    no_horario_ocupado = agendar(client, recepcao, ids["carlos"], ids["barba"], "2026-12-01T14:50:00", nome_cliente_avulso="Pedro")
    em_horario_livre = agendar(client, recepcao, ids["diego"], ids["barba"], "2026-12-01T14:50:00", nome_cliente_avulso="Pedro")
    sem_cliente = agendar(client, recepcao, ids["diego"], ids["barba"], "2026-12-01T16:00:00")

    assert no_horario_ocupado.status_code == 409
    assert em_horario_livre.status_code == 201
    assert em_horario_livre.json()["origem"] == "encaixe"
    assert em_horario_livre.json()["cliente_nome"] == "Pedro"
    assert sem_cliente.status_code == 400


def test_barbeiro_ve_so_a_propria_agenda_e_conclui_o_atendimento(client, cliente, barbeiro, ids, relogio):
    meu = agendar(client, cliente, ids["carlos"], ids["corte"], "2026-12-01T10:00:00").json()
    agendar(client, cliente, ids["diego"], ids["corte"], "2026-12-01T11:00:00")

    agenda = client.get("/agendamentos", params={"data": "2026-12-01"}, headers=barbeiro).json()
    relogio.ir_para(datetime(2026, 12, 1, 10, 15))  # dentro da tolerância
    concluido = client.patch(f"/agendamentos/{meu['id']}/concluir", headers=barbeiro)

    assert [a["barbeiro_nome"] for a in agenda] == ["Carlos Lima"]
    assert concluido.json()["status"] == "concluido"
