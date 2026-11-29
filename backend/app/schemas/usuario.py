from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.usuario import Perfil
from app.schemas.comum import Senha, Telefone


class UsuarioOut(BaseModel):
    """Dados públicos de um usuário. A senha nunca sai da API (RNF04)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: EmailStr
    telefone: str
    perfil: Perfil
    ativo: bool


class CadastroCliente(BaseModel):
    nome: str = Field(min_length=3, max_length=120, examples=["João da Silva"])
    email: EmailStr = Field(examples=["joao@email.com"])
    telefone: Telefone = Field(examples=["61999998888"])
    senha: Senha = Field(examples=["minhaSenha123"])


class FuncionarioCriar(BaseModel):
    nome: str = Field(min_length=3, max_length=120, examples=["Carlos Lima"])
    email: EmailStr = Field(examples=["carlos@navalhapro.com"])
    telefone: Telefone = Field(examples=["61988887777"])
    senha: Senha = Field(examples=["Senha@123"])
    perfil: Literal["barbeiro", "recepcionista"] = Field(examples=["barbeiro"])


class FuncionarioAtualizar(BaseModel):
    nome: str | None = Field(default=None, min_length=3, max_length=120)
    telefone: Telefone | None = None
    ativo: bool | None = None


class MeuPerfilAtualizar(BaseModel):
    nome: str | None = Field(default=None, min_length=3, max_length=120)
    telefone: Telefone | None = None
    senha_atual: str | None = Field(default=None, description="Obrigatória para trocar a senha.")
    nova_senha: Senha | None = None


class BarbeiroPublico(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
