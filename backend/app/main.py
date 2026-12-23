import asyncio
import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .connectors.cnpj import consultar_cnpj_oficial
from .connectors.ibge import listar_estados, listar_municipios_por_uf
from .connectors.pncp import buscar_documentos_pncp, buscar_itens_pncp
from .database import (
    alterar_senha_usuario,
    atualizar_dados_usuario,
    atualizar_status_usuario,
    autenticar_usuario,
    buscar_licitacoes_locais,
    contar_licitacoes,
    get_empresa_by_cnpj,
    init_db,
    list_empresas,
    listar_usuarios,
    recuperar_senha_por_email,
    upsert_empresa,
    upsert_usuario,
)
from .models import (
    AnaliseEditalResponse,
    ConsultaNacionalResponse,
    EmpresaPerfil,
    Licitacao,
    LoginRequest,
    LoginResponse,
    Oportunidade,
    Usuario,
    UsuarioCreate,
)
from .services.pesquisa import MODALIDADES_PNCP, consultar_nacional, indexar_pncp_background
from .services.radar_ia import calcular_compatibilidade, gerar_analise_edital

app = FastAPI(
    title="Radar de Licitações Nacional API",
    description="Plataforma nacional de consulta de licitações e Radar Inteligente de Oportunidades.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup() -> None:
    init_db()
    if not os.getenv("VERCEL"):
        asyncio.create_task(indexar_pncp_background())


@app.get("/api/health")
async def health_check():
    try:
        total = contar_licitacoes()
        return {
            "status": "ok",
            "servico": "Radar de Licitações Nacional",
            "licitacoes_indexadas": total,
        }
    except Exception as e:
        return {"status": "erro", "detalhe": f"{type(e).__name__}: {e}"}


@app.get("/api/localidades/estados")
async def get_estados():
    return await listar_estados()


@app.get("/api/localidades/municipios/{uf}")
async def get_municipios(uf: str):
    return await listar_municipios_por_uf(uf)


@app.get("/api/modalidades")
async def get_modalidades():
    return [{"id": k, "nome": v} for k, v in MODALIDADES_PNCP.items()]


@app.get("/api/licitacoes/consulta", response_model=ConsultaNacionalResponse)
async def consulta_nacional_endpoint(
    palavra_chave: Optional[str] = Query(None, description="Produto, serviço, objeto ou palavra-chave"),
    ufs: Optional[List[str]] = Query(None, description="Lista de siglas de estados (ex: SP, MG)"),
    codigo_municipio_ibge: Optional[str] = Query(None),
    modalidades: Optional[List[int]] = Query(None, description="Códigos de modalidade PNCP"),
    situacao: Optional[str] = Query(None),
    valor_min: Optional[float] = Query(None),
    valor_max: Optional[float] = Query(None),
    data_inicial: Optional[str] = Query(None, description="YYYY-MM-DD ou YYYYMMDD"),
    data_final: Optional[str] = Query(None, description="YYYY-MM-DD ou YYYYMMDD"),
    cnpj_orgao: Optional[str] = Query(None),
    pagina: int = Query(1, ge=1),
    tamanho_pagina: int = Query(20, ge=10, le=50),
):
    return await consultar_nacional(
        palavra_chave=palavra_chave,
        ufs=ufs,
        codigo_municipio_ibge=codigo_municipio_ibge,
        modalidades=modalidades,
        situacao=situacao,
        valor_min=valor_min,
        valor_max=valor_max,
        data_inicial=data_inicial,
        data_final=data_final,
        cnpj_orgao=cnpj_orgao,
        pagina=pagina,
        tamanho_pagina=tamanho_pagina,
    )


@app.get("/api/licitacoes/{cnpj}/{ano}/{sequencial}/detalhes")
async def detalhes_licitacao(cnpj: str, ano: int, sequencial: int):
    itens = await buscar_itens_pncp(cnpj, ano, sequencial)
    documentos = await buscar_documentos_pncp(cnpj, ano, sequencial)
    return {"itens": itens, "documentos": documentos}


@app.post("/api/licitacoes/analise-edital", response_model=AnaliseEditalResponse)
async def analisar_edital_endpoint(licitacao: Licitacao):
    return gerar_analise_edital(licitacao)


@app.get("/api/empresas/consultar-cnpj/{cnpj}", response_model=EmpresaPerfil)
async def consultar_cnpj_endpoint(cnpj: str):
    try:
        return await consultar_cnpj_oficial(cnpj)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro ao consultar CNPJ: {e}")


@app.post("/api/empresas", response_model=EmpresaPerfil)
async def salvar_empresa(empresa: EmpresaPerfil):
    return upsert_empresa(empresa)


@app.get("/api/empresas", response_model=List[EmpresaPerfil])
async def listar_empresas_endpoint():
    return list_empresas()


@app.get("/api/empresas/{cnpj}", response_model=EmpresaPerfil)
async def obter_empresa(cnpj: str):
    emp = get_empresa_by_cnpj(cnpj)
    if not emp:
        raise HTTPException(status_code=404, detail="Empresa não encontrada.")
    return emp


@app.get("/api/radar/oportunidades/{cnpj}", response_model=List[Oportunidade])
async def radar_oportunidades(
    cnpj: str,
    compatibilidade_minima: int = Query(30, ge=0, le=100),
    ufs: Optional[List[str]] = Query(None),
):
    empresa = get_empresa_by_cnpj(cnpj)
    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa não cadastrada. Cadastre o perfil primeiro.")

    ufs_busca = ufs or (empresa.estados_atuacao if empresa.estados_atuacao else None)
    consulta = await consultar_nacional(
        ufs=ufs_busca,
        modalidades=[6, 8],
        pagina=1,
        tamanho_pagina=50,
    )
    locais = buscar_licitacoes_locais(ufs=ufs_busca, modalidades=[6, 8, 4, 9], limite=1000)
    candidatas_map = {lic.id: lic for lic in consulta.resultados}
    for lic in locais:
        if lic.id not in candidatas_map:
            candidatas_map[lic.id] = lic

    oportunidades = [calcular_compatibilidade(empresa, lic) for lic in candidatas_map.values()]
    oportunidades = [op for op in oportunidades if op.compatibilidade_percentual >= compatibilidade_minima]
    oportunidades.sort(key=lambda x: x.compatibilidade_percentual, reverse=True)
    return oportunidades[:50]


# ============================================================================
# PAINEL MASTER — GESTÃO DE CLIENTES, COBRANÇAS E ATRIBUIÇÃO DE USUÁRIOS
# ============================================================================


@app.post("/api/master/login", response_model=LoginResponse)
async def login_master_endpoint(payload: LoginRequest):
    user = autenticar_usuario(payload.email, payload.senha)
    if not user:
        raise HTTPException(status_code=401, detail="E-mail ou senha inválidos, ou usuário inativo.")
    return LoginResponse(autenticado=True, usuario=user)


@app.get("/api/master/usuarios", response_model=List[Usuario])
async def listar_usuarios_master():
    return listar_usuarios()


@app.post("/api/master/usuarios", response_model=Usuario)
async def criar_ou_atualizar_usuario_master(payload: UsuarioCreate):
    return upsert_usuario(payload)


@app.patch("/api/master/usuarios/{usuario_id}/status", response_model=Usuario)
async def atualizar_status_usuario_master(
    usuario_id: int,
    ativo: bool = Query(...),
    status_pagamento: str = Query(...),
):
    user = atualizar_status_usuario(usuario_id, ativo, status_pagamento)
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return user


@app.patch("/api/master/usuarios/{usuario_id}/senha")
async def alterar_senha_usuario_master(usuario_id: int, nova_senha: str = Query(..., min_length=3)):
    ok = alterar_senha_usuario(usuario_id, nova_senha)
    if not ok:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return {"ok": True, "mensagem": "Senha atualizada com sucesso."}


@app.put("/api/master/usuarios/{usuario_id}/dados", response_model=Usuario)
async def atualizar_dados_usuario_endpoint(
    usuario_id: int,
    nome: str = Query(...),
    email: str = Query(...),
    telefone: Optional[str] = Query(None),
):
    user = atualizar_dados_usuario(usuario_id, nome, email, telefone)
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return user


@app.post("/api/master/recuperar-senha")
async def recuperar_senha_endpoint(email: str = Query(...)):
    senha_temp = recuperar_senha_por_email(email)
    if not senha_temp:
        raise HTTPException(status_code=404, detail="E-mail não encontrado na base de usuários.")
    return {
        "ok": True,
        "mensagem": f"Senha temporária gerada: {senha_temp}. Altere-a após entrar em Minha Conta.",
    }
