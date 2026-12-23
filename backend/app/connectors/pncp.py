import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
import httpx
from ..models import Licitacao, LicitacaoDocumento, LicitacaoItem

PNCP_BASE_URL = "https://pncp.gov.br/api/consulta/v1"
PNCP_CORE_URL = "https://pncp.gov.br/api/pncp/v1"

# Cache simples em memória: (chave) -> (timestamp, dados)
_CACHE: Dict[str, Tuple[float, Any]] = {}
CACHE_TTL_SECONDS = 120


def _get_cache(key: str) -> Optional[Any]:
    item = _CACHE.get(key)
    if not item:
        return None
    ts, data = item
    if time.time() - ts > CACHE_TTL_SECONDS:
        _CACHE.pop(key, None)
        return None
    return data


def _set_cache(key: str, data: Any) -> None:
    _CACHE[key] = (time.time(), data)


def _normalize_pncp_item(raw: Dict[str, Any]) -> Licitacao:
    orgao = raw.get("orgaoEntidade") or {}
    unidade = raw.get("unidadeOrgao") or {}
    numero_controle = raw.get("numeroControlePNCP") or ""

    link_oficial = raw.get("linkSistemaOrigem") or raw.get("linkProcessoEletronico")
    if not link_oficial and numero_controle:
        # Formato padrão de link público no portal PNCP
        cnpj = orgao.get("cnpj", "")
        ano = raw.get("anoCompra", "")
        seq = raw.get("sequencialCompra", "")
        if cnpj and ano and seq:
            link_oficial = f"https://pncp.gov.br/app/editais/{cnpj}/{ano}/{seq}"

    return Licitacao(
        id=numero_controle or f"{orgao.get('cnpj', '')}-{raw.get('anoCompra', '')}-{raw.get('sequencialCompra', '')}",
        numero_compra=raw.get("numeroCompra"),
        processo=raw.get("processo"),
        orgao_nome=orgao.get("razaoSocial") or "Órgão não informado",
        orgao_cnpj=orgao.get("cnpj"),
        unidade_compradora=unidade.get("nomeUnidade"),
        municipio=unidade.get("municipioNome"),
        estado=unidade.get("ufSigla"),
        codigo_ibge=str(unidade.get("codigoIbge")) if unidade.get("codigoIbge") else None,
        modalidade_id=raw.get("modalidadeId"),
        modalidade_nome=raw.get("modalidadeNome") or "Não informada",
        objeto=raw.get("objetoCompra") or "",
        informacao_complementar=raw.get("informacaoComplementar"),
        valor_estimado=raw.get("valorTotalEstimado"),
        data_publicacao=raw.get("dataPublicacaoPncp"),
        data_abertura=raw.get("dataAberturaProposta"),
        data_encerramento=raw.get("dataEncerramentoProposta"),
        situacao=raw.get("situacaoCompraNome") or "Publicada",
        link_oficial=link_oficial,
        fonte="PNCP",
    )


async def buscar_contratacoes_pncp(
    data_inicial: Optional[str] = None,
    data_final: Optional[str] = None,
    codigo_modalidade: Optional[int] = None,
    uf: Optional[str] = None,
    codigo_municipio_ibge: Optional[str] = None,
    cnpj_orgao: Optional[str] = None,
    pagina: int = 1,
    tamanho_pagina: int = 20,
) -> Tuple[int, List[Licitacao]]:
    """Consulta contratações publicadas no PNCP."""
    if not data_final:
        data_final = datetime.now().strftime("%Y%m%d")
    if not data_inicial:
        data_inicial = (datetime.now() - timedelta(days=30)).strftime("%Y%m%d")

    # API do PNCP exige tamanhoPagina >= 10
    tamanho_pagina = max(10, min(tamanho_pagina, 50))

    params: Dict[str, Any] = {
        "dataInicial": data_inicial.replace("-", ""),
        "dataFinal": data_final.replace("-", ""),
        "pagina": pagina,
        "tamanhoPagina": tamanho_pagina,
    }
    if codigo_modalidade is not None:
        params["codigoModalidadeContratacao"] = codigo_modalidade
    else:
        # Se não informado, usar 6 (Pregão - Eletrônico) como padrão ou buscar múltiplas modalidades no motor
        params["codigoModalidadeContratacao"] = 6

    if uf:
        params["uf"] = uf.upper()
    if codigo_municipio_ibge:
        params["codigoMunicipioIbge"] = codigo_municipio_ibge
    if cnpj_orgao:
        params["cnpj"] = "".join(filter(str.isdigit, cnpj_orgao))

    cache_key = f"pncp_pub_{sorted(params.items())}"
    cached = _get_cache(cache_key)
    if cached is not None:
        return cached

    url = f"{PNCP_BASE_URL}/contratacoes/publicacao"
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(
            url,
            params=params,
            headers={"Accept": "application/json", "User-Agent": "RadarLicitacoes/1.0"},
        )
        if resp.status_code == 204:
            return 0, []
        resp.raise_for_status()
        payload = resp.json()

    total = payload.get("totalRegistros", 0)
    raw_list = payload.get("data") or []
    licitacoes = [_normalize_pncp_item(item) for item in raw_list]
    result = (total, licitacoes)
    _set_cache(cache_key, result)
    return result


