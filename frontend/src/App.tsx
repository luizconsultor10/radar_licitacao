import React, { useEffect, useState } from "react";
import {
  Search,
  Radar,
  Building2,
  Sparkles,
  FileText,
  ExternalLink,
  ArrowLeft,
  CheckCircle2,
  AlertTriangle,
  ShieldCheck,
} from "lucide-react";
import type {
  AnaliseEditalResponse,
  EmpresaPerfil,
  Licitacao,
  Oportunidade,
  UsuarioSaaS,
} from "./api";
import {
  analisarEdital,
  alterarSenhaUsuarioMaster,
  atualizarDadosUsuario,
  atualizarStatusUsuarioMaster,
  buscarDetalhesLicitacao,
  buscarOportunidadesRadar,
  consultarCNPJ,
  consultarNacional,
  listarEmpresas,
  listarEstados,
  listarModalidades,
  listarUsuariosMaster,
  loginMaster,
  recuperarSenha,
  salvarEmpresa,
  salvarUsuarioMaster,
} from "./api";

type Modulo = "consulta" | "radar" | "perfil" | "oportunidades" | "detalhes" | "master" | "conta";

export function App() {
  const [modulo, setModulo] = useState<Modulo>("consulta");
  const [estados, setEstados] = useState<{ id: number; sigla: string; nome: string }[]>([]);
  const [modalidades, setModalidades] = useState<{ id: number; nome: string }[]>([]);

  // Consulta Nacional
  const [palavraChave, setPalavraChave] = useState("");
  const [ufSelecionada, setUfSelecionada] = useState("");
  const [modalidadeSelecionada, setModalidadeSelecionada] = useState("");
  const [situacao, setSituacao] = useState("");
  const [valorMin, setValorMin] = useState("");
  const [valorMax, setValorMax] = useState("");
  const [resultados, setResultados] = useState<Licitacao[]>([]);
  const [totalResultados, setTotalResultados] = useState(0);
  const [paginaAtual, setPaginaAtual] = useState(1);
  const [loadingConsulta, setLoadingConsulta] = useState(false);
  const [erroConsulta, setErroConsulta] = useState("");

  // Perfil Empresarial
  const [cnpjInput, setCnpjInput] = useState("");
  const [empresaAtual, setEmpresaAtual] = useState<EmpresaPerfil | null>(null);
  const [produtosTexto, setProdutosTexto] = useState("");
  const [servicosTexto, setServicosTexto] = useState("");
  const [estadosAtuacaoTexto, setEstadosAtuacaoTexto] = useState("");
  const [loadingPerfil, setLoadingPerfil] = useState(false);
  const [msgPerfil, setMsgPerfil] = useState("");
  const [erroPerfil, setErroPerfil] = useState("");

  // Radar & Oportunidades
  const [oportunidades, setOportunidades] = useState<Oportunidade[]>([]);
  const [loadingRadar, setLoadingRadar] = useState(false);
  const [erroRadar, setErroRadar] = useState("");
  const [compatMinima, setCompatMinima] = useState(30);

  // Detalhes da Licitação
  const [licitacaoSelecionada, setLicitacaoSelecionada] = useState<Licitacao | null>(null);
  const [oportunidadeSelecionada, setOportunidadeSelecionada] = useState<Oportunidade | null>(null);
  const [analiseEdital, setAnaliseEdital] = useState<AnaliseEditalResponse | null>(null);

  // Autenticação global (Master ou Cliente)
  const [usuarioLogado, setUsuarioLogado] = useState<UsuarioSaaS | null>(() => {
    try {
      const salvo = localStorage.getItem("radar_usuario");
      return salvo ? JSON.parse(salvo) : null;
    } catch {
      return null;
    }
  });
  const [masterLogado, setMasterLogado] = useState<UsuarioSaaS | null>(null);
  const [loginEmail, setLoginEmail] = useState("");
  const [loginSenha, setLoginSenha] = useState("");
  const [erroMaster, setErroMaster] = useState("");
  const [usuariosMaster, setUsuariosMaster] = useState<UsuarioSaaS[]>([]);
  const [novoNome, setNovoNome] = useState("");
  const [novoEmail, setNovoEmail] = useState("");
  const [novoTelefone, setNovoTelefone] = useState("");
  const [novoCnpj, setNovoCnpj] = useState("");
  const [novoPlano, setNovoPlano] = useState("Profissional");
  const [novoValor, setNovoValor] = useState("197");
  const [novoStatusPag, setNovoStatusPag] = useState("trial");
  const [novoRole, setNovoRole] = useState("cliente");
  const [novaSenhaUser, setNovaSenhaUser] = useState("123456");
  const [minhaNovaSenha, setMinhaNovaSenha] = useState("");
  const [msgMaster, setMsgMaster] = useState("");

  useEffect(() => {
    listarEstados().then(setEstados).catch(() => {});
    listarModalidades().then(setModalidades).catch(() => {});
    listarEmpresas()
      .then((emps) => {
        if (emps.length > 0) {
          carregarEmpresaNoForm(emps[0]);
        }
      })
      .catch(() => {});
    executarConsulta();
  }, []);

  function carregarEmpresaNoForm(emp: EmpresaPerfil) {
    setEmpresaAtual(emp);
    setCnpjInput(emp.cnpj);
    setProdutosTexto((emp.produtos || []).join(", "));
    setServicosTexto((emp.servicos || []).join(", "));
    setEstadosAtuacaoTexto((emp.estados_atuacao || []).join(", "));
  }

  async function executarConsulta(e?: React.FormEvent, paginaDestino = 1) {
    if (e) e.preventDefault();
    setLoadingConsulta(true);
    setErroConsulta("");
    try {
      const res = await consultarNacional({
        palavra_chave: palavraChave || undefined,
        ufs: ufSelecionada ? [ufSelecionada] : undefined,
        modalidades: modalidadeSelecionada ? [Number(modalidadeSelecionada)] : undefined,
        situacao: situacao || undefined,
        valor_min: valorMin || undefined,
        valor_max: valorMax || undefined,
        pagina: paginaDestino,
      });
      setResultados(res.resultados);
      setTotalResultados(res.total);
      setPaginaAtual(paginaDestino);
    } catch (err: any) {
      setErroConsulta(err.message || "Erro ao consultar licitações.");
    } finally {
      setLoadingConsulta(false);
    }
  }

  async function handleConsultarCNPJ() {
    setLoadingPerfil(true);
    setErroPerfil("");
    setMsgPerfil("");
    try {
      const emp = await consultarCNPJ(cnpjInput);
      carregarEmpresaNoForm(emp);
      setMsgPerfil("Dados da Receita Federal carregados! Agora informe o que sua empresa vende e salve.");
    } catch (err: any) {
      setErroPerfil(err.message || "Erro ao consultar CNPJ.");
    } finally {
      setLoadingPerfil(false);
    }
  }

  async function handleSalvarPerfil(e: React.FormEvent) {
    e.preventDefault();
    if (!empresaAtual) return;
    setLoadingPerfil(true);
    setErroPerfil("");
    setMsgPerfil("");
    try {
      const atualizado: EmpresaPerfil = {
        ...empresaAtual,
        produtos: produtosTexto
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        servicos: servicosTexto
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        estados_atuacao: estadosAtuacaoTexto
          .split(",")
          .map((s) => s.trim().toUpperCase())
          .filter(Boolean),
      };
      const salvo = await salvarEmpresa(atualizado);
      carregarEmpresaNoForm(salvo);
      setMsgPerfil("Perfil empresarial salvo com sucesso! Você já pode executar o Radar Inteligente.");
    } catch (err: any) {
      setErroPerfil(err.message || "Erro ao salvar perfil.");
    } finally {
      setLoadingPerfil(false);
    }
  }

  async function executarRadar() {
    if (!empresaAtual) {
      setErroRadar("Cadastre primeiro o perfil da sua empresa em 'Meu Perfil Empresarial'.");
      return;
    }
    setLoadingRadar(true);
    setErroRadar("");
    try {
      const ops = await buscarOportunidadesRadar(empresaAtual.cnpj, compatMinima);
      setOportunidades(ops);
      setModulo("oportunidades");
    } catch (err: any) {
      setErroRadar(err.message || "Erro ao executar Radar Inteligente.");
    } finally {
      setLoadingRadar(false);
    }
  }

  async function abrirDetalhes(lic: Licitacao, op?: Oportunidade) {
    setLicitacaoSelecionada(lic);
    setOportunidadeSelecionada(op || null);
    setAnaliseEdital(null);
    setModulo("detalhes");

    let licCompleta = lic;
    const match = lic.id.match(/^(\d+)-\d+-(\d+)\/(\d{4})$/);
    if (match) {
      const [, cnpj, seq, ano] = match;
      try {
        const det = await buscarDetalhesLicitacao(cnpj, Number(ano), Number(seq));
        licCompleta = { ...lic, itens: det.itens || [], documentos: det.documentos || [] };
        setLicitacaoSelecionada(licCompleta);
      } catch {
        // Mantém os dados básicos caso a consulta de anexos falhe
      }
    }

    try {
      const analise = await analisarEdital(licCompleta);
      setAnaliseEdital(analise);
    } catch {
      // Ignora erro opcional de análise
    }
  }

  function formatarMoeda(valor?: number) {
    if (valor === undefined || valor === null) return "Não informado";
    return valor.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
  }

  async function handleLoginMaster(e: React.FormEvent) {
    e.preventDefault();
    setErroMaster("");
    try {
      const res = await loginMaster(loginEmail, loginSenha);
      setUsuarioLogado(res.usuario);
      localStorage.setItem("radar_usuario", JSON.stringify(res.usuario));
      if (res.usuario.role === "master") {
        setMasterLogado(res.usuario);
        const lista = await listarUsuariosMaster();
        setUsuariosMaster(lista);
      }
    } catch (err: any) {
      setErroMaster(err.message || "Falha no login.");
    }
  }

  function handleLogout() {
    setUsuarioLogado(null);
    setMasterLogado(null);
    setLoginEmail("");
    setLoginSenha("");
    localStorage.removeItem("radar_usuario");
    setModulo("consulta");
  }

  async function handleCriarCliente(e: React.FormEvent) {
    e.preventDefault();
    setErroMaster("");
    setMsgMaster("");
    try {
      await salvarUsuarioMaster({
        nome: novoNome,
        email: novoEmail,
        telefone: novoTelefone,
        senha: novaSenhaUser || "123456",
        role: novoRole,
        ativo: true,
        cnpj_vinculado: novoCnpj,
        plano: novoPlano,
        valor_mensal: Number(novoValor) || 197,
        status_pagamento: novoStatusPag,
      });
      setNovoNome("");
      setNovoEmail("");
      setNovoTelefone("");
      setNovoCnpj("");
      setMsgMaster("Usuário cadastrado/atualizado com sucesso.");
      const lista = await listarUsuariosMaster();
      setUsuariosMaster(lista);
    } catch (err: any) {
      setErroMaster(err.message || "Erro ao cadastrar usuário.");
    }
  }

  async function handleResetarSenha(u: UsuarioSaaS) {
    if (!u.id) return;
    const nova = window.prompt(`Digite a nova senha para ${u.nome} (${u.email}):`, "123456");
    if (!nova) return;
    await alterarSenhaUsuarioMaster(u.id, nova);
    setMsgMaster(`Senha de ${u.email} redefinida com sucesso.`);
  }

  async function handleAlterarMinhaSenha(e: React.FormEvent) {
    e.preventDefault();
    if (!usuarioLogado?.id || !minhaNovaSenha) return;
    await alterarSenhaUsuarioMaster(usuarioLogado.id, minhaNovaSenha);
    setMinhaNovaSenha("");
    setMsgMaster("Sua senha Master foi alterada com sucesso.");
  }

  async function handleAlterarStatus(u: UsuarioSaaS, ativo: boolean, statusPag: string) {
    if (!u.id) return;
    await atualizarStatusUsuarioMaster(u.id, ativo, statusPag);
    const lista = await listarUsuariosMaster();
    setUsuariosMaster(lista);
  }

  if (!usuarioLogado) {
    return (
      <div className="app-shell" style={{ justifyContent: "center", alignItems: "center", padding: 20 }}>
        <div className="card" style={{ maxWidth: 440, width: "100%" }}>
          <div className="brand" style={{ color: "var(--text)", marginBottom: 12 }}>
            <Radar size={28} color="var(--primary)" />
            <span>RADAR DE LICITAÇÕES</span>
          </div>
          <p style={{ color: "var(--muted)", fontSize: "0.9rem", marginTop: 0 }}>
            Faça login para acessar a plataforma.
          </p>
          {erroMaster && <div className="error-box">{erroMaster}</div>}
          <form onSubmit={handleLoginMaster} autoComplete="off">
            <div className="field" style={{ marginBottom: 12 }}>
              <label>E-mail ou Usuário</label>
              <input
                value={loginEmail}
                onChange={(e) => setLoginEmail(e.target.value)}
                autoComplete="off"
                required
              />
            </div>
            <div className="field" style={{ marginBottom: 16 }}>
              <label>Senha</label>
              <input
                type="password"
                value={loginSenha}
                onChange={(e) => setLoginSenha(e.target.value)}
                autoComplete="new-password"
                required
              />
            </div>
            <button type="submit" className="btn btn-primary" style={{ width: "100%", justifyContent: "center" }}>
              Entrar na Plataforma
            </button>
          </form>
          <button
            type="button"
            className="btn btn-secondary"
            style={{ width: "100%", justifyContent: "center", marginTop: 10 }}
            onClick={async () => {
              setErroMaster("");
              setMsgMaster("");
              const emailRec = window.prompt("Informe seu e-mail cadastrado para recuperar a senha:", loginEmail);
              if (!emailRec) return;
              try {
                const res = await recuperarSenha(emailRec);
                setMsgMaster(res.mensagem);
              } catch (err: any) {
                setErroMaster(err.message || "Erro ao recuperar senha.");
              }
            }}
          >
            Esqueci minha senha
          </button>
          {msgMaster && (
            <div style={{ background: "#dcfce7", color: "#166534", padding: 10, borderRadius: 8, marginTop: 12, fontSize: "0.85rem" }}>
              {msgMaster}
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <Radar size={24} color="#38bdf8" />
          <span>RADAR DE LICITAÇÕES</span>
        </div>
        <nav className="nav-tabs">
          <button
            className={`nav-btn ${modulo === "consulta" ? "active" : ""}`}
            onClick={() => setModulo("consulta")}
          >
            <Search size={16} /> Consulta Nacional
          </button>
          <button
            className={`nav-btn ${modulo === "radar" ? "active" : ""}`}
            onClick={() => setModulo("radar")}
          >
            <Radar size={16} /> Radar Inteligente
          </button>
          <button
            className={`nav-btn ${modulo === "perfil" ? "active" : ""}`}
            onClick={() => setModulo("perfil")}
          >
            <Building2 size={16} /> Meu Perfil Empresarial
          </button>
          <button
            className={`nav-btn ${modulo === "oportunidades" ? "active" : ""}`}
            onClick={() => setModulo("oportunidades")}
          >
            <Sparkles size={16} /> Minhas Oportunidades
          </button>
          {usuarioLogado.role === "master" && (
            <button
              className={`nav-btn ${modulo === "master" ? "active" : ""}`}
              onClick={async () => {
                setModulo("master");
                setMasterLogado(usuarioLogado);
                const lista = await listarUsuariosMaster();
                setUsuariosMaster(lista);
              }}
            >
              <ShieldCheck size={16} /> Painel Master
            </button>
          )}
          <button
            className={`nav-btn ${modulo === "conta" ? "active" : ""}`}
            onClick={() => setModulo("conta")}
          >
            Minha Conta
          </button>
          <button className="nav-btn" onClick={handleLogout}>
            Sair ({usuarioLogado.nome.split(" ")[0]})
          </button>
        </nav>
      </header>

      <main className="main-content">
        {/* MÓDULO 1: CONSULTA NACIONAL */}
        {modulo === "consulta" && (
          <div>
            <div className="card">
              <h2 style={{ marginTop: 0 }}>Consulta Nacional de Licitações</h2>
              <p style={{ color: "var(--muted)", marginTop: -8 }}>
                Pesquise livremente licitações e compras diretas de todo o Brasil (fonte oficial PNCP).
              </p>
              <form onSubmit={executarConsulta}>
                <div className="grid-filters">
                  <div className="field">
                    <label>Produto, Serviço ou Palavra-chave</label>
                    <input
                      type="text"
                      placeholder="Ex: computador, cimento, limpeza..."
                      value={palavraChave}
                      onChange={(e) => setPalavraChave(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label>Estado (UF)</label>
                    <select value={ufSelecionada} onChange={(e) => setUfSelecionada(e.target.value)}>
                      <option value="">Brasil inteiro</option>
                      {estados.map((uf) => (
                        <option key={uf.id} value={uf.sigla}>
                          {uf.sigla} - {uf.nome}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="field">
                    <label>Modalidade</label>
                    <select
                      value={modalidadeSelecionada}
                      onChange={(e) => setModalidadeSelecionada(e.target.value)}
                    >
                      <option value="">Pregão Eletrônico e Dispensa</option>
                      {modalidades.map((m) => (
                        <option key={m.id} value={m.id}>
                          {m.nome}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="field">
                    <label>Situação</label>
                    <input
                      type="text"
                      placeholder="Ex: Divulgada, Suspensa..."
                      value={situacao}
                      onChange={(e) => setSituacao(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label>Valor Mínimo (R$)</label>
                    <input
                      type="number"
                      placeholder="0"
                      value={valorMin}
                      onChange={(e) => setValorMin(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label>Valor Máximo (R$)</label>
                    <input
                      type="number"
                      placeholder="Ex: 500000"
                      value={valorMax}
                      onChange={(e) => setValorMax(e.target.value)}
                    />
                  </div>
                </div>
                <button type="submit" className="btn btn-primary" disabled={loadingConsulta}>
                  <Search size={16} /> {loadingConsulta ? "Pesquisando..." : "Pesquisar Licitações"}
                </button>
              </form>
            </div>

            {erroConsulta && <div className="error-box">{erroConsulta}</div>}

            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12, color: "var(--muted)", fontSize: "0.9rem" }}>
              <span>
                Página {paginaAtual} — Exibindo {resultados.length} resultados (Total estimado na fonte: {totalResultados})
              </span>
              <div style={{ display: "flex", gap: 8 }}>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={paginaAtual <= 1 || loadingConsulta}
                  onClick={() => executarConsulta(undefined, paginaAtual - 1)}
                >
                  Anterior
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={resultados.length === 0 || loadingConsulta}
                  onClick={() => executarConsulta(undefined, paginaAtual + 1)}
                >
                  Próxima Página
                </button>
              </div>
            </div>

            {resultados.map((lic) => (
              <div key={lic.id} className="card lic-card" onClick={() => abrirDetalhes(lic)}>
                <div className="lic-header">
                  <div>
                    <span className="badge badge-info">{lic.modalidade_nome}</span>{" "}
                    <span className="badge badge-med">{lic.situacao}</span>
                    <h3 style={{ margin: "8px 0 4px" }}>{lic.orgao_nome}</h3>
                  </div>
                  <strong style={{ color: "var(--accent)", whiteSpace: "nowrap" }}>
                    {formatarMoeda(lic.valor_estimado)}
                  </strong>
                </div>
                <p style={{ margin: "6px 0", lineHeight: 1.45 }}>{lic.objeto}</p>
                <div className="lic-meta">
                  <span>📍 {lic.municipio || "N/I"} - {lic.estado || "BR"}</span>
                  <span>📄 Processo: {lic.processo || lic.numero_compra || "N/I"}</span>
                  <span>📅 Publicação: {lic.data_publicacao?.slice(0, 10) || "N/I"}</span>
                  <span>🔗 Fonte: {lic.fonte}</span>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* MÓDULO 2: RADAR INTELIGENTE */}
        {modulo === "radar" && (
          <div className="card">
            <h2 style={{ marginTop: 0 }}>Radar Inteligente de Oportunidades</h2>
            <p style={{ color: "var(--muted)" }}>
              Nossa inteligência artificial analisa seu CNPJ, CNAEs, produtos e serviços cadastrados e cruza
              automaticamente com as contratações públicas de todo o Brasil.
            </p>
            {erroRadar && <div className="error-box">{erroRadar}</div>}
            {empresaAtual ? (
              <div style={{ marginBottom: 16, padding: 14, background: "#f8fafc", borderRadius: 8 }}>
                <strong>Empresa ativa:</strong> {empresaAtual.razao_social} (CNPJ: {empresaAtual.cnpj})
                <br />
                <span style={{ fontSize: "0.9rem", color: "var(--muted)" }}>
                  Produtos/Serviços: {[...empresaAtual.produtos, ...empresaAtual.servicos].join(", ") || "Nenhum informado"}
                </span>
              </div>
            ) : (
              <div className="error-box">
                Nenhuma empresa cadastrada ainda. Vá em "Meu Perfil Empresarial" para cadastrar seu CNPJ.
              </div>
            )}

            <div className="field" style={{ maxWidth: 260, marginBottom: 16 }}>
              <label>Compatibilidade mínima (%)</label>
              <input
                type="number"
                min={0}
                max={100}
                value={compatMinima}
                onChange={(e) => setCompatMinima(Number(e.target.value))}
              />
            </div>

            <button className="btn btn-primary" onClick={executarRadar} disabled={loadingRadar || !empresaAtual}>
              <Radar size={16} /> {loadingRadar ? "Analisando oportunidades..." : "Executar Radar Inteligente Agora"}
            </button>
          </div>
        )}

        {/* MÓDULO 3: MEU PERFIL EMPRESARIAL */}
        {modulo === "perfil" && (
          <div className="card">
            <h2 style={{ marginTop: 0 }}>Meu Perfil Empresarial</h2>
            <p style={{ color: "var(--muted)" }}>
              Informe seu CNPJ para preenchimento automático dos dados oficiais e CNAEs.
            </p>
            {erroPerfil && <div className="error-box">{erroPerfil}</div>}
            {msgPerfil && (
              <div
                style={{
                  background: "#dcfce7",
                  color: "#166534",
                  padding: 12,
                  borderRadius: 8,
                  marginBottom: 16,
                }}
              >
                {msgPerfil}
              </div>
            )}

            <div style={{ display: "flex", gap: 10, alignItems: "flex-end", marginBottom: 20 }}>
              <div className="field" style={{ flex: 1, maxWidth: 300 }}>
                <label>CNPJ da Empresa</label>
                <input
                  type="text"
                  placeholder="00.000.000/0001-91"
                  value={cnpjInput}
                  onChange={(e) => setCnpjInput(e.target.value)}
                />
              </div>
              <button className="btn btn-primary" onClick={handleConsultarCNPJ} disabled={loadingPerfil}>
                {loadingPerfil ? "Consultando..." : "Buscar CNPJ Oficial"}
              </button>
            </div>

            {empresaAtual && (
              <form onSubmit={handleSalvarPerfil}>
                <div className="grid-filters">
                  <div className="field">
                    <label>Razão Social</label>
                    <input value={empresaAtual.razao_social} readOnly />
                  </div>
                  <div className="field">
                    <label>CNAE Principal</label>
                    <input
                      value={`${empresaAtual.cnae_principal || ""} - ${empresaAtual.cnae_principal_descricao || ""}`}
                      readOnly
                    />
                  </div>
                  <div className="field">
                    <label>Município / UF</label>
                    <input value={`${empresaAtual.municipio || ""} - ${empresaAtual.estado || ""}`} readOnly />
                  </div>
                </div>

                <h3 style={{ marginTop: 20, marginBottom: 8 }}>O QUE MINHA EMPRESA VENDE?</h3>
                <div className="grid-filters">
                  <div className="field">
                    <label>Produtos Comercializados (separados por vírgula)</label>
                    <textarea
                      rows={3}
                      placeholder="Ex: computador, notebook, impressora, cimento, areia"
                      value={produtosTexto}
                      onChange={(e) => setProdutosTexto(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label>Serviços Prestados (separados por vírgula)</label>
                    <textarea
                      rows={3}
                      placeholder="Ex: manutenção predial, suporte técnico, limpeza"
                      value={servicosTexto}
                      onChange={(e) => setServicosTexto(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label>Estados de Atuação (siglas separadas por vírgula)</label>
                    <input
                      type="text"
                      placeholder="Ex: SP, MG, RJ (deixe vazio para todo o Brasil)"
                      value={estadosAtuacaoTexto}
                      onChange={(e) => setEstadosAtuacaoTexto(e.target.value)}
                    />
                  </div>
                </div>

                <button type="submit" className="btn btn-primary" disabled={loadingPerfil}>
                  <CheckCircle2 size={16} /> Salvar Perfil Comercial
                </button>
              </form>
            )}
          </div>
        )}

        {/* MÓDULO 4: MINHAS OPORTUNIDADES */}
        {modulo === "oportunidades" && (
          <div>
            <div className="card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div>
                  <h2 style={{ margin: 0 }}>Minhas Oportunidades</h2>
                  <p style={{ color: "var(--muted)", margin: "4px 0 0" }}>
                    Licitações ranqueadas pelo percentual de compatibilidade comercial com sua empresa.
                  </p>
                </div>
                <button className="btn btn-primary" onClick={executarRadar} disabled={loadingRadar}>
                  <Radar size={16} /> Atualizar
                </button>
              </div>
            </div>

            {oportunidades.length === 0 ? (
              <div className="card">
                Nenhuma oportunidade carregada ainda. Execute o Radar Inteligente para buscar oportunidades.
              </div>
            ) : (
              oportunidades.map((op) => (
                <div
                  key={op.licitacao.id}
                  className="card lic-card"
                  onClick={() => abrirDetalhes(op.licitacao, op)}
                >
                  <div className="lic-header">
                    <div>
                      <span
                        className={`badge ${op.compatibilidade_percentual >= 70 ? "badge-high" : "badge-med"}`}
                      >
                        {op.compatibilidade_percentual}% — {op.nivel_compatibilidade}
                      </span>{" "}
                      <span className="badge badge-info">{op.licitacao.modalidade_nome}</span>
                      <h3 style={{ margin: "8px 0 4px" }}>{op.licitacao.orgao_nome}</h3>
                    </div>
                    <strong style={{ color: "var(--accent)" }}>
                      {formatarMoeda(op.licitacao.valor_estimado)}
                    </strong>
                  </div>
                  <p style={{ margin: "6px 0" }}>{op.licitacao.objeto}</p>
                  <div style={{ fontSize: "0.85rem", color: "#166534", marginTop: 8 }}>
                    <strong>Por que foi recomendada:</strong> {op.justificativas.join(" ")}
                  </div>
                  <div className="lic-meta">
                    <span>📍 {op.licitacao.municipio || "N/I"} - {op.licitacao.estado || "BR"}</span>
                    <span>📅 Abertura: {op.licitacao.data_abertura?.slice(0, 10) || "N/I"}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {/* MÓDULO 5: DETALHES DA LICITAÇÃO */}
        {modulo === "detalhes" && licitacaoSelecionada && (
          <div>
            <button className="btn btn-secondary" onClick={() => setModulo("consulta")} style={{ marginBottom: 12 }}>
              <ArrowLeft size={16} /> Voltar
            </button>

            <div className="card">
              <div className="lic-header">
                <div>
                  <span className="badge badge-info">{licitacaoSelecionada.modalidade_nome}</span>{" "}
                  <span className="badge badge-med">{licitacaoSelecionada.situacao}</span>
                  <h2 style={{ margin: "8px 0 4px" }}>{licitacaoSelecionada.orgao_nome}</h2>
                </div>
                {licitacaoSelecionada.link_oficial && (
                  <a
                    href={licitacaoSelecionada.link_oficial}
                    target="_blank"
                    rel="noreferrer"
                    className="btn btn-primary"
                  >
                    <ExternalLink size={16} /> Abrir no Portal Oficial
                  </a>
                )}
              </div>

              <p style={{ fontSize: "1.05rem", lineHeight: 1.5 }}>{licitacaoSelecionada.objeto}</p>

              <div className="lic-meta">
                <span>📍 {licitacaoSelecionada.municipio} - {licitacaoSelecionada.estado}</span>
                <span>💰 Valor Estimado: {formatarMoeda(licitacaoSelecionada.valor_estimado)}</span>
                <span>📄 Processo: {licitacaoSelecionada.processo || "N/I"}</span>
                <span>📅 Publicação: {licitacaoSelecionada.data_publicacao?.slice(0, 10) || "N/I"}</span>
              </div>
            </div>

            {oportunidadeSelecionada && (
              <div className="card" style={{ borderLeft: "4px solid var(--accent)" }}>
                <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: 8 }}>
                  <Sparkles size={18} color="var(--accent)" /> ANÁLISE DA IA PARA SUA EMPRESA (
                  {oportunidadeSelecionada.compatibilidade_percentual}%)
                </h3>
                <ul>
                  {oportunidadeSelecionada.justificativas.map((j, i) => (
                    <li key={i}>{j}</li>
                  ))}
                </ul>
                {oportunidadeSelecionada.pontos_atencao.length > 0 && (
                  <div style={{ color: "#854d0e", fontSize: "0.9rem" }}>
                    <strong>Pontos de atenção:</strong> {oportunidadeSelecionada.pontos_atencao.join(" ")}
                  </div>
                )}
              </div>
            )}

            {analiseEdital && (
              <div className="card">
                <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: 8 }}>
                  <FileText size={18} /> Análise Inteligente do Edital
                </h3>
                <p><strong>Prazos:</strong> {analiseEdital.prazos_e_entrega.join(" | ")}</p>
                <p><strong>Requisitos típicos:</strong></p>
                <ul>
                  {analiseEdital.requisitos_habilitacao.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
                {analiseEdital.alertas.map((a, i) => (
                  <div key={i} style={{ display: "flex", alignItems: "center", gap: 6, color: "#991b1b" }}>
                    <AlertTriangle size={16} /> {a}
                  </div>
                ))}
                <p style={{ fontSize: "0.8rem", color: "var(--muted)", marginTop: 12 }}>
                  {analiseEdital.aviso_legal}
                </p>
              </div>
            )}

            {licitacaoSelecionada.documentos && licitacaoSelecionada.documentos.length > 0 && (
              <div className="card">
                <h3 style={{ marginTop: 0 }}>Documentos Anexos (Edital e Termo de Referência)</h3>
                <ul>
                  {licitacaoSelecionada.documentos.map((doc, i) => (
                    <li key={i} style={{ marginBottom: 6 }}>
                      <a href={doc.url} target="_blank" rel="noreferrer">
                        {doc.titulo} {doc.tipo ? `(${doc.tipo})` : ""}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {licitacaoSelecionada.itens && licitacaoSelecionada.itens.length > 0 && (
              <div className="card">
                <h3 style={{ marginTop: 0 }}>Itens Solicitados ({licitacaoSelecionada.itens.length})</h3>
                <ul>
                  {licitacaoSelecionada.itens.map((item, i) => (
                    <li key={i} style={{ marginBottom: 6 }}>
                      <strong>Item {item.numero_item || i + 1}:</strong> {item.descricao} — Qtd:{" "}
                      {item.quantidade ?? "N/I"} {item.unidade_medida || ""} (
                      {formatarMoeda(item.valor_total_estimado)})
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* MÓDULO 6: PAINEL MASTER */}
        {modulo === "master" && (
          <div>
            {!masterLogado ? (
              <div className="card" style={{ maxWidth: 460, margin: "0 auto" }}>
                <h2 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: 8 }}>
                  <ShieldCheck size={22} color="var(--primary)" /> Acesso Master
                </h2>
                <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
                  Primeiro acesso padrão: <code>master@radarlicitacoes.com.br</code> / <code>master123</code>
                </p>
                {erroMaster && <div className="error-box">{erroMaster}</div>}
                <form onSubmit={handleLoginMaster}>
                  <div className="field" style={{ marginBottom: 12 }}>
                    <label>E-mail Master</label>
                    <input value={loginEmail} onChange={(e) => setLoginEmail(e.target.value)} required />
                  </div>
                  <div className="field" style={{ marginBottom: 16 }}>
                    <label>Senha</label>
                    <input
                      type="password"
                      value={loginSenha}
                      onChange={(e) => setLoginSenha(e.target.value)}
                      required
                    />
                  </div>
                  <button type="submit" className="btn btn-primary">
                    Entrar no Painel Master
                  </button>
                </form>
              </div>
            ) : (
              <div>
                <div className="card">
                  <h2 style={{ marginTop: 0 }}>Painel Master — Clientes, Cobrança e Atribuição</h2>
                  <p style={{ color: "var(--muted)" }}>
                    Logado como <strong>{masterLogado.nome}</strong> ({masterLogado.email}). Estrutura pronta para
                    exportação no Supabase (<code>supabase/schema.sql</code>).
                  </p>
                  {erroMaster && <div className="error-box">{erroMaster}</div>}
                  {msgMaster && (
                    <div style={{ background: "#dcfce7", color: "#166534", padding: 10, borderRadius: 8, marginBottom: 12 }}>
                      {msgMaster}
                    </div>
                  )}

                  <form onSubmit={handleAlterarMinhaSenha} style={{ display: "flex", gap: 10, alignItems: "flex-end", marginBottom: 20 }}>
                    <div className="field" style={{ flex: 1, maxWidth: 280 }}>
                      <label>Alterar Minha Senha (Master)</label>
                      <input
                        type="password"
                        placeholder="Nova senha"
                        value={minhaNovaSenha}
                        onChange={(e) => setMinhaNovaSenha(e.target.value)}
                        required
                      />
                    </div>
                    <button type="submit" className="btn btn-secondary">
                      Atualizar Minha Senha
                    </button>
                  </form>

                  <form onSubmit={handleCriarCliente}>
                    <div className="grid-filters">
                      <div className="field">
                        <label>Nome do Usuário / Cliente</label>
                        <input value={novoNome} onChange={(e) => setNovoNome(e.target.value)} required />
                      </div>
                      <div className="field">
                        <label>E-mail (opcional)</label>
                        <input type="email" value={novoEmail} onChange={(e) => setNovoEmail(e.target.value)} />
                      </div>
                      <div className="field">
                        <label>Senha Inicial</label>
                        <input value={novaSenhaUser} onChange={(e) => setNovaSenhaUser(e.target.value)} required />
                      </div>
                      <div className="field">
                        <label>Tipo de Usuário (Perfil)</label>
                        <select value={novoRole} onChange={(e) => setNovoRole(e.target.value)}>
                          <option value="cliente">Cliente</option>
                          <option value="operador">Operador / Usuário Interno</option>
                          <option value="master">Administrador Master</option>
                        </select>
                      </div>
                      <div className="field">
                        <label>Telefone / WhatsApp</label>
                        <input value={novoTelefone} onChange={(e) => setNovoTelefone(e.target.value)} />
                      </div>
                      <div className="field">
                        <label>CNPJ Atribuído</label>
                        <input
                          placeholder="Opcional"
                          value={novoCnpj}
                          onChange={(e) => setNovoCnpj(e.target.value)}
                        />
                      </div>
                      <div className="field">
                        <label>Plano</label>
                        <select value={novoPlano} onChange={(e) => setNovoPlano(e.target.value)}>
                          <option value="Teste">Teste (7 dias)</option>
                          <option value="Profissional">Profissional</option>
                          <option value="Empresarial">Empresarial</option>
                        </select>
                      </div>
                      <div className="field">
                        <label>Valor Mensal (R$)</label>
                        <input type="number" value={novoValor} onChange={(e) => setNovoValor(e.target.value)} />
                      </div>
                      <div className="field">
                        <label>Status de Cobrança</label>
                        <select value={novoStatusPag} onChange={(e) => setNovoStatusPag(e.target.value)}>
                          <option value="trial">Trial / Teste</option>
                          <option value="pago">Pago</option>
                          <option value="pendente">Pendente</option>
                          <option value="atrasado">Atrasado</option>
                        </select>
                      </div>
                    </div>
                    <button type="submit" className="btn btn-primary">
                      Cadastrar / Atribuir Cliente
                    </button>
                  </form>
                </div>

                {usuariosMaster.map((u) => (
                  <div key={u.id} className="card">
                    <div className="lic-header">
                      <div>
                        <span className="badge badge-info">{u.role.toUpperCase()}</span>{" "}
                        <span className={`badge ${u.ativo ? "badge-high" : "badge-med"}`}>
                          {u.ativo ? "Ativo" : "Bloqueado"}
                        </span>{" "}
                        <span className="badge badge-med">{u.status_pagamento.toUpperCase()}</span>
                        <h3 style={{ margin: "8px 0 4px" }}>{u.nome}</h3>
                        <div style={{ fontSize: "0.85rem", color: "var(--muted)" }}>
                          {u.email} {u.telefone ? `| ${u.telefone}` : ""} | Plano: {u.plano} (
                          {formatarMoeda(u.valor_mensal)}/mês)
                          {u.cnpj_vinculado ? ` | CNPJ: ${u.cnpj_vinculado}` : ""}
                        </div>
                      </div>
                      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                        <button
                          className="btn btn-secondary"
                          onClick={async () => {
                            if (!u.id) return;
                            const nome = window.prompt("Nome:", u.nome);
                            if (!nome) return;
                            const email = window.prompt("E-mail:", u.email);
                            if (!email) return;
                            const tel = window.prompt("Telefone:", u.telefone || "") ?? u.telefone;
                            await atualizarDadosUsuario(u.id, nome, email, tel);
                            const lista = await listarUsuariosMaster();
                            setUsuariosMaster(lista);
                            setMsgMaster(`Dados de ${email} atualizados.`);
                          }}
                        >
                          Editar Dados
                        </button>
                        <button
                          className="btn btn-secondary"
                          onClick={() => handleResetarSenha(u)}
                        >
                          Resetar Senha
                        </button>
                        <button
                          className="btn btn-secondary"
                          onClick={() => handleAlterarStatus(u, !u.ativo, u.status_pagamento)}
                        >
                          {u.ativo ? "Bloquear" : "Ativar"}
                        </button>
                        <button
                          className="btn btn-primary"
                          onClick={() => handleAlterarStatus(u, true, "pago")}
                        >
                          Marcar Pago
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* MÓDULO 7: MINHA CONTA (TODOS OS USUÁRIOS E CLIENTES) */}
        {modulo === "conta" && usuarioLogado && (
          <div className="card" style={{ maxWidth: 600 }}>
            <h2 style={{ marginTop: 0 }}>Minha Conta</h2>
            <p style={{ color: "var(--muted)" }}>
              Atualize seus dados pessoais, e-mail, telefone ou senha de acesso.
            </p>
            {msgMaster && (
              <div style={{ background: "#dcfce7", color: "#166534", padding: 10, borderRadius: 8, marginBottom: 12 }}>
                {msgMaster}
              </div>
            )}
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!usuarioLogado.id) return;
                const atualizado = await atualizarDadosUsuario(
                  usuarioLogado.id,
                  usuarioLogado.nome,
                  usuarioLogado.email,
                  usuarioLogado.telefone
                );
                setUsuarioLogado(atualizado);
                localStorage.setItem("radar_usuario", JSON.stringify(atualizado));
                setMsgMaster("Seus dados foram atualizados com sucesso!");
              }}
            >
              <div className="field" style={{ marginBottom: 12 }}>
                <label>Nome</label>
                <input
                  value={usuarioLogado.nome}
                  onChange={(e) => setUsuarioLogado({ ...usuarioLogado, nome: e.target.value })}
                  required
                />
              </div>
              <div className="field" style={{ marginBottom: 12 }}>
                <label>E-mail</label>
                <input
                  type="email"
                  value={usuarioLogado.email}
                  onChange={(e) => setUsuarioLogado({ ...usuarioLogado, email: e.target.value })}
                  required
                />
              </div>
              <div className="field" style={{ marginBottom: 16 }}>
                <label>Telefone / WhatsApp</label>
                <input
                  value={usuarioLogado.telefone || ""}
                  onChange={(e) => setUsuarioLogado({ ...usuarioLogado, telefone: e.target.value })}
                />
              </div>
              <button type="submit" className="btn btn-primary" style={{ marginBottom: 20 }}>
                Salvar Meus Dados
              </button>
            </form>

            <form onSubmit={handleAlterarMinhaSenha} style={{ display: "flex", gap: 10, alignItems: "flex-end" }}>
              <div className="field" style={{ flex: 1 }}>
                <label>Nova Senha</label>
                <input
                  type="password"
                  placeholder="Digite a nova senha"
                  value={minhaNovaSenha}
                  onChange={(e) => setMinhaNovaSenha(e.target.value)}
                  required
                />
              </div>
              <button type="submit" className="btn btn-secondary">
                Alterar Senha
              </button>
            </form>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
