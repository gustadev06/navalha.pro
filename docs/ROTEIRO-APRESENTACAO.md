# Roteiro de estudo e de apresentação — Navalha Pro

Guia para a equipe entender o código e apresentar o projeto com segurança.

---

## 1. Antes da apresentação (checklist)

- [ ] `docker compose up --build` funcionando no notebook da apresentação
- [ ] Abrir **antes** as abas: `http://localhost:8000/app` e `http://localhost:8000/docs`
- [ ] Rodar `docker compose run --rm api pytest` uma vez para confirmar os 22 testes
- [ ] Para começar com o banco limpo: `docker compose down -v` e depois `docker compose up`
- [ ] Ter o VS Code aberto em `backend/app/services/agendamento_service.py`

O Swagger e a tela de login funcionam **sem internet** (os arquivos estão no projeto).

---

## 2. Roteiro da demonstração (cerca de 7 minutos)

| Tempo | O que mostrar | O que falar |
|---|---|---|
| 0:00 | Slide/BRD: o problema | "A barbearia atende por ordem de chegada: o cliente não sabe quanto vai esperar e desiste. O plano mensal é controlado de cabeça." |
| 0:45 | Tela de login → **Cliente** | Agendar um corte com o Carlos, mostrar os horários livres e usar o plano. O saldo do plano muda na hora. |
| 2:00 | Tentar o mesmo horário de novo | Aparece o erro de conflito (RN03). "A regra está no serviço, não na tela." |
| 2:30 | Sair → **Recepção** | Agenda do dia: marcar "Chegou", fazer um **encaixe** de quem chegou sem horário. |
| 3:30 | Sair → **Dono** | Painel da semana: atendimentos por barbeiro, horários de pico, faturamento, planos. |
| 4:15 | **Swagger** (`/docs`) | Botão *Authorize*, chamar `GET /servicos`, mostrar uma rota com os exemplos de erro (400, 401, 403, 404, 409). |
| 5:15 | **VS Code**: `agendamento_service.py` | Mostrar a função `criar`: cada linha é uma regra do BRD (RN01, RN02, RN03, RN09). |
| 6:00 | Terminal: `pytest` | 22 testes passando. Contar que o teste da falta achou um bug real. |
| 6:40 | `docker-compose.yml` | "Dois containers: PostgreSQL e API. Um comando sobe tudo." |

---

## 3. Perguntas que o professor pode fazer (e como responder)

**Como funciona o login?**
O cliente manda e-mail e senha para `POST /auth/login`. O `AuthService` busca o usuário e compara a senha digitada com o **hash bcrypt** salvo no banco (`verificar_senha`). Se estiver certo, gera um **token JWT** assinado, válido por 60 minutos, com o id e o perfil do usuário. O frontend manda esse token no cabeçalho `Authorization: Bearer ...` em toda requisição. Arquivos: `core/security.py`, `services/auth_service.py`.

**Por que a senha não aparece no banco?**
Porque guardamos só o hash bcrypt. O hash é de mão única: dá para conferir uma senha, mas não dá para voltar do hash para a senha. Se o banco vazar, as senhas não vazam junto.

**Como vocês controlam o que cada perfil pode fazer?**
Pelas dependências do FastAPI em `api/deps.py`: `usuario_logado` lê o token (sem token → 401) e `exigir_perfis` barra quem não tem o perfil (→ 403). Ex.: as rotas de `/servicos` que alteram dados usam `Depends(apenas_dono)`. Além disso, o serviço filtra os dados: o cliente só vê os próprios agendamentos e o barbeiro só a própria agenda.

**O que é arquitetura em camadas? Por que usar?**
Cada camada tem uma responsabilidade: **rotas** recebem a requisição, **serviços** aplicam as regras, **repositórios** falam com o banco, **modelos** são as tabelas. Assim as regras de negócio ficam num lugar só, fáceis de testar, e trocar o banco ou a tela não mexe nelas.

