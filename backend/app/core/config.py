"""Configurações da aplicação, lidas de variáveis de ambiente (arquivo .env).

Nada sensível fica escrito no código (RNF05): a senha do banco e a chave do JWT
vêm do ambiente. Os valores abaixo são apenas padrões para desenvolvimento.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> parents[3] = pasta raiz do projeto (navalha-pro/)
RAIZ_PROJETO = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore")

    app_nome: str = "Navalha Pro"

    # Sem DATABASE_URL, usa um SQLite local (útil para rodar rápido sem Docker).
    # No Docker Compose, a variável aponta para o PostgreSQL.
    database_url: str = "sqlite:///./navalha_pro.db"

    jwt_secret: str = "troque-esta-chave-no-arquivo-env"
    jwt_algoritmo: str = "HS256"
    jwt_expira_minutos: int = 60  # RNF02

    fuso_horario: str = "America/Sao_Paulo"  # RNF15

    frontend_dir: Path = RAIZ_PROJETO / "frontend"

    seed_dados_iniciais: bool = True
    seed_senha_padrao: str = "Navalha@123"


@lru_cache
def get_settings() -> Settings:
    return Settings()
