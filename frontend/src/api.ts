export interface LicitacaoItem {
  numero_item?: number;
  descricao: string;
  quantidade?: number;
  unidade_medida?: string;
  valor_unitario_estimado?: number;
  valor_total_estimado?: number;
  codigo_catmat_catser?: string;
}

export interface LicitacaoDocumento {
  titulo: string;
  tipo?: string;
  url: string;
  data_publicacao?: string;
}

export interface Licitacao {
  id: string;
  numero_compra?: string;
  processo?: string;
  orgao_nome: string;
  orgao_cnpj?: string;
  unidade_compradora?: string;
  municipio?: string;
  estado?: string;
  codigo_ibge?: string;
  modalidade_id?: number;
  modalidade_nome: string;
  objeto: string;
  informacao_complementar?: string;
  valor_estimado?: number;
  data_publicacao?: string;
  data_abertura?: string;
  data_encerramento?: string;
  situacao: string;
  link_oficial?: string;
  fonte: string;
  itens: LicitacaoItem[];
  documentos: LicitacaoDocumento[];
}

export interface ConsultaNacionalResponse {
  total: number;
  pagina: number;
  tamanho_pagina: number;
  resultados: Licitacao[];
}

export interface EmpresaPerfil {
  id?: number;
  cnpj: string;
  razao_social: string;
  nome_fantasia?: string;
  situacao_cadastral?: string;
  cnae_principal?: string;
  cnae_principal_descricao?: string;
  cnaes_secundarios: { codigo: string; descricao: string }[];
  natureza_juridica?: string;
  municipio?: string;
  estado?: string;
  endereco?: string;
  produtos: string[];
  servicos: string[];
  categorias: string[];
  marcas: string[];
  codigos_catmat: string[];
  codigos_catser: string[];
  estados_atuacao: string[];
  municipios_atuacao: string[];
  valor_minimo?: number;
  valor_maximo?: number;
  capacidade_fornecimento?: string;
}

export interface Oportunidade {
  licitacao: Licitacao;
  compatibilidade_percentual: number;
  nivel_compatibilidade: string;
  justificativas: string[];
  produtos_correspondentes: string[];
  pontos_atencao: string[];
  documentos_exigidos: string[];
}

export interface AnaliseEditalResponse {
  licitacao_id: string;
  resumo_objeto: string;
  itens_principais: string[];
  requisitos_habilitacao: string[];
  prazos_e_entrega: string[];
  alertas: string[];
  aviso_legal: string;
}

const API_BASE =
  import.meta.env.VITE_API_URL ||
  (import.meta.env.PROD ? "/api" : "http://127.0.0.1:8000/api");

export async function listarEstados(): Promise<{ id: number; sigla: string; nome: string }[]> {
  const r = await fetch(`${API_BASE}/localidades/estados`);
  if (!r.ok) throw new Error("Erro ao carregar estados");
  return r.json();
}

export async function listarModalidades(): Promise<{ id: number; nome: string }[]> {
  const r = await fetch(`${API_BASE}/modalidades`);
  if (!r.ok) throw new Error("Erro ao carregar modalidades");
  return r.json();
}

export async function consultarNacional(params: {
  palavra_chave?: string;
  ufs?: string[];
  modalidades?: number[];
  situacao?: string;
  valor_min?: string;
  valor_max?: string;
  pagina?: number;
}): Promise<ConsultaNacionalResponse> {
  const qs = new URLSearchParams();
  if (params.palavra_chave) qs.set("palavra_chave", params.palavra_chave);
  if (params.ufs) params.ufs.forEach((u) => qs.append("ufs", u));
  if (params.modalidades) params.modalidades.forEach((m) => qs.append("modalidades", String(m)));
  if (params.situacao) qs.set("situacao", params.situacao);
  if (params.valor_min) qs.set("valor_min", params.valor_min);
  if (params.valor_max) qs.set("valor_max", params.valor_max);
  qs.set("pagina", String(params.pagina || 1));
  qs.set("tamanho_pagina", "20");

  const r = await fetch(`${API_BASE}/licitacoes/consulta?${qs.toString()}`);
  if (!r.ok) throw new Error("Erro na consulta nacional");
  return r.json();
}

export async function consultarCNPJ(cnpj: string): Promise<EmpresaPerfil> {
  const limpo = cnpj.replace(/\D/g, "");
  const r = await fetch(`${API_BASE}/empresas/consultar-cnpj/${limpo}`);
  if (!r.ok) {
    const err = await r.json().catch(() => ({}));
    throw new Error(err.detail || "Erro ao consultar CNPJ");
  }
  return r.json();
}

export async function salvarEmpresa(empresa: EmpresaPerfil): Promise<EmpresaPerfil> {
  const r = await fetch(`${API_BASE}/empresas`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(empresa),
  });
  if (!r.ok) throw new Error("Erro ao salvar perfil da empresa");
  return r.json();
}

