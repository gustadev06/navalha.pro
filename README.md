# Navalha Pro

Sistema web de agendamento para barbearias. O cliente agenda online, a recepção encaixa quem chega sem horário, o barbeiro acompanha a própria agenda e o dono controla o plano mensal e vê as métricas da semana.

Projeto Final da disciplina **Desenvolvimento de Sistemas** (CEUB), Prof. Daniel Lim-Apo.
Equipe: **Gustavo Guimarães Cardoso Pereira** e **Gabriel Dantas**.

| | |
|---|---|
| Sistema (tela de login) | http://localhost:8000/app |
| Documentação da API (Swagger) | http://localhost:8000/docs |

---

## Tecnologias

| Camada | Tecnologia |
|---|---|
| Backend / API REST | Python 3.12 + FastAPI |
| Banco de dados | PostgreSQL 16 em container Docker |
| ORM | SQLAlchemy 2 |
| Autenticação | JWT (PyJWT) + senhas com hash bcrypt |
| Validação | Pydantic 2 |
| Testes | pytest + TestClient do FastAPI (22 testes) |
| Frontend | Vue.js 3 (sem build, servido pela própria API) |
| Documentação | Swagger / OpenAPI (servido localmente, funciona sem internet) |

## Como rodar (com Docker)

Pré-requisitos: **Docker Desktop** e **Git**.

```bash
git clone <url-do-repositorio>
cd navalha-pro

# 1. Crie o arquivo de configuração a partir do exemplo
cp .env.example .env              # Linux/Mac
Copy-Item .env.example .env       # Windows (PowerShell)

# 2. Suba o banco e a API
docker compose up --build
```

Quando aparecer `Application startup complete`, abra **http://localhost:8000/app**.

No primeiro start, com o banco vazio, o sistema cria automaticamente os dados de demonstração: equipe, os 15 serviços da tabela de preços e o plano mensal.

### Contas de demonstração

Todas com a senha **`Navalha@123`** (pode ser trocada em `SEED_SENHA_PADRAO` no `.env`).

| Perfil | E-mail |
|---|---|
| Dono | `dono@navalhapro.com` |
| Recepção | `recepcao@navalhapro.com` |
| Barbeiro | `carlos@navalhapro.com` (também `diego@`, `rafael@`, `bruno@`, `thiago@`, `lucas@`) |
| Cliente | `cliente@navalhapro.com` (ou crie uma conta na tela de login) |

### Comandos úteis

```bash
docker compose up --build -d     # sobe em segundo plano
docker compose ps                # mostra os containers rodando
docker compose logs -f api       # acompanha o log da API
docker compose down              # para tudo (os dados continuam no volume)
docker compose down -v           # para tudo e APAGA o banco
```

O PostgreSQL fica acessível no seu PC na porta **5433** (usuário e senha do `.env`), caso queira abrir o banco no DBeaver ou pgAdmin.

## Testes automatizados

```bash
# Com Docker (não precisa instalar Python)
docker compose run --rm api pytest

# Sem Docker
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
pytest
```

Os testes usam um banco SQLite em memória e um relógio "congelado" em 01/12/2026, para testar atrasos e faltas sem esperar o tempo passar.

| Arquivo | O que testa |
|---|---|
| `test_auth.py` | login com token JWT, senha errada (401), senha salva com hash bcrypt, e-mail repetido (409) |
| `test_permissoes.py` | rota sem token (401), cliente em rota do dono (403), cliente não vê agendamento de outro |
| `test_servicos.py` | CRUD completo de serviço e bloqueio de exclusão de serviço com agendamentos |
| `test_agendamentos.py` | horários livres, conflito de horário (409), horário de funcionamento, cancelamento, falta após 20 min, encaixe, agenda do barbeiro |
| `test_plano.py` | saldo de cortes, plano sem cortes, plano vencido e serviço não coberto pelo plano |
| `test_erros.py` | formato padronizado dos erros 422 e 404 |

## Rodar sem Docker (desenvolvimento rápido)

Sem a variável `DATABASE_URL`, a API usa um SQLite local (`backend/navalha_pro.db`):

```bash
cd backend
.venv\Scripts\activate
uvicorn app.main:app --reload
```

## Arquitetura

O backend é organizado em camadas. Cada camada tem uma responsabilidade e só conversa com a camada de baixo:

```
Requisição HTTP
   │
   ▼
api/routes/      Rotas: recebem a requisição, checam o login/perfil e chamam o serviço
   │
   ▼
services/        Regras de negócio do BRD (RN01 a RN15)
   │
   ▼
repositories/    Acesso ao banco (consultas e gravações via SQLAlchemy)
   │
   ▼
models/          Tabelas do banco (ORM)  ──►  PostgreSQL (Docker)
```

