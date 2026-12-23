import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_ibge_estados():
    resp = client.get("/api/localidades/estados")
    assert resp.status_code == 200
    estados = resp.json()
    assert len(estados) == 27
    assert any(e["sigla"] == "SP" for e in estados)


def test_consulta_nacional_estados_e_compras_diretas():
    # Testa consulta real em SP e MG com Pregão Eletrônico (6) e Dispensa (8)
    resp = client.get("/api/licitacoes/consulta?ufs=SP&ufs=MG&modalidades=6&modalidades=8&tamanho_pagina=10")
    assert resp.status_code == 200
    data = resp.json()
    assert "resultados" in data
    assert len(data["resultados"]) > 0
    primeiro = data["resultados"][0]
    assert primeiro["fonte"] == "PNCP"
    assert primeiro["orgao_nome"]
    assert primeiro["objeto"]


def test_cadastro_empresa_cnpj_e_radar():
    # 1. Consulta CNPJ real (Banco do Brasil como exemplo público válido)
    resp_cnpj = client.get("/api/empresas/consultar-cnpj/00000000000191")
    assert resp_cnpj.status_code == 200
    emp = resp_cnpj.json()
    assert emp["razao_social"]
    assert emp["cnae_principal"]

    # 2. Complementa com produtos/serviços e salva
    emp["produtos"] = ["computador", "notebook", "impressora", "material de escritorio"]
    emp["servicos"] = ["suporte tecnico", "manutencao"]
    emp["estados_atuacao"] = ["SP", "DF"]
    resp_save = client.post("/api/empresas", json=emp)
    assert resp_save.status_code == 200

    # 3. Executa Radar Inteligente
    resp_radar = client.get("/api/radar/oportunidades/00000000000191?compatibilidade_minima=20")
    assert resp_radar.status_code == 200
    oportunidades = resp_radar.json()
    assert isinstance(oportunidades, list)
    if oportunidades:
        op = oportunidades[0]
        assert "compatibilidade_percentual" in op
        assert "justificativas" in op
        assert len(op["justificativas"]) > 0