export async function listarEmpresas(): Promise<EmpresaPerfil[]> {
  const r = await fetch(`${API_BASE}/empresas`);
  if (!r.ok) throw new Error("Erro ao listar empresas");
  return r.json();
}

export async function buscarOportunidadesRadar(cnpj: string, compatibilidadeMinima = 30): Promise<Oportunidade[]> {
  const limpo = cnpj.replace(/\D/g, "");
  const r = await fetch(`${API_BASE}/radar/oportunidades/${limpo}?compatibilidade_minima=${compatibilidadeMinima}`);
  if (!r.ok) {
    const err = await r.json().catch(() => ({}));
    throw new Error(err.detail || "Erro ao buscar oportunidades");
  }
  return r.json();
}

export async function analisarEdital(licitacao: Licitacao): Promise<AnaliseEditalResponse> {
  const r = await fetch(`${API_BASE}/licitacoes/analise-edital`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(licitacao),
  });
  if (!r.ok) throw new Error("Erro ao analisar edital");
  return r.json();
}

export async function buscarDetalhesLicitacao(
  cnpj: string,
  ano: number,
  sequencial: number
): Promise<{ itens: LicitacaoItem[]; documentos: LicitacaoDocumento[] }> {
  const r = await fetch(`${API_BASE}/licitacoes/${cnpj}/${ano}/${sequencial}/detalhes`);
  if (!r.ok) throw new Error("Erro ao buscar itens e documentos");
  return r.json();
}

export interface UsuarioSaaS {
  id?: number;
  nome: string;
  email: string;
  telefone?: string;
  role: string;
  ativo: boolean;
  cnpj_vinculado?: string;
  plano: string;
  valor_mensal: number;
  status_pagamento: string;
  proximo_vencimento?: string;
}

export async function loginMaster(email: string, senha: string): Promise<{ autenticado: boolean; usuario: UsuarioSaaS }> {
  const r = await fetch(`${API_BASE}/master/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, senha }),
  });
  if (!r.ok) {
    const err = await r.json().catch(() => ({}));
    throw new Error(err.detail || "Falha na autenticação");
  }
  return r.json();
}

export async function listarUsuariosMaster(): Promise<UsuarioSaaS[]> {
  const r = await fetch(`${API_BASE}/master/usuarios`);
  if (!r.ok) throw new Error("Erro ao listar usuários");
  return r.json();
}

export async function salvarUsuarioMaster(payload: {
  nome: string;
  email: string;
  telefone?: string;
  senha: string;
  role: string;
  ativo: boolean;
  cnpj_vinculado?: string;
  plano: string;
  valor_mensal: number;
  status_pagamento: string;
  proximo_vencimento?: string;
}): Promise<UsuarioSaaS> {
  const r = await fetch(`${API_BASE}/master/usuarios`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!r.ok) throw new Error("Erro ao salvar usuário");
  return r.json();
}

export async function atualizarStatusUsuarioMaster(
  id: number,
  ativo: boolean,
  statusPagamento: string
): Promise<UsuarioSaaS> {
  const r = await fetch(
    `${API_BASE}/master/usuarios/${id}/status?ativo=${ativo}&status_pagamento=${encodeURIComponent(statusPagamento)}`,
    { method: "PATCH" }
  );
  if (!r.ok) throw new Error("Erro ao atualizar status");
  return r.json();
}

export async function alterarSenhaUsuarioMaster(id: number, novaSenha: string): Promise<void> {
  const r = await fetch(
    `${API_BASE}/master/usuarios/${id}/senha?nova_senha=${encodeURIComponent(novaSenha)}`,
    { method: "PATCH" }
  );
  if (!r.ok) throw new Error("Erro ao alterar senha");
}

export async function atualizarDadosUsuario(
  id: number,
  nome: string,
  email: string,
  telefone?: string
): Promise<UsuarioSaaS> {
  const qs = new URLSearchParams({ nome, email });
  if (telefone) qs.set("telefone", telefone);
  const r = await fetch(`${API_BASE}/master/usuarios/${id}/dados?${qs.toString()}`, {
    method: "PUT",
  });
  if (!r.ok) throw new Error("Erro ao atualizar dados do usuário");
  return r.json();
}

export async function recuperarSenha(email: string): Promise<{ ok: boolean; mensagem: string }> {
  const r = await fetch(`${API_BASE}/master/recuperar-senha?email=${encodeURIComponent(email)}`, {
    method: "POST",
  });
  if (!r.ok) {
    const err = await r.json().catch(() => ({}));
    throw new Error(err.detail || "Erro ao recuperar senha");
  }
  return r.json();
}