**Como o sistema impede dois agendamentos no mesmo horário?**
`AgendamentoRepository.conflitos` procura agendamentos do mesmo barbeiro em que `inicio < novo_fim` **e** `fim > novo_inicio` — ou seja, um começa antes do outro terminar. Cancelados e faltas não contam, porque liberam o horário. Se achar algum, o serviço lança `Conflito` e a API responde **409**.

**Como funciona a falta (RN06)?**
Não tem tarefa rodando em segundo plano. Antes de qualquer consulta da agenda, o sistema chama `processar_faltas` (`services/faltas.py`), que marca como falta todo agendamento que ainda está "agendado" e começou há mais de 20 minutos. Isso também libera o horário para um encaixe.

**Como é calculado o saldo do plano?**
Não é um número guardado: é calculado na hora. Usados = cortes concluídos + faltas no período; reservados = cortes agendados que ainda não aconteceram; disponíveis = 5 − usados − reservados. Por isso, se o cliente cancela, o corte volta sozinho para o saldo. Arquivo: `services/plano_service.py`, função `resumo`.

**O que é ORM?**
É a ferramenta (SQLAlchemy) que liga as classes Python às tabelas do banco. A gente escreve `Agendamento(...)` e `select(Agendamento).where(...)`, e o SQLAlchemy gera o SQL. Também evita SQL injection, porque os valores vão como parâmetros.

**Como vocês trataram os erros?**
Os serviços lançam exceções próprias (`Conflito`, `NaoEncontrado`, `RegraDeNegocioViolada`...) e um tratador central em `core/exceptions.py` transforma cada uma na resposta HTTP certa, sempre no formato `{"erro": {"codigo", "mensagem"}}`. Dados inválidos viram 422 com a lista dos campos, em português. Erro inesperado vira 500 sem mostrar detalhes internos.

**Como os testes conseguem testar a falta de 20 minutos sem esperar?**
Toda regra pergunta a hora para `core/clock.py`. Nos testes, o relógio é "congelado" numa data fixa (`conftest.py`), e o teste avança o relógio com `relogio.ir_para(...)`. Cada teste também usa um banco novo em memória.

**Por que o `cliente_id` do agendamento pode ser nulo?**
Para o encaixe de quem chega sem cadastro: a recepção registra só o nome (`nome_cliente_avulso`).

**Por que Python e não C#?**
O enunciado permite outra linguagem. O FastAPI gera o Swagger automaticamente e valida os dados pelos tipos, o que ajudou a cumprir os requisitos de documentação e tratamento de erros.

**O que fariam a seguir?**
Lembrete automático por WhatsApp, pagamento online do plano, horários de trabalho diferentes por barbeiro e app para celular (BRD, "fora do escopo").

---

## 4. Mapa rápido dos arquivos

| Quero mostrar… | Arquivo |
|---|---|
| As regras do agendamento | `backend/app/services/agendamento_service.py` |
| As regras do plano | `backend/app/services/plano_service.py` |
| A falta automática | `backend/app/services/faltas.py` |
| Horário de funcionamento | `backend/app/core/funcionamento.py` |
| Login, hash e JWT | `backend/app/core/security.py` e `services/auth_service.py` |
| Permissões por perfil | `backend/app/api/deps.py` |
| Formato dos erros | `backend/app/core/exceptions.py` |
| Tabelas do banco | `backend/app/models/` |
| Testes | `backend/tests/` |
| Docker | `docker-compose.yml` e `Dockerfile` |

---

## 5. Publicar no GitHub (primeira vez)

```bash
cd navalha-pro
git init
git add .
git commit -m "Navalha Pro: API, frontend, testes, Docker e documentação"
git branch -M main
git remote add origin https://github.com/SEU-USUARIO/navalha-pro.git
git push -u origin main
```

Confira no GitHub que o arquivo `.env` **não** foi enviado (só o `.env.example`).
