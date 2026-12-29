import asyncio
from datetime import datetime
import re
import unicodedata
from typing import Dict, List, Optional
from ..connectors.pncp import buscar_contratacoes_pncp
from ..database import buscar_licitacoes_locais, salvar_licitacoes
from ..models import ConsultaNacionalResponse, Licitacao

# Mapeamento oficial de modalidades PNCP
MODALIDADES_PNCP: Dict[int, str] = {
    1: "Leilão - Eletrônico",
    2: "Diálogo Competitivo",
    3: "Concurso",
    4: "Concorrência - Eletrônica",
    5: "Concorrência - Presencial",
    6: "Pregão - Eletrônico",
    7: "Pregão - Presencial",
    8: "Dispensa de Licitação",
    9: "Inexigibilidade",
    10: "Manifestação de Interesse",
    11: "Pré-qualificação",
    12: "Credenciamento",
    13: "Leilão - Presencial",
}

# Dicionário de sinônimos e termos relacionados para pesquisa inteligente
SINONIMOS: Dict[str, List[str]] = {
    "computador": ["informatica", "microcomputador", "notebook", "desktop", "estacao de trabalho", "tecnologia da informacao"],
    "notebook": ["computador", "informatica", "laptop", "microcomputador"],
    "informatica": ["computador", "notebook", "impressora", "periferico", "tecnologia da informacao"],
    "cimento": ["construcao", "material de construcao", "argamassa", "concreto", "obra"],
    "areia": ["construcao", "material de construcao", "brita", "agregado"],
    "material de construcao": ["cimento", "areia", "brita", "tijolo", "ferragem", "hidraulico", "eletrico"],
    "medicamento": ["farmaceutico", "remedio", "hospitalar", "saude", "insumo"],
    "limpeza": ["higiene", "saneante", "desinfetante", "detergente", "conservacao"],
    "veiculo": ["automovel", "carro", "caminhao", "utilitario", "frota"],
    "alimentacao": ["alimento", "merenda", "genero alimenticio", "refeicao"],
    "mobiliario": ["movel", "mesa", "cadeira", "armario", "escritorio"],
}


def normalizar_texto(texto: str) -> str:
    if not texto:
        return ""
    nfkd = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def expandir_palavras_chave(termo: str) -> List[str]:
    norm = normalizar_texto(termo).strip()
    if not norm:
        return []
    termos = [norm]
    for chave, relacionados in SINONIMOS.items():
        if chave in norm or norm in chave:
            termos.extend(relacionados)
    return list(dict.fromkeys(termos))


async def consultar_nacional(
    palavra_chave: Optional[str] = None,
    ufs: Optional[List[str]] = None,
    codigo_municipio_ibge: Optional[str] = None,
    modalidades: Optional[List[int]] = None,
    situacao: Optional[str] = None,
    valor_min: Optional[float] = None,
    valor_max: Optional[float] = None,
    data_inicial: Optional[str] = None,
    data_final: Optional[str] = None,
    cnpj_orgao: Optional[str] = None,
    pagina: int = 1,
    tamanho_pagina: int = 20,
) -> ConsultaNacionalResponse:
    """Executa consulta nacional combinando filtros no PNCP."""
    ufs_alvo = ufs if ufs else [None]
    mods_alvo = modalidades if modalidades else [6, 8, 4]  # Pregão Eletrônico, Dispensa e Concorrência Eletrônica
    tam_busca = 50 if palavra_chave else tamanho_pagina
    paginas_busca = [1, 2, 3, 4] if (palavra_chave and pagina == 1) else [pagina]

    tarefas = []
    for uf in ufs_alvo[:5]:  # Limita paralelismo para não sobrecarregar a API oficial
        for mod in mods_alvo[:4]:
            for pag in paginas_busca:
                tarefas.append(
                    buscar_contratacoes_pncp(
                        data_inicial=data_inicial,
                        data_final=data_final,
                        codigo_modalidade=mod,
                        uf=uf,
                        codigo_municipio_ibge=codigo_municipio_ibge,
                        cnpj_orgao=cnpj_orgao,
                        pagina=pag,
                        tamanho_pagina=tam_busca,
                    )
                )

    respostas = await asyncio.gather(*tarefas, return_exceptions=True)

    total_estimado = 0
    todas: Dict[str, Licitacao] = {}
    novas_para_salvar: List[Licitacao] = []
    for resp in respostas:
        if isinstance(resp, Exception):
            continue
        tot, lista = resp
        total_estimado += tot
        for lic in lista:
            if lic.id not in todas:
                todas[lic.id] = lic
                novas_para_salvar.append(lic)

    if novas_para_salvar:
        salvar_licitacoes(novas_para_salvar)

    # Complementa com o índice local SQLite (especialmente útil para buscas por palavra-chave)
    locais = buscar_licitacoes_locais(
        ufs=ufs,
        modalidades=modalidades,
        limite=1000 if palavra_chave else 200,
    )
    for lic in locais:
        if lic.id not in todas:
            todas[lic.id] = lic

    resultados = list(todas.values())

    # Filtros locais complementares (palavra-chave com sinônimos, situação, faixa de valor)
    if palavra_chave:
        termos = expandir_palavras_chave(palavra_chave)
        filtrados = []
        for lic in resultados:
            texto_busca = normalizar_texto(
                f"{lic.objeto} {lic.informacao_complementar or ''} {lic.orgao_nome} {lic.numero_compra or ''} {lic.processo or ''}"
            )
            if any(
                (re.search(rf"\b{re.escape(t)}\b", texto_busca) if len(t) <= 4 else (t in texto_busca))
                for t in termos
            ):
                filtrados.append(lic)
        resultados = filtrados

    if situacao:
        sit_norm = normalizar_texto(situacao)
        resultados = [lic for lic in resultados if sit_norm in normalizar_texto(lic.situacao)]
    else:
        # Por padrão, exibe apenas editais abertos / em vigor para concorrência
        agora_iso = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        situacoes_encerradas = ("suspens", "anulad", "revogad", "encerrad", "fracassad", "desert", "cancelad")
        abertos = []
        for lic in resultados:
            sit_n = normalizar_texto(lic.situacao)
            if any(s in sit_n for s in situacoes_encerradas):
                continue
            if lic.data_encerramento and lic.data_encerramento[:19] < agora_iso:
                continue
            abertos.append(lic)
        resultados = abertos

    if valor_min is not None:
        resultados = [lic for lic in resultados if (lic.valor_estimado or 0) >= valor_min]

    if valor_max is not None:
        resultados = [lic for lic in resultados if (lic.valor_estimado or 0) <= valor_max]

    # Ordenar por data de publicação mais recente
    resultados.sort(key=lambda x: x.data_publicacao or "", reverse=True)

    return ConsultaNacionalResponse(
        total=len(resultados) if palavra_chave or situacao or valor_min or valor_max else max(total_estimado, len(resultados)),
        pagina=pagina,
        tamanho_pagina=tamanho_pagina,
        resultados=resultados[:tamanho_pagina],
    )


async def indexar_pncp_background() -> int:
    """Coleta lotes recentes do PNCP e persiste no SQLite para buscas rápidas por palavra-chave."""
    total_salvo = 0
    for mod in (6, 8, 4, 9):
        for pag in range(1, 5):
            try:
                _, lista = await buscar_contratacoes_pncp(
                    codigo_modalidade=mod,
                    pagina=pag,
                    tamanho_pagina=50,
                )
                if lista:
                    total_salvo += salvar_licitacoes(lista)
            except Exception:
                continue
    return total_salvo