async def buscar_itens_pncp(cnpj: str, ano: int, sequencial: int) -> List[LicitacaoItem]:
    """Busca os itens de uma contratação específica no PNCP."""
    cnpj_limpo = "".join(filter(str.isdigit, cnpj))
    cache_key = f"pncp_itens_{cnpj_limpo}_{ano}_{sequencial}"
    cached = _get_cache(cache_key)
    if cached is not None:
        return cached

    url = f"{PNCP_CORE_URL}/orgaos/{cnpj_limpo}/compras/{ano}/{sequencial}/itens"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            url,
            params={"pagina": 1, "tamanhoPagina": 50},
            headers={"Accept": "application/json", "User-Agent": "RadarLicitacoes/1.0"},
        )
        if resp.status_code in (204, 404):
            return []
        resp.raise_for_status()
        raw_items = resp.json()
        if isinstance(raw_items, dict):
            raw_items = raw_items.get("data") or []

    itens: List[LicitacaoItem] = []
    for item in raw_items:
        itens.append(
            LicitacaoItem(
                numero_item=item.get("numeroItem"),
                descricao=item.get("descricao") or "",
                quantidade=item.get("quantidade"),
                unidade_medida=item.get("unidadeMedida"),
                valor_unitario_estimado=item.get("valorUnitarioEstimado"),
                valor_total_estimado=item.get("valorTotal"),
                codigo_catmat_catser=str(item.get("codigoItem")) if item.get("codigoItem") else None,
            )
        )
    _set_cache(cache_key, itens)
    return itens


async def buscar_documentos_pncp(cnpj: str, ano: int, sequencial: int) -> List[LicitacaoDocumento]:
    """Busca os documentos anexos (edital, termo de referência, etc.) no PNCP."""
    cnpj_limpo = "".join(filter(str.isdigit, cnpj))
    cache_key = f"pncp_docs_{cnpj_limpo}_{ano}_{sequencial}"
    cached = _get_cache(cache_key)
    if cached is not None:
        return cached

    url = f"{PNCP_CORE_URL}/orgaos/{cnpj_limpo}/compras/{ano}/{sequencial}/arquivos"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            url,
            headers={"Accept": "application/json", "User-Agent": "RadarLicitacoes/1.0"},
        )
        if resp.status_code in (204, 404):
            return []
        resp.raise_for_status()
        raw_docs = resp.json()
        if isinstance(raw_docs, dict):
            raw_docs = raw_docs.get("data") or []

    docs: List[LicitacaoDocumento] = []
    for doc in raw_docs:
        seq_doc = doc.get("sequencialDocumento")
        doc_url = doc.get("url") or (
            f"{PNCP_CORE_URL}/orgaos/{cnpj_limpo}/compras/{ano}/{sequencial}/arquivos/{seq_doc}"
            if seq_doc
            else ""
        )
        docs.append(
            LicitacaoDocumento(
                titulo=doc.get("titulo") or "Documento anexo",
                tipo=doc.get("tipoDocumentoNome"),
                url=doc_url,
                data_publicacao=doc.get("dataPublicacaoPncp"),
            )
        )
    _set_cache(cache_key, docs)
    return docs
