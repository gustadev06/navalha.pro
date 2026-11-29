"""Login e cadastro (RF01, RF02, RNF01, CA01, CA03)."""

from app.models.usuario import Usuario


def test_login_com_dados_corretos_devolve_token(client):
    resposta = client.post("/auth/login", data={"username": "cliente@navalhapro.com", "password": "Navalha@123"})

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["token_type"] == "bearer"
    assert corpo["access_token"].count(".") == 2  # formato JWT: cabeçalho.dados.assinatura
    assert corpo["usuario"]["perfil"] == "cliente"
    assert "senha" not in str(corpo["usuario"]).lower()


def test_login_com_senha_errada_responde_401_sem_revelar_se_o_email_existe(client):
    senha_errada = client.post("/auth/login", data={"username": "cliente@navalhapro.com", "password": "errada123"})
    email_inexistente = client.post("/auth/login", data={"username": "ninguem@email.com", "password": "errada123"})

    assert senha_errada.status_code == 401
    assert email_inexistente.status_code == 401
    assert senha_errada.json() == email_inexistente.json()


def test_senha_e_salva_com_hash_e_nunca_em_texto(client, db):
    resposta = client.post(
        "/auth/registrar",
        json={"nome": "Maria Souza", "email": "maria@email.com", "telefone": "(61) 98888-7777", "senha": "segredo123"},
    )

    assert resposta.status_code == 201
    usuario = db.query(Usuario).filter_by(email="maria@email.com").one()
    assert usuario.senha_hash != "segredo123"
    assert usuario.senha_hash.startswith("$2b$")  # hash bcrypt
    assert usuario.telefone == "61988887777"


def test_cadastro_com_email_repetido_responde_409(client):
    dados = {"nome": "Outro Cliente", "email": "cliente@navalhapro.com", "telefone": "61977776666", "senha": "segredo123"}

    resposta = client.post("/auth/registrar", json=dados)

    assert resposta.status_code == 409
    assert resposta.json()["erro"]["codigo"] == "conflito"
