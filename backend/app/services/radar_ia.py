from typing import List, Tuple
from ..models import AnaliseEditalResponse, EmpresaPerfil, Licitacao, Oportunidade
from .pesquisa import expandir_palavras_chave, normalizar_texto


# Palavras genéricas de descrições de CNAE que não devem gerar match isolado
_CNAE_STOPWORDS = {
    "comercio", "varejista", "atacadista", "industria", "servicos", "servico",
    "prestacao", "atividades", "atividade", "exceto", "outros", "outras",
    "geral", "pecas", "artigos", "produtos", "materiais", "fabricacao",
    "producao", "aluguel", "locacao", "representacao", "agenciamento",
    "desenvolvimento", "consultoria", "suporte", "gestao", "administracao",
}


def _classificar_nivel(percentual: int) -> str:
    if percentual >= 85:
        return "Muito alta compatibilidade"
    if percentual >= 70:
        return "Alta compatibilidade"
    if percentual >= 50:
        return "Boa compatibilidade"
    if percentual >= 30:
        return "Compatibilidade moderada"
    return "Baixa compatibilidade"


def calcular_compatibilidade(empresa: EmpresaPerfil, licitacao: Licitacao) -> Oportunidade:
    """Calcula a compatibilidade comercial entre o perfil da empresa e uma licitação."""
    texto_lic = normalizar_texto(
        f"{licitacao.objeto} {licitacao.informacao_complementar or ''} "
        + " ".join(item.descricao for item in licitacao.itens)
    )

    pontos = 0
    justificativas: List[str] = []
    produtos_match: List[str] = []
    pontos_atencao: List[str] = []

    # 1. Correspondência de Produtos e Serviços (até 45 pontos)
    itens_empresa = empresa.produtos + empresa.servicos + empresa.categorias
    for item in itens_empresa:
        termos = expandir_palavras_chave(item)
        if any(t in texto_lic for t in termos):
            produtos_match.append(item)

    if produtos_match:
        pts_prod = min(65, 50 + len(produtos_match) * 15)
        pontos += pts_prod
        justificativas.append(
            f"Correspondência direta com produtos/serviços cadastrados: {', '.join(produtos_match[:4])}."
        )

    # 2. Correspondência de CNAE principal e secundários (até 25 pontos)
    cnaes_textos = []
    if empresa.cnae_principal_descricao:
        cnaes_textos.append(empresa.cnae_principal_descricao)
    for sec in empresa.cnaes_secundarios:
        if sec.get("descricao"):
            cnaes_textos.append(sec["descricao"])

    cnae_match = False
    for desc in cnaes_textos:
        palavras_cnae = [
            p
            for p in normalizar_texto(desc).replace(",", " ").replace(";", " ").split()
            if len(p) > 4 and p not in _CNAE_STOPWORDS
        ]
        for p in palavras_cnae:
            termos_cnae = expandir_palavras_chave(p)
            if any(t in texto_lic for t in termos_cnae):
                cnae_match = True
                break
        if cnae_match:
            break

    if cnae_match:
        pontos += 35
        justificativas.append("A atividade econômica (CNAE) da empresa é relacionada ao objeto da contratação.")

    # 3. Localização / Região atendida (bônus de até 20 pontos apenas se houver match comercial)
    tem_match_comercial = bool(produtos_match or cnae_match)
    if tem_match_comercial:
        if not empresa.estados_atuacao or (
            licitacao.estado and licitacao.estado.upper() in [e.upper() for e in empresa.estados_atuacao]
        ):
            pontos += 20
            if licitacao.estado:
                justificativas.append(
                    f"O órgão contratante está localizado em estado atendido pela empresa ({licitacao.estado})."
                )
        else:
            pontos_atencao.append(f"Licitação em {licitacao.estado}, fora dos estados de atuação informados.")
    else:
        if licitacao.estado and empresa.estados_atuacao and licitacao.estado.upper() in [
            e.upper() for e in empresa.estados_atuacao
        ]:
            pontos += 10

    # 4. Faixa de valor de interesse (bônus de até 15 pontos apenas se houver match comercial)
    if tem_match_comercial:
        if licitacao.valor_estimado is not None:
            dentro_min = empresa.valor_minimo is None or licitacao.valor_estimado >= empresa.valor_minimo
            dentro_max = empresa.valor_maximo is None or licitacao.valor_estimado <= empresa.valor_maximo
            if dentro_min and dentro_max:
                pontos += 15
                justificativas.append("O valor estimado está dentro da faixa de interesse configurada.")
            else:
                pontos_atencao.append("Valor estimado fora da faixa de interesse configurada no perfil.")
        else:
            pontos += 10  # Neutro quando não informado

    # 5. Códigos CATMAT/CATSER (bônus até 10 pontos, limitado a 100)
    codigos_empresa = set(empresa.codigos_catmat + empresa.codigos_catser)
    codigos_lic = {item.codigo_catmat_catser for item in licitacao.itens if item.codigo_catmat_catser}
    if codigos_empresa and codigos_lic and (codigos_empresa & codigos_lic):
        pontos += 10
        justificativas.append("Códigos CATMAT/CATSER coincidem com os itens da contratação.")

    if not tem_match_comercial and not (codigos_empresa and codigos_lic and (codigos_empresa & codigos_lic)):
        pontos = min(pontos, 15)

    percentual = max(0, min(100, pontos))
    if not justificativas:
        justificativas.append("Compatibilidade avaliada apenas por critérios gerais de localização/modalidade.")

    pontos_atencao.append("Verificar integralmente as exigências de habilitação jurídica, fiscal e técnica no edital oficial.")

    return Oportunidade(
        licitacao=licitacao,
        compatibilidade_percentual=percentual,
        nivel_compatibilidade=_classificar_nivel(percentual),
        justificativas=justificativas,
        produtos_correspondentes=list(dict.fromkeys(produtos_match)),
        pontos_atencao=pontos_atencao,
        documentos_exigidos=[doc.titulo for doc in licitacao.documentos],
    )


