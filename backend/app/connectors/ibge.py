from typing import Any, Dict, List
import httpx

IBGE_BASE_URL = "https://servicodados.ibge.gov.br/api/v1/localidades"
_ESTADOS_CACHE: List[Dict[str, Any]] = []
_MUNICIPIOS_CACHE: Dict[str, List[Dict[str, Any]]] = {}


async def listar_estados() -> List[Dict[str, Any]]:
    global _ESTADOS_CACHE
    if _ESTADOS_CACHE:
        return _ESTADOS_CACHE

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"{IBGE_BASE_URL}/estados?orderBy=nome")
        resp.raise_for_status()
        data = resp.json()

    _ESTADOS_CACHE = [
        {"id": item["id"], "sigla": item["sigla"], "nome": item["nome"], "regiao": item["regiao"]["nome"]}
        for item in data
    ]
    return _ESTADOS_CACHE


async def listar_municipios_por_uf(uf: str) -> List[Dict[str, Any]]:
    uf_upper = uf.upper()
    if uf_upper in _MUNICIPIOS_CACHE:
        return _MUNICIPIOS_CACHE[uf_upper]

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"{IBGE_BASE_URL}/estados/{uf_upper}/municipios?orderBy=nome")
        resp.raise_for_status()
        data = resp.json()

    municipios = [{"id": str(item["id"]), "nome": item["nome"]} for item in data]
    _MUNICIPIOS_CACHE[uf_upper] = municipios
    return municipios
