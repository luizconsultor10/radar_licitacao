from backend.app.models import EmpresaPerfil, Licitacao
from backend.app.services.radar_ia import calcular_compatibilidade


def _lic(objeto: str, estado: str = "PA", valor: float = 50000.0) -> Licitacao:
    return Licitacao(
        id="TEST-1",
        orgao_nome="Órgão Teste",
        modalidade_nome="Pregão - Eletrônico",
        objeto=objeto,
        estado=estado,
        valor_estimado=valor,
        situacao="Divulgada no PNCP",
    )


def test_cnae_nao_da_falso_positivo_com_palavras_genericas():
    emp = EmpresaPerfil(
        cnpj="21309326000175",
        razao_social="COLARES INDUSTRIA E COMERCIO LTDA",
        cnae_principal="1412601",
        cnae_principal_descricao="Confecção de peças de vestuário, exceto roupas íntimas",
        estados_atuacao=["PA"],
    )
    # Licitação totalmente sem relação, mas que contém "serviços", "comércio", "peças"
    lic_sem_relacao = _lic("Contratação de serviços de manutenção de veículos com fornecimento de peças automotivas")
    op_ruim = calcular_compatibilidade(emp, lic_sem_relacao)
    assert op_ruim.compatibilidade_percentual <= 15

    # Licitação realmente relacionada ao CNAE (vestuário)
    lic_vestuario = _lic("Aquisição de peças de vestuário e uniformes escolares")
    op_boa = calcular_compatibilidade(emp, lic_vestuario)
    assert op_boa.compatibilidade_percentual >= 50


def test_produtos_match_e_nao_match():
    emp = EmpresaPerfil(
        cnpj="00000000000191",
        razao_social="Empresa Teste",
        produtos=["cimento", "areia"],
        estados_atuacao=["PA"],
    )
    op_boa = calcular_compatibilidade(emp, _lic("Aquisição de cimento e material de construção"))
    op_ruim = calcular_compatibilidade(emp, _lic("Aquisição de medicamentos hospitalares"))
    assert op_boa.compatibilidade_percentual >= 50
    assert op_ruim.compatibilidade_percentual <= 15


def test_servicos_match_e_nao_match():
    emp = EmpresaPerfil(
        cnpj="21309326000175",
        razao_social="COLARES INDUSTRIA E COMERCIO LTDA",
        cnae_principal="1412601",
        cnae_principal_descricao="Confecção de peças de vestuário, exceto roupas íntimas",
        servicos=["inteligência artificial"],
        estados_atuacao=["PA"],
    )
    op_boa = calcular_compatibilidade(emp, _lic("Contratação de solução de inteligência artificial para atendimento"))
    op_ruim = calcular_compatibilidade(emp, _lic("Prestação de serviços de limpeza e conservação predial"))
    assert op_boa.compatibilidade_percentual >= 50
    assert op_ruim.compatibilidade_percentual <= 15
