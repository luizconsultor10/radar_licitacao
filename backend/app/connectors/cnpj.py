from typing import Dict, List
import httpx
from ..models import EmpresaPerfil


async def consultar_cnpj_oficial(cnpj: str) -> EmpresaPerfil:
    """Consulta dados cadastrais públicos de um CNPJ via BrasilAPI."""
    cnpj_limpo = "".join(filter(str.isdigit, cnpj))
    if len(cnpj_limpo) != 14:
        raise ValueError("CNPJ deve conter exatamente 14 dígitos numéricos.")

    url = f"https://brasilapi.com.br/api/cnpj/v1/{cnpj_limpo}"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url, headers={"User-Agent": "RadarLicitacoes/1.0"})
        if resp.status_code == 404:
            raise ValueError(f"CNPJ {cnpj_limpo} não encontrado na base pública.")
        resp.raise_for_status()
        data = resp.json()

    cnaes_sec: List[Dict[str, str]] = []
    for item in data.get("cnaes_secundarios") or []:
        if item.get("codigo"):
            cnaes_sec.append(
                {
                    "codigo": str(item.get("codigo")),
                    "descricao": item.get("descricao") or "",
                }
            )

    logradouro = data.get("logradouro") or ""
    numero = data.get("numero") or ""
    bairro = data.get("bairro") or ""
    cep = data.get("cep") or ""
    endereco_completo = ", ".join(p for p in [f"{logradouro} {numero}".strip(), bairro, f"CEP {cep}" if cep else ""] if p)

    return EmpresaPerfil(
        cnpj=cnpj_limpo,
        razao_social=data.get("razao_social") or "",
        nome_fantasia=data.get("nome_fantasia") or data.get("razao_social") or "",
        situacao_cadastral=data.get("descricao_situacao_cadastral") or "",
        cnae_principal=str(data.get("cnae_fiscal")) if data.get("cnae_fiscal") else None,
        cnae_principal_descricao=data.get("cnae_fiscal_descricao") or "",
        cnaes_secundarios=cnaes_sec,
        natureza_juridica=data.get("natureza_juridica") or "",
        municipio=data.get("municipio") or "",
        estado=data.get("uf") or "",
        endereco=endereco_completo,
        estados_atuacao=[data.get("uf")] if data.get("uf") else [],
    )
