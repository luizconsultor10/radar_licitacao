from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class LicitacaoItem(BaseModel):
    numero_item: Optional[int] = None
    descricao: str
    quantidade: Optional[float] = None
    unidade_medida: Optional[str] = None
    valor_unitario_estimado: Optional[float] = None
    valor_total_estimado: Optional[float] = None
    codigo_catmat_catser: Optional[str] = None


class LicitacaoDocumento(BaseModel):
    titulo: str
    tipo: Optional[str] = None
    url: str
    data_publicacao: Optional[str] = None


class Licitacao(BaseModel):
    id: str  # Ex: numeroControlePNCP
    numero_compra: Optional[str] = None
    processo: Optional[str] = None
    orgao_nome: str
    orgao_cnpj: Optional[str] = None
    unidade_compradora: Optional[str] = None
    municipio: Optional[str] = None
    estado: Optional[str] = None
    codigo_ibge: Optional[str] = None
    modalidade_id: Optional[int] = None
    modalidade_nome: str
    objeto: str
    informacao_complementar: Optional[str] = None
    valor_estimado: Optional[float] = None
    data_publicacao: Optional[str] = None
    data_abertura: Optional[str] = None
    data_encerramento: Optional[str] = None
    situacao: str
    link_oficial: Optional[str] = None
    fonte: str = "PNCP"
    itens: List[LicitacaoItem] = Field(default_factory=list)
    documentos: List[LicitacaoDocumento] = Field(default_factory=list)


class ConsultaNacionalResponse(BaseModel):
    total: int
    pagina: int
    tamanho_pagina: int
    resultados: List[Licitacao]


class EmpresaPerfil(BaseModel):
    id: Optional[int] = None
    cnpj: str
    razao_social: str
    nome_fantasia: Optional[str] = None
    situacao_cadastral: Optional[str] = None
    cnae_principal: Optional[str] = None
    cnae_principal_descricao: Optional[str] = None
    cnaes_secundarios: List[Dict[str, str]] = Field(default_factory=list)
    natureza_juridica: Optional[str] = None
    municipio: Optional[str] = None
    estado: Optional[str] = None
    endereco: Optional[str] = None
    # O QUE MINHA EMPRESA VENDE?
    produtos: List[str] = Field(default_factory=list)
    servicos: List[str] = Field(default_factory=list)
    categorias: List[str] = Field(default_factory=list)
    marcas: List[str] = Field(default_factory=list)
    codigos_catmat: List[str] = Field(default_factory=list)
    codigos_catser: List[str] = Field(default_factory=list)
    estados_atuacao: List[str] = Field(default_factory=list)
    municipios_atuacao: List[str] = Field(default_factory=list)
    valor_minimo: Optional[float] = None
    valor_maximo: Optional[float] = None
    capacidade_fornecimento: Optional[str] = None


class Oportunidade(BaseModel):
    licitacao: Licitacao
    compatibilidade_percentual: int
    nivel_compatibilidade: str
    justificativas: List[str]
    produtos_correspondentes: List[str] = Field(default_factory=list)
    pontos_atencao: List[str] = Field(default_factory=list)
    documentos_exigidos: List[str] = Field(default_factory=list)


class AnaliseEditalResponse(BaseModel):
    licitacao_id: str
    resumo_objeto: str
    itens_principais: List[str]
    requisitos_habilitacao: List[str]
    prazos_e_entrega: List[str]
    alertas: List[str]
    aviso_legal: str = (
        "Análise baseada exclusivamente nos dados públicos disponíveis. "
        "Não substitui a leitura integral do edital oficial."
    )


class Usuario(BaseModel):
    id: Optional[int] = None
    nome: str
    email: str
    telefone: Optional[str] = None
    role: str = "cliente"  # master | cliente
    ativo: bool = True
    cnpj_vinculado: Optional[str] = None
    plano: str = "Profissional"
    valor_mensal: float = 197.0
    status_pagamento: str = "trial"  # trial | pago | pendente | atrasado | cancelado
    proximo_vencimento: Optional[str] = None


class UsuarioCreate(BaseModel):
    nome: str
    email: str
    telefone: Optional[str] = None
    senha: str = "123456"
    role: str = "cliente"
    ativo: bool = True
    cnpj_vinculado: Optional[str] = None
    plano: str = "Profissional"
    valor_mensal: float = 197.0
    status_pagamento: str = "trial"
    proximo_vencimento: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    senha: str


class LoginResponse(BaseModel):
    autenticado: bool
    usuario: Usuario
