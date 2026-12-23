import json
import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional
import httpx
from .models import EmpresaPerfil, Licitacao, Usuario, UsuarioCreate

DB_PATH = (
    Path("/tmp/radar_licitacoes.db")
    if os.getenv("VERCEL")
    else Path(__file__).resolve().parent.parent / "radar_licitacoes.db"
)
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip()


def _use_supabase() -> bool:
    return bool(SUPABASE_URL and SUPABASE_KEY)


def _sb_headers(prefer: str = "return=representation") -> Dict[str, str]:
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": prefer,
    }


def _sb_request(method: str, table: str, params: Optional[Dict[str, str]] = None, json_data: Any = None, prefer: str = "return=representation") -> Any:
    url = f"{SUPABASE_URL}/rest/v1/{table}"
    with httpx.Client(timeout=15.0, trust_env=False) as client:
        resp = client.request(method, url, headers=_sb_headers(prefer), params=params, json=json_data)
        resp.raise_for_status()
        if resp.status_code == 204 or not resp.text:
            return []
        return resp.json()


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    if _use_supabase():
        return
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS empresas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cnpj TEXT UNIQUE NOT NULL,
                razao_social TEXT NOT NULL,
                nome_fantasia TEXT,
                situacao_cadastral TEXT,
                cnae_principal TEXT,
                cnae_principal_descricao TEXT,
                cnaes_secundarios TEXT,
                natureza_juridica TEXT,
                municipio TEXT,
                estado TEXT,
                endereco TEXT,
                produtos TEXT,
                servicos TEXT,
                categorias TEXT,
                marcas TEXT,
                codigos_catmat TEXT,
                codigos_catser TEXT,
                estados_atuacao TEXT,
                municipios_atuacao TEXT,
                valor_minimo REAL,
                valor_maximo REAL,
                capacidade_fornecimento TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS licitacoes (
                id TEXT PRIMARY KEY,
                numero_compra TEXT,
                processo TEXT,
                orgao_nome TEXT NOT NULL,
                orgao_cnpj TEXT,
                unidade_compradora TEXT,
                municipio TEXT,
                estado TEXT,
                codigo_ibge TEXT,
                modalidade_id INTEGER,
                modalidade_nome TEXT NOT NULL,
                objeto TEXT NOT NULL,
                informacao_complementar TEXT,
                valor_estimado REAL,
                data_publicacao TEXT,
                data_abertura TEXT,
                data_encerramento TEXT,
                situacao TEXT NOT NULL,
                link_oficial TEXT,
                fonte TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_lic_estado ON licitacoes(estado)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_lic_modalidade ON licitacoes(modalidade_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_lic_pub ON licitacoes(data_publicacao DESC)")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                telefone TEXT,
                senha_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'cliente',
                ativo INTEGER NOT NULL DEFAULT 1,
                cnpj_vinculado TEXT,
                plano TEXT NOT NULL DEFAULT 'Profissional',
                valor_mensal REAL NOT NULL DEFAULT 197.0,
                status_pagamento TEXT NOT NULL DEFAULT 'trial',
                proximo_vencimento TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO usuarios (nome, email, senha_hash, role, ativo, plano, valor_mensal, status_pagamento)
            VALUES ('Administrador Master', 'master@radarlicitacoes.com.br', 'master123', 'master', 1, 'Master', 0.0, 'pago')
            """
        )
        conn.commit()


def _row_to_empresa(row: sqlite3.Row) -> EmpresaPerfil:
    return EmpresaPerfil(
        id=row["id"],
        cnpj=row["cnpj"],
        razao_social=row["razao_social"],
        nome_fantasia=row["nome_fantasia"],
        situacao_cadastral=row["situacao_cadastral"],
        cnae_principal=row["cnae_principal"],
        cnae_principal_descricao=row["cnae_principal_descricao"],
        cnaes_secundarios=json.loads(row["cnaes_secundarios"] or "[]"),
        natureza_juridica=row["natureza_juridica"],
        municipio=row["municipio"],
        estado=row["estado"],
        endereco=row["endereco"],
        produtos=json.loads(row["produtos"] or "[]"),
        servicos=json.loads(row["servicos"] or "[]"),
        categorias=json.loads(row["categorias"] or "[]"),
        marcas=json.loads(row["marcas"] or "[]"),
        codigos_catmat=json.loads(row["codigos_catmat"] or "[]"),
        codigos_catser=json.loads(row["codigos_catser"] or "[]"),
        estados_atuacao=json.loads(row["estados_atuacao"] or "[]"),
        municipios_atuacao=json.loads(row["municipios_atuacao"] or "[]"),
        valor_minimo=row["valor_minimo"],
        valor_maximo=row["valor_maximo"],
        capacidade_fornecimento=row["capacidade_fornecimento"],
    )


def upsert_empresa(empresa: EmpresaPerfil) -> EmpresaPerfil:
    init_db()
    cnpj_limpo = "".join(filter(str.isdigit, empresa.cnpj))
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO empresas (
                cnpj, razao_social, nome_fantasia, situacao_cadastral,
                cnae_principal, cnae_principal_descricao, cnaes_secundarios,
                natureza_juridica, municipio, estado, endereco,
                produtos, servicos, categorias, marcas,
                codigos_catmat, codigos_catser, estados_atuacao,
                municipios_atuacao, valor_minimo, valor_maximo, capacidade_fornecimento
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(cnpj) DO UPDATE SET
                razao_social=excluded.razao_social,
                nome_fantasia=excluded.nome_fantasia,
                situacao_cadastral=excluded.situacao_cadastral,
                cnae_principal=excluded.cnae_principal,
                cnae_principal_descricao=excluded.cnae_principal_descricao,
                cnaes_secundarios=excluded.cnaes_secundarios,
                natureza_juridica=excluded.natureza_juridica,
                municipio=excluded.municipio,
                estado=excluded.estado,
                endereco=excluded.endereco,
                produtos=excluded.produtos,
                servicos=excluded.servicos,
                categorias=excluded.categorias,
                marcas=excluded.marcas,
                codigos_catmat=excluded.codigos_catmat,
                codigos_catser=excluded.codigos_catser,
                estados_atuacao=excluded.estados_atuacao,
                municipios_atuacao=excluded.municipios_atuacao,
                valor_minimo=excluded.valor_minimo,
                valor_maximo=excluded.valor_maximo,
                capacidade_fornecimento=excluded.capacidade_fornecimento,
                updated_at=CURRENT_TIMESTAMP
            """,
            (
                cnpj_limpo,
                empresa.razao_social,
                empresa.nome_fantasia,
                empresa.situacao_cadastral,
                empresa.cnae_principal,
                empresa.cnae_principal_descricao,
                json.dumps(empresa.cnaes_secundarios, ensure_ascii=False),
                empresa.natureza_juridica,
                empresa.municipio,
                empresa.estado,
                empresa.endereco,
                json.dumps(empresa.produtos, ensure_ascii=False),
                json.dumps(empresa.servicos, ensure_ascii=False),
                json.dumps(empresa.categorias, ensure_ascii=False),
                json.dumps(empresa.marcas, ensure_ascii=False),
                json.dumps(empresa.codigos_catmat, ensure_ascii=False),
                json.dumps(empresa.codigos_catser, ensure_ascii=False),
                json.dumps(empresa.estados_atuacao, ensure_ascii=False),
                json.dumps(empresa.municipios_atuacao, ensure_ascii=False),
                empresa.valor_minimo,
                empresa.valor_maximo,
                empresa.capacidade_fornecimento,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM empresas WHERE cnpj = ?", (cnpj_limpo,)).fetchone()
        return _row_to_empresa(row)


def get_empresa_by_cnpj(cnpj: str) -> Optional[EmpresaPerfil]:
    init_db()
    cnpj_limpo = "".join(filter(str.isdigit, cnpj))
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM empresas WHERE cnpj = ?", (cnpj_limpo,)).fetchone()
        return _row_to_empresa(row) if row else None


def list_empresas() -> List[EmpresaPerfil]:
    init_db()
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM empresas ORDER BY updated_at DESC").fetchall()
        return [_row_to_empresa(r) for r in rows]


def _row_to_licitacao(row: sqlite3.Row) -> Licitacao:
    return Licitacao(
        id=row["id"],
        numero_compra=row["numero_compra"],
        processo=row["processo"],
        orgao_nome=row["orgao_nome"],
        orgao_cnpj=row["orgao_cnpj"],
        unidade_compradora=row["unidade_compradora"],
        municipio=row["municipio"],
        estado=row["estado"],
        codigo_ibge=row["codigo_ibge"],
        modalidade_id=row["modalidade_id"],
        modalidade_nome=row["modalidade_nome"],
        objeto=row["objeto"],
        informacao_complementar=row["informacao_complementar"],
        valor_estimado=row["valor_estimado"],
        data_publicacao=row["data_publicacao"],
        data_abertura=row["data_abertura"],
        data_encerramento=row["data_encerramento"],
        situacao=row["situacao"],
        link_oficial=row["link_oficial"],
        fonte=row["fonte"],
    )


def salvar_licitacoes(licitacoes: List[Licitacao]) -> int:
    if not licitacoes:
        return 0
    if _use_supabase():
        return 0
    init_db()
    with get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO licitacoes (
                id, numero_compra, processo, orgao_nome, orgao_cnpj,
                unidade_compradora, municipio, estado, codigo_ibge,
                modalidade_id, modalidade_nome, objeto, informacao_complementar,
                valor_estimado, data_publicacao, data_abertura, data_encerramento,
                situacao, link_oficial, fonte
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                situacao=excluded.situacao,
                valor_estimado=COALESCE(excluded.valor_estimado, licitacoes.valor_estimado),
                data_abertura=COALESCE(excluded.data_abertura, licitacoes.data_abertura),
                data_encerramento=COALESCE(excluded.data_encerramento, licitacoes.data_encerramento),
                updated_at=CURRENT_TIMESTAMP
            """,
            [
                (
                    l.id,
                    l.numero_compra,
                    l.processo,
                    l.orgao_nome,
                    l.orgao_cnpj,
                    l.unidade_compradora,
                    l.municipio,
                    l.estado,
                    l.codigo_ibge,
                    l.modalidade_id,
                    l.modalidade_nome,
                    l.objeto,
                    l.informacao_complementar,
                    l.valor_estimado,
                    l.data_publicacao,
                    l.data_abertura,
                    l.data_encerramento,
                    l.situacao,
                    l.link_oficial,
                    l.fonte,
                )
                for l in licitacoes
            ],
        )
        conn.commit()
    return len(licitacoes)


def contar_licitacoes() -> int:
    if _use_supabase():
        rows = _sb_request("GET", "licitacoes", params={"select": "id", "limit": "1000"})
        return len(rows)
    init_db()
    with get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) as total FROM licitacoes").fetchone()
        return int(row["total"]) if row else 0


def buscar_licitacoes_locais(
    ufs: Optional[List[str]] = None,
    modalidades: Optional[List[int]] = None,
    limite: int = 500,
) -> List[Licitacao]:
    if _use_supabase():
        return []
    init_db()
    clauses = []
    params: List[object] = []

    if ufs:
        placeholders = ",".join("?" for _ in ufs)
        clauses.append(f"UPPER(estado) IN ({placeholders})")
        params.extend(u.upper() for u in ufs)

    if modalidades:
        placeholders = ",".join("?" for _ in modalidades)
        clauses.append(f"modalidade_id IN ({placeholders})")
        params.extend(modalidades)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"SELECT * FROM licitacoes {where_sql} ORDER BY data_publicacao DESC LIMIT ?"
    params.append(limite)

    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [_row_to_licitacao(r) for r in rows]


def _row_to_usuario(row: sqlite3.Row) -> Usuario:
    return Usuario(
        id=row["id"],
        nome=row["nome"],
        email=row["email"],
        telefone=row["telefone"],
        role=row["role"],
        ativo=bool(row["ativo"]),
        cnpj_vinculado=row["cnpj_vinculado"],
        plano=row["plano"],
        valor_mensal=row["valor_mensal"],
        status_pagamento=row["status_pagamento"],
        proximo_vencimento=row["proximo_vencimento"],
    )


def autenticar_usuario(email: str, senha: str) -> Optional[Usuario]:
    identificador = email.strip()
    if _use_supabase():
        rows = _sb_request(
            "GET",
            "usuarios",
            params={
                "or": f"(email.eq.{identificador.lower()},nome.ilike.{identificador})",
                "ativo": "eq.true",
                "limit": "1",
            },
        )
        if not rows:
            return None
        row = rows[0]
        if row.get("senha_hash") != senha:
            return None
        return Usuario(**row)

    init_db()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM usuarios WHERE (LOWER(email) = LOWER(?) OR LOWER(nome) = LOWER(?)) AND senha_hash = ? AND ativo = 1",
            (identificador, identificador, senha),
        ).fetchone()
        return _row_to_usuario(row) if row else None


def listar_usuarios() -> List[Usuario]:
    if _use_supabase():
        rows = _sb_request("GET", "usuarios", params={"order": "id.desc"})
        return [Usuario(**r) for r in rows]

    init_db()
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM usuarios ORDER BY id DESC").fetchall()
        return [_row_to_usuario(r) for r in rows]


def upsert_usuario(dados: UsuarioCreate) -> Usuario:
    cnpj_limpo = "".join(filter(str.isdigit, dados.cnpj_vinculado)) if dados.cnpj_vinculado else None
    email_final = (
        dados.email.strip().lower()
        if dados.email and dados.email.strip()
        else f"{dados.nome.strip().lower().replace(' ', '.')}@usuario.local"
    )
    if _use_supabase():
        rows = _sb_request(
            "POST",
            "usuarios",
            params={"on_conflict": "email"},
            prefer="resolution=merge-duplicates,return=representation",
            json_data={
                "nome": dados.nome,
                "email": email_final,
                "telefone": dados.telefone,
                "senha_hash": dados.senha,
                "role": dados.role,
                "ativo": dados.ativo,
                "cnpj_vinculado": cnpj_limpo,
                "plano": dados.plano,
                "valor_mensal": dados.valor_mensal,
                "status_pagamento": dados.status_pagamento,
                "proximo_vencimento": dados.proximo_vencimento,
            },
        )
        return Usuario(**rows[0])

    init_db()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO usuarios (
                nome, email, telefone, senha_hash, role, ativo,
                cnpj_vinculado, plano, valor_mensal, status_pagamento, proximo_vencimento
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(email) DO UPDATE SET
                nome=excluded.nome,
                telefone=excluded.telefone,
                role=excluded.role,
                ativo=excluded.ativo,
                cnpj_vinculado=excluded.cnpj_vinculado,
                plano=excluded.plano,
                valor_mensal=excluded.valor_mensal,
                status_pagamento=excluded.status_pagamento,
                proximo_vencimento=excluded.proximo_vencimento,
                updated_at=CURRENT_TIMESTAMP
            """,
            (
                dados.nome,
                email_final,
                dados.telefone,
                dados.senha,
                dados.role,
                1 if dados.ativo else 0,
                cnpj_limpo,
                dados.plano,
                dados.valor_mensal,
                dados.status_pagamento,
                dados.proximo_vencimento,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM usuarios WHERE email = ?", (dados.email.strip().lower(),)).fetchone()
        return _row_to_usuario(row)


def atualizar_status_usuario(usuario_id: int, ativo: bool, status_pagamento: str) -> Optional[Usuario]:
    if _use_supabase():
        rows = _sb_request(
            "PATCH",
            "usuarios",
            params={"id": f"eq.{usuario_id}"},
            json_data={"ativo": ativo, "status_pagamento": status_pagamento},
        )
        return Usuario(**rows[0]) if rows else None

    init_db()
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE usuarios
            SET ativo = ?, status_pagamento = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (1 if ativo else 0, status_pagamento, usuario_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return _row_to_usuario(row) if row else None


def alterar_senha_usuario(usuario_id: int, nova_senha: str) -> bool:
    if _use_supabase():
        rows = _sb_request(
            "PATCH",
            "usuarios",
            params={"id": f"eq.{usuario_id}"},
            json_data={"senha_hash": nova_senha},
        )
        return len(rows) > 0

    init_db()
    with get_connection() as conn:
        cur = conn.execute(
            "UPDATE usuarios SET senha_hash = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (nova_senha, usuario_id),
        )
        conn.commit()
        return cur.rowcount > 0


def atualizar_dados_usuario(
    usuario_id: int, nome: str, email: str, telefone: Optional[str] = None
) -> Optional[Usuario]:
    if _use_supabase():
        rows = _sb_request(
            "PATCH",
            "usuarios",
            params={"id": f"eq.{usuario_id}"},
            json_data={"nome": nome.strip(), "email": email.strip().lower(), "telefone": telefone},
        )
        return Usuario(**rows[0]) if rows else None

    init_db()
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE usuarios
            SET nome = ?, email = ?, telefone = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (nome.strip(), email.strip().lower(), telefone, usuario_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return _row_to_usuario(row) if row else None


def recuperar_senha_por_email(email: str) -> bool:
    email_limpo = email.strip().lower()
    if _use_supabase():
        rows = _sb_request(
            "GET",
            "usuarios",
            params={"email": f"eq.{email_limpo}", "select": "id,email", "limit": "1"},
        )
        if not rows:
            return False
        with httpx.Client(timeout=15.0, trust_env=False) as client:
            client.post(
                f"{SUPABASE_URL}/auth/v1/recover",
                headers=_sb_headers(),
                json={"email": email_limpo},
            )
        return True

    init_db()
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM usuarios WHERE LOWER(email) = ?", (email_limpo,)).fetchone()
        return row is not None
