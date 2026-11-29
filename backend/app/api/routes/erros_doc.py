"""Exemplos de respostas de erro que aparecem no Swagger (RNF12)."""


def _erro(descricao: str, codigo: str, mensagem: str) -> dict:
    return {
        "description": descricao,
        "content": {"application/json": {"example": {"erro": {"codigo": codigo, "mensagem": mensagem}}}},
    }


E400 = {400: _erro("Regra de negócio violada", "regra_de_negocio", "Escolha um horário no futuro.")}
E401 = {401: _erro("Não autenticado", "nao_autenticado", "Faça login para acessar este recurso.")}
E403 = {403: _erro("Sem permissão para o perfil", "sem_permissao", "Seu perfil não tem permissão para esta ação.")}
E404 = {404: _erro("Não encontrado", "nao_encontrado", "Agendamento não encontrado.")}
E409 = {409: _erro("Conflito", "conflito", "O barbeiro já tem um atendimento nesse horário. Escolha outro horário.")}

PROTEGIDA = {**E401, **E403}
