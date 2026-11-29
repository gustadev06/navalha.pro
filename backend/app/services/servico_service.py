from sqlalchemy.orm import Session

from app.core.exceptions import Conflito, NaoEncontrado
from app.models.servico import Servico
from app.repositories.servico_repository import ServicoRepository
from app.schemas.servico import ServicoAtualizar, ServicoCriar


class ServicoService:
    """Catálogo de serviços e preços, gerenciado só pelo dono (RF06, RN13)."""

    def __init__(self, db: Session):
        self.servicos = ServicoRepository(db)

    def listar(self, apenas_ativos: bool = True) -> list[Servico]:
        return self.servicos.listar(apenas_ativos=apenas_ativos)

    def buscar(self, servico_id: int) -> Servico:
        servico = self.servicos.buscar_por_id(servico_id)
        if not servico:
            raise NaoEncontrado("Serviço não encontrado.")
        return servico

    def criar(self, dados: ServicoCriar) -> Servico:
        if self.servicos.buscar_por_nome(dados.nome):
            raise Conflito("Já existe um serviço com este nome.")
        return self.servicos.salvar(Servico(**dados.model_dump()))

    def atualizar(self, servico_id: int, dados: ServicoAtualizar) -> Servico:
        servico = self.buscar(servico_id)
        alteracoes = dados.model_dump(exclude_unset=True)
        if "nome" in alteracoes:
            existente = self.servicos.buscar_por_nome(alteracoes["nome"])
            if existente and existente.id != servico.id:
                raise Conflito("Já existe um serviço com este nome.")
        for campo, valor in alteracoes.items():
            setattr(servico, campo, valor)
        return self.servicos.salvar(servico)

    def excluir(self, servico_id: int) -> None:
        servico = self.buscar(servico_id)
        if self.servicos.possui_agendamentos(servico.id):
            raise Conflito(
                "Este serviço já tem agendamentos e não pode ser excluído. Desative-o em vez de excluir.",
                {"sugestao": f'PUT /servicos/{servico.id} com {{"ativo": false}}'},
            )
        self.servicos.excluir(servico)