```
navalha-pro/
├── backend/
│   ├── app/
│   │   ├── api/            deps.py (login e perfis) + routes/ (endpoints)
│   │   ├── core/           config, segurança (JWT, bcrypt), erros, relógio, horário de funcionamento
│   │   ├── db/             conexão com o banco
│   │   ├── models/         Usuario, Servico, Agendamento, Plano, Assinatura
│   │   ├── repositories/   acesso a dados
│   │   ├── schemas/        formato do JSON de entrada e saída (Pydantic)
│   │   ├── services/       regras de negócio
│   │   ├── static/swagger/ arquivos do Swagger (offline)
│   │   ├── main.py         criação do app, rotas, Swagger e frontend
│   │   └── seed.py         dados de demonstração
│   ├── tests/              testes automatizados (pytest)
│   └── requirements.txt
├── frontend/               tela de login e telas por perfil (Vue.js)
├── docs/                   BRD, ERS, diagramas, documento de evidências e prints
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## Principais endpoints

| Método | Rota | Quem usa | Descrição |
|---|---|---|---|
| POST | `/auth/registrar` | público | Criar conta de cliente |
| POST | `/auth/login` | público | Login (devolve token JWT) |
| GET/PUT | `/auth/me` | todos | Ver e editar os próprios dados |
| GET | `/barbeiros` | todos | Barbeiros ativos |
| GET/POST/PUT/DELETE | `/funcionarios` | dono | CRUD de barbeiros e recepcionistas |
| GET/POST/PUT/DELETE | `/servicos` | dono (leitura: todos) | CRUD de serviços e preços |
| GET | `/agendamentos/horarios-livres` | todos | Horários livres de um barbeiro em uma data |
| GET/POST/PUT/DELETE | `/agendamentos` | cliente e recepção | Listar, agendar/encaixar, remarcar e cancelar |
| PATCH | `/agendamentos/{id}/chegada` | recepção | Registrar chegada |
| PATCH | `/agendamentos/{id}/concluir` | barbeiro e recepção | Concluir atendimento |
| GET/PUT | `/plano` | todos / dono | Ver e alterar o plano mensal |
| POST/GET | `/assinaturas` | recepção | Ativar/renovar o plano de um cliente |
| GET | `/assinaturas/minha` | cliente | Saldo de cortes do mês |
| GET | `/painel/semana`, `/painel/faltas` | dono | Métricas da semana e faltas por cliente |

Todos os erros seguem o mesmo formato:

```json
{ "erro": { "codigo": "conflito", "mensagem": "O barbeiro já tem um atendimento nesse horário. Escolha outro horário." } }
```

| Código | Quando |
|---|---|
| 400 | Regra de negócio violada (ex.: fora do horário de funcionamento) |
| 401 | Sem login ou token inválido/expirado |
| 403 | Perfil sem permissão |
| 404 | Recurso não encontrado |
| 409 | Conflito (horário ocupado, e-mail já cadastrado) |
| 422 | Dados inválidos (lista os campos com problema) |
| 500 | Erro inesperado (sem expor detalhes internos) |

## Regras de negócio implementadas

| Regra | Onde está no código |
|---|---|
| RN01 Funcionamento seg–sáb 9h–21h, dom 9h–14h | `core/funcionamento.py`, `AgendamentoService._validar_horario` |
| RN02 Atendimento de 40 min, ajustável por serviço | `Servico.duracao_min`, `AgendamentoService.criar` |
| RN03 Barbeiro sem dois atendimentos no mesmo horário | `AgendamentoRepository.conflitos` |
| RN04 Encaixe só em horário livre | `AgendamentoService.criar` (perfil recepção) |
| RN05 Cancelar/remarcar antes do atendimento, sem custo | `AgendamentoService.cancelar` e `remarcar` |
| RN06 Tolerância de 20 min; depois vira falta | `services/faltas.py` |
| RN07 Falta não bloqueia, fica no histórico | `PainelService.faltas_por_cliente` |
| RN08 Plano de R$ 160,00, alterável pelo dono | `seed.py`, `PUT /plano` |
| RN09 5 cortes no mês, sem acumular | `PlanoService.resumo` e `validar_uso` |
| RN10 Plano cobre só cortes | `Servico.coberto_pelo_plano`, `PlanoService.validar_uso` |
| RN11 Falta do assinante consome um corte | `PlanoService` (`CORTES_USADOS`) |
| RN12 Plano vencido não pode ser usado | `PlanoService.validar_uso` |
| RN13 e RN14 Cadastros só pelo dono | `api/deps.py` (`apenas_dono`) |
| RN15 Barbeiro vê só a própria agenda; cliente, só os próprios agendamentos | `AgendamentoService.listar` e `_pode_ver` |

## Requisitos do projeto da disciplina

| Requisito | Onde |
|---|---|
| BRD e ERS | `docs/BRD - Navalha Pro.pdf`, `docs/ERS - Navalha Pro.pdf` |
| Planejamento (cronograma e divisão de tarefas) | `docs/Documento de Evidências - Navalha Pro.pdf` |
| Diagramas (casos de uso, classes, ER, sequência) | `docs/diagramas/` e documento de evidências |
| API de login com autenticação segura | `/auth/login` (JWT + bcrypt) |
| CRUD completo das entidades principais | serviços, funcionários, agendamentos, plano e assinaturas |
| Swagger bem documentado | `/docs` |
| Tratamento de erros e exceções | `core/exceptions.py` |
| Pelo menos 5 testes automatizados | 22 testes em `backend/tests/` |
| Banco em Docker com ORM | `docker-compose.yml` (PostgreSQL) + SQLAlchemy |
| Arquitetura limpa e Clean Code | camadas rotas → serviços → repositórios → modelos |
| Tela e lógica de login | `frontend/` |

## Licenças de terceiros

O projeto inclui, sem modificações, os arquivos de distribuição do [Swagger UI](https://github.com/swagger-api/swagger-ui) (Apache 2.0) em `backend/app/static/swagger/` e do [Vue.js](https://github.com/vuejs/core) (MIT) em `frontend/vendor/`, com as licenças ao lado.
