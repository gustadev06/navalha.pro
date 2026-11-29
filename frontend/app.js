// Frontend do Navalha Pro (Vue 3). Conversa com a API pelo mesmo endereço em que é servido.
const { createApp } = Vue;

const API = window.NAVALHA_API || window.location.origin;
const CHAVE_TOKEN = "navalha_token";

function lerToken() {
  try { return localStorage.getItem(CHAVE_TOKEN); } catch { return null; }
}
function salvarToken(token) {
  try { token ? localStorage.setItem(CHAVE_TOKEN, token) : localStorage.removeItem(CHAVE_TOKEN); } catch { /* sem storage */ }
}
function dataLocalISO(d = new Date()) {
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

createApp({
  data() {
    return {
      token: lerToken(),
      usuario: null,
      carregando: false,
      modoLogin: "entrar",
      login: { email: "", senha: "" },
      cadastro: { nome: "", email: "", telefone: "", senha: "" },
      contasDemo: [
        { rotulo: "Cliente", email: "cliente@navalhapro.com" },
        { rotulo: "Barbeiro", email: "carlos@navalhapro.com" },
        { rotulo: "Recepção", email: "recepcao@navalhapro.com" },
        { rotulo: "Dono", email: "dono@navalhapro.com" },
      ],
      rotuloPerfil: { cliente: "Cliente", barbeiro: "Barbeiro", recepcionista: "Recepção", dono: "Dono" },
      rotuloStatus: { agendado: "Agendado", chegou: "Chegou", concluido: "Concluído", cancelado: "Cancelado", falta: "Falta" },
      hojeISO: dataLocalISO(),
      servicos: [],
      barbeiros: [],
      clientes: [],
      configPlano: null,
      // cliente
      agendar: { servico_id: "", barbeiro_id: "", data: dataLocalISO(), horarios: null, hora: "", usa_plano: false },
      meusAgendamentos: [],
      plano: null,
      planoMensagem: "",
      // equipe
      aba: "agenda",
      dataAgenda: dataLocalISO(),
      agenda: [],
      encaixe: { nome: "", servico_id: "", barbeiro_id: "", horarios: null, hora: "" },
      planoCliente: "",
      painel: null,
      avisos: [],
    };
  },

  computed: {
    servicoEscolhido() {
      return this.servicos.find((s) => s.id === this.agendar.servico_id);
    },
    podeUsarPlano() {
      return this.plano && this.plano.ativa && this.servicoEscolhido && this.servicoEscolhido.coberto_pelo_plano;
    },
    maxAtendimentos() {
      return Math.max(1, ...(this.painel?.atendimentos_por_barbeiro || []).map((b) => b.atendimentos));
    },
  },

  async mounted() {
    if (this.token) {
      try { await this.iniciarSessao(); } catch { this.sair(); }
    }
  },

  methods: {
    // ---------------------------------------------------------- comunicação com a API
    async api(caminho, { method = "GET", corpo, formulario } = {}) {
      const headers = {};
      if (this.token) headers.Authorization = `Bearer ${this.token}`;
      let body;
      if (formulario) {
        body = new URLSearchParams(formulario);
      } else if (corpo !== undefined) {
        headers["Content-Type"] = "application/json";
        body = JSON.stringify(corpo);
      }
      const resposta = await fetch(`${API}${caminho}`, { method, headers, body });
      if (resposta.status === 204) return null;
      const json = await resposta.json().catch(() => ({}));
      if (!resposta.ok) {
        if (resposta.status === 401 && this.usuario) this.sair();
        const erro = json.erro || {};
        const detalhe = erro.detalhes && Array.isArray(erro.detalhes) ? ` (${erro.detalhes.map((d) => `${d.campo}: ${d.problema}`).join("; ")})` : "";
        throw new Error((erro.mensagem || "Não foi possível concluir a ação.") + detalhe);
      }
      return json;
    },
    avisar(texto, tipo = "ok") {
      const id = Date.now() + Math.random();
      this.avisos.push({ id, texto, tipo });
      setTimeout(() => (this.avisos = this.avisos.filter((a) => a.id !== id)), 4500);
    },
    async tentar(acao, mensagemOk) {
      try {
        await acao();
        if (mensagemOk) this.avisar(mensagemOk);
      } catch (e) {
        this.avisar(e.message, "erro");
      }
    },

    // ---------------------------------------------------------- login
    preencher(email) {
      this.modoLogin = "entrar";
      this.login = { email, senha: "Navalha@123" };
    },
    async entrar() {
      this.carregando = true;
      await this.tentar(async () => {
        const r = await this.api("/auth/login", { method: "POST", formulario: { username: this.login.email, password: this.login.senha } });
        this.token = r.access_token;
        salvarToken(this.token);
        await this.iniciarSessao();
      });
      this.carregando = false;
    },
    async cadastrar() {
      this.carregando = true;
      await this.tentar(async () => {
        await this.api("/auth/registrar", { method: "POST", corpo: this.cadastro });
        this.login = { email: this.cadastro.email, senha: this.cadastro.senha };
        await this.entrar();
      }, "Conta criada! Bem-vindo ao Navalha Pro.");
      this.carregando = false;
    },
    sair() {
      this.token = null;
      this.usuario = null;
      salvarToken(null);
    },
    async iniciarSessao() {
      this.usuario = await this.api("/auth/me");
      this.aba = "agenda";
      [this.servicos, this.barbeiros] = await Promise.all([this.api("/servicos"), this.api("/barbeiros")]);
      if (this.usuario.perfil === "cliente") {
        await Promise.all([this.carregarMeusAgendamentos(), this.carregarPlano()]);
      } else {
        await this.carregarAgenda();
        if (this.usuario.perfil !== "barbeiro") {
          [this.clientes, this.configPlano] = await Promise.all([this.api("/clientes"), this.api("/plano")]);
        }
      }
    },

    // ---------------------------------------------------------- cliente
    limparHorarios() {
      this.agendar.horarios = null;
      this.agendar.hora = "";
    },
    async buscarHorarios(alvo) {
      const data = alvo === this.encaixe ? this.dataAgenda : alvo.data;
      await this.tentar(async () => {
        const params = new URLSearchParams({ barbeiro_id: alvo.barbeiro_id, servico_id: alvo.servico_id, data });
        const r = await this.api(`/agendamentos/horarios-livres?${params}`);
        alvo.horarios = r.horarios;
        alvo.hora = "";
      });
    },
    async confirmarAgendamento() {
      const a = this.agendar;
      await this.tentar(async () => {
        await this.api("/agendamentos", {
          method: "POST",
          corpo: { barbeiro_id: a.barbeiro_id, servico_id: a.servico_id, inicio: `${a.data}T${a.hora}:00`, usa_plano: !!(a.usa_plano && this.podeUsarPlano) },
        });
        this.limparHorarios();
        a.usa_plano = false;
        await Promise.all([this.carregarMeusAgendamentos(), this.carregarPlano()]);
      }, "Horário agendado!");
    },
    async carregarMeusAgendamentos() {
      const lista = await this.api("/agendamentos");
      this.meusAgendamentos = lista.sort((x, y) => y.inicio.localeCompare(x.inicio));
    },
    async carregarPlano() {
      try {
        this.plano = await this.api("/assinaturas/minha");
      } catch (e) {
        this.plano = null;
        this.planoMensagem = e.message;
      }
    },
    async cancelar(a) {
      if (!confirm(`Cancelar ${a.servico_nome} de ${this.dataHoraBR(a.inicio)}?`)) return;
      await this.tentar(async () => {
        await this.api(`/agendamentos/${a.id}`, { method: "DELETE" });
        if (this.usuario.perfil === "cliente") await Promise.all([this.carregarMeusAgendamentos(), this.carregarPlano()]);
        else await this.carregarAgenda();
      }, "Agendamento cancelado.");
    },

    // ---------------------------------------------------------- equipe
    async carregarAgenda() {
      await this.tentar(async () => {
        this.agenda = await this.api(`/agendamentos?data=${this.dataAgenda}`);
      });
      this.encaixe.horarios = null;
    },
    async acao(a, tipo) {
      const textos = { chegada: "Chegada registrada.", concluir: "Atendimento concluído." };
      await this.tentar(async () => {
        await this.api(`/agendamentos/${a.id}/${tipo}`, { method: "PATCH" });
        await this.carregarAgenda();
      }, textos[tipo]);
    },
    async registrarEncaixe() {
      const e = this.encaixe;
      await this.tentar(async () => {
        await this.api("/agendamentos", {
          method: "POST",
          corpo: { barbeiro_id: e.barbeiro_id, servico_id: e.servico_id, inicio: `${this.dataAgenda}T${e.hora}:00`, nome_cliente_avulso: e.nome },
        });
        this.encaixe = { nome: "", servico_id: "", barbeiro_id: "", horarios: null, hora: "" };
        await this.carregarAgenda();
      }, "Encaixe registrado.");
    },
    async ativarPlano() {
      await this.tentar(async () => {
        const r = await this.api("/assinaturas", { method: "POST", corpo: { cliente_id: this.planoCliente } });
        this.avisar(`Plano de ${r.cliente_nome} válido de ${this.dataBR(r.inicio)} a ${this.dataBR(r.vencimento)}.`);
        this.planoCliente = "";
      });
    },
    async abrirPainel() {
      this.aba = "painel";
      await this.tentar(async () => { this.painel = await this.api("/painel/semana"); });
    },

    // ---------------------------------------------------------- formatação
    moeda(v) {
      return Number(v || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
    },
    dataBR(iso) {
      if (!iso) return "";
      const [a, m, d] = iso.slice(0, 10).split("-");
      return `${d}/${m}/${a}`;
    },
    hora(iso) {
      return iso.slice(11, 16);
    },
    dataHoraBR(iso) {
      return `${this.dataBR(iso)} às ${this.hora(iso)}`;
    },
    futuro(iso) {
      return new Date(iso) > new Date();
    },
    largura(valor, maximo) {
      return `${Math.round((valor / maximo) * 100)}%`;
    },
  },
}).mount("#app");
