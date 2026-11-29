"""Formato padronizado das respostas de erro (RNF13)."""


def test_dados_invalidos_respondem_422_com_os_campos_em_portugues(client):
    resposta = client.post("/auth/registrar", json={"nome": "Al", "email": "sem-arroba", "telefone": "123", "senha": "123"})

    assert resposta.status_code == 422
    erro = resposta.json()["erro"]
    assert erro["codigo"] == "dados_invalidos"
    problemas = {d["campo"]: d["problema"] for d in erro["detalhes"]}
    assert problemas == {
        "nome": "Deve ter pelo menos 3 caracteres.",
        "email": "E-mail inválido.",
        "telefone": "Informe o telefone com DDD (10 ou 11 dígitos).",
        "senha": "A senha deve ter pelo menos 6 caracteres.",
    }


def test_recurso_inexistente_responde_404_no_mesmo_formato(client, cliente):
    resposta = client.get("/agendamentos/9999", headers=cliente)

    assert resposta.status_code == 404
    assert resposta.json() == {"erro": {"codigo": "nao_encontrado", "mensagem": "Agendamento não encontrado."}}