def gerar_analise_edital(licitacao: Licitacao) -> AnaliseEditalResponse:
    """Gera análise estruturada com base exclusivamente nos dados disponíveis da licitação."""
    itens_principais = [
        f"{item.descricao} (Qtd: {item.quantidade or 'N/I'} {item.unidade_medida or ''})".strip()
        for item in licitacao.itens[:10]
    ]
    if not itens_principais:
        itens_principais = ["Itens detalhados não disponibilizados na listagem resumida; consultar edital anexo."]

    prazos = []
    if licitacao.data_publicacao:
        prazos.append(f"Publicação: {licitacao.data_publicacao}")
    if licitacao.data_abertura:
        prazos.append(f"Abertura das propostas: {licitacao.data_abertura}")
    if licitacao.data_encerramento:
        prazos.append(f"Encerramento das propostas: {licitacao.data_encerramento}")
    if not prazos:
        prazos.append("Datas não informadas na fonte; verificar documento oficial.")

    requisitos = [
        "Regularidade fiscal, trabalhista e jurídica conforme Lei 14.133/2021.",
        "Qualificação técnica e econômico-financeira conforme especificado no Termo de Referência.",
    ]

    alertas = []
    if licitacao.situacao and "suspens" in normalizar_texto(licitacao.situacao):
        alertas.append("ATENÇÃO: Esta contratação consta como SUSPENSA na fonte oficial.")
    if not licitacao.documentos:
        alertas.append("Nenhum documento anexo listado via API; acesse o link oficial do órgão.")

    return AnaliseEditalResponse(
        licitacao_id=licitacao.id,
        resumo_objeto=licitacao.objeto,
        itens_principais=itens_principais,
        requisitos_habilitacao=requisitos,
        prazos_e_entrega=prazos,
        alertas=alertas,
    )
