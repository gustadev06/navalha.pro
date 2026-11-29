"""Dados iniciais: equipe de demonstração, catálogo de serviços (BRD, Tabela 1) e plano mensal.

Roda só quando o banco está vazio. Todos os usuários de demonstração usam a
senha definida em SEED_SENHA_PADRAO (padrão: Navalha@123).
"""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import gerar_hash_senha
from app.models.plano import Plano
from app.models.servico import Servico
from app.models.usuario import Perfil, Usuario
from app.repositories.usuario_repository import UsuarioRepository

EQUIPE = [
    ("Dono da Barbearia", "dono@navalhapro.com", "61990000001", Perfil.DONO),
    ("Recepção", "recepcao@navalhapro.com", "61990000002", Perfil.RECEPCIONISTA),
    ("Carlos Lima", "carlos@navalhapro.com", "61990000011", Perfil.BARBEIRO),
    ("Diego Souza", "diego@navalhapro.com", "61990000012", Perfil.BARBEIRO),
    ("Rafael Alves", "rafael@navalhapro.com", "61990000013", Perfil.BARBEIRO),
    ("Bruno Costa", "bruno@navalhapro.com", "61990000014", Perfil.BARBEIRO),
    ("Thiago Rocha", "thiago@navalhapro.com", "61990000015", Perfil.BARBEIRO),
    ("Lucas Mendes", "lucas@navalhapro.com", "61990000016", Perfil.BARBEIRO),
    ("Cliente Demonstração", "cliente@navalhapro.com", "61990000099", Perfil.CLIENTE),
]

# (nome, preço, coberto pelo plano) — RN10: o plano cobre só os cortes
CATALOGO = [
    ("Corte máquina", "25.00", True),
    ("Corte simples", "35.00", True),
    ("Degradê navalhado", "40.00", True),
    ("Barba", "35.00", False),
    ("Corte + barba", "65.00", False),
    ("Sobrancelha na pinça", "25.00", False),
    ("Sobrancelha na navalha", "15.00", False),
    ("Progressiva", "70.00", False),
    ("Hidratação", "30.00", False),
    ("Graxa", "30.00", False),
    ("Pezinho", "15.00", False),
    ("Penteado", "20.00", False),
    ("Tintura", "30.00", False),
    ("Pigmentação", "25.00", False),
    ("Relaxamento", "30.00", False),
]


def popular_banco(db: Session) -> bool:
    """Cria os dados iniciais se o banco estiver vazio. Devolve True se criou."""
    if UsuarioRepository(db).existe_algum():
        return False
    senha_hash = gerar_hash_senha(get_settings().seed_senha_padrao)
    db.add_all(
        Usuario(nome=nome, email=email, telefone=telefone, senha_hash=senha_hash, perfil=perfil) for nome, email, telefone, perfil in EQUIPE
    )
    db.add_all(Servico(nome=nome, preco=Decimal(preco), duracao_min=40, coberto_pelo_plano=plano) for nome, preco, plano in CATALOGO)
    db.add(Plano(nome="Plano Mensal", preco=Decimal("160.00"), cortes_por_mes=5, duracao_dias=30))
    db.commit()
    return True
