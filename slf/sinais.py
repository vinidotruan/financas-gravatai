"""Motor de sinais: cada regra é um YAML com SQL e com o texto que a tela mostra."""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
import yaml

from . import diagnostico
from .config import REGRAS, REVISAO, agora

CAMPOS_REGRA = ["id", "nome", "versao", "area", "severidade", "base_legal", "limiar",
                "pode_ser_normal_se", "como_verificar", "fontes", "sql"]
# Opcionais, só para a tela: "observado" diz o que é o valor observado ({rotulo, formato}) e
# "resumo" é a frase do que foi visto, com campos da evidência: "{transferido|brl} em {prazo|data}".
# Formatos: brl, pct (fração vira %), dias, data, int, texto.
CAMPOS_TELA = ["observado", "resumo"]


def carregar_regras() -> list[dict]:
    regras = []
    for arq in sorted(REGRAS.glob("*.yaml")):
        r = yaml.safe_load(arq.read_text(encoding="utf-8"))
        faltando = [c for c in CAMPOS_REGRA if c not in r]
        if faltando:
            raise ValueError(f"{arq.name}: faltam os campos {faltando}")
        regras.append(r)
    return regras


def ler_revisao() -> dict:
    try:
        return json.loads(REVISAO.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def status_revisado(rev: dict, valor_agora) -> str:
    """O status que a revisão dá a um sinal: o que a pessoa marcou, menos o descartado cujo valor
    observado mudou desde o descarte, que volta a "novo" (D17). Vale no banco e na API (que aplica a
    revisão na hora, sem esperar o atualizar)."""
    status = rev.get("status", "novo")
    valor_rev = rev.get("valor")
    if status == "descartado" and valor_rev is not None and valor_agora is not None \
            and abs(valor_agora - valor_rev) > max(0.01, abs(valor_rev) * 0.001):
        return "novo"
    return status


def _avisar_falha(regra_id: str, erro: Exception) -> None:
    """Erro no diagnóstico da execução. O diagnóstico nunca derruba o processar: se der erro, vira print."""
    try:
        diagnostico.registrar(
            "erro", "regra.falhou",
            f"regra {regra_id} falhou; os casos dela ficam como estavam na publicação anterior: {str(erro)[:300]}",
            passo="regras")
    except Exception as e:  # noqa: BLE001
        print(f"  aviso: não registrei a falha da regra {regra_id} no diagnóstico ({e})")


def _manter_do_anterior(con, falharam: list[str]) -> None:
    """Regra que falhou: os casos dela vêm do banco anterior como estavam (o ativo segue ativo), e
    sinais.erro guarda desde quando valem: a data de referência da última vez em que a regra rodou."""
    marcas = ", ".join("?" * len(falharam))
    con.execute(f"insert into sinais.ocorrencia select a.* from anterior.sinais.ocorrencia a "
                f"where a.regra_id in ({marcas})", falharam)
    try:
        referencia = con.execute("select data from anterior.core.referencia").fetchone()[0]
    except duckdb.Error:
        referencia = None
    for regra_id in falharam:
        try:  # se já vinha mantida, vale a data mais antiga
            ja = con.execute("select desde from anterior.sinais.erro where regra_id = ?", [regra_id]).fetchone()
        except duckdb.Error:  # banco anterior de antes da coluna `desde`
            ja = None
        con.execute("update sinais.erro set desde = ? where regra_id = ?",
                    [ja[0] if ja and ja[0] else referencia, regra_id])


def rodar(con, banco_anterior: Path) -> int:
    # a data de referência das coletas (D43); sem ela (banco montado à mão), a de hoje
    try:
        hoje = con.execute("select data from core.referencia").fetchone()[0]
    except duckdb.CatalogException:
        hoje = agora().date()
    con.execute("create schema if not exists sinais")
    con.execute("""create or replace table sinais.regra (id varchar primary key, nome varchar, versao integer,
        area varchar, severidade varchar, base_legal varchar, limiar varchar, pode_ser_normal_se varchar,
        como_verificar varchar, fontes varchar[], sql varchar, observado json, resumo varchar)""")
    con.execute("""create or replace table sinais.ocorrencia (id varchar primary key, regra_id varchar,
        regra_versao integer, chave varchar, titulo varchar, valor_observado double, evidencia json,
        quando date, primeira_vez date, ultima_vez date, ativo boolean, status varchar, nota varchar)""")
    # desde: data de referência do banco de onde vieram os casos mantidos (nula se não havia banco anterior)
    con.execute("create or replace table sinais.erro (regra_id varchar, mensagem varchar, desde date)")
    falharam: list[str] = []

    for r in carregar_regras():
        con.execute("insert into sinais.regra values (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [r[c] for c in CAMPOS_REGRA]
                    + [json.dumps(r["observado"], ensure_ascii=False) if r.get("observado") else None,
                       r.get("resumo")])
        try:
            con.execute(f"create or replace temp table _r as {r['sql']}")
            con.execute("""insert into sinais.ocorrencia
                select md5(? || '|' || cast(chave as varchar)), ?, ?, cast(chave as varchar), titulo,
                       try_cast(valor_observado as double), to_json(evidencia), try_cast(quando as date),
                       ?, ?, true, 'novo', null
                from _r""", [r["id"], r["id"], r["versao"], hoje, hoje])
        except duckdb.Error as e:
            con.execute("insert into sinais.erro values (?, ?, null)", [r["id"], str(e)])
            falharam.append(r["id"])
            print(f"  regra {r['id']} falhou: {e}")
            _avisar_falha(r["id"], e)

    # histórico: mantém a data da primeira vez e guarda as que sumiram como inativas. Regra que falhou
    # não "sumiu": os casos dela entram antes, como estavam, e por isso ficam fora da cópia de inativas
    if banco_anterior.exists():
        con.execute(f"attach '{banco_anterior}' as anterior (read_only)")
        try:
            con.execute("""update sinais.ocorrencia o set primeira_vez = a.primeira_vez
                           from anterior.sinais.ocorrencia a where a.id = o.id""")
            if falharam:
                _manter_do_anterior(con, falharam)
            con.execute("""insert into sinais.ocorrencia
                           select a.* replace (false as ativo)
                           from anterior.sinais.ocorrencia a
                           where a.id not in (select id from sinais.ocorrencia)
                             and a.regra_id in (select id from sinais.regra)""")
        except duckdb.Error:
            pass  # banco anterior sem sinais
        con.execute("detach anterior")

    # revisão feita na tela: status e nota. Descartado volta a "novo" se o valor mudar.
    for oid, rev in ler_revisao().items():
        atual = con.execute("select valor_observado from sinais.ocorrencia where id = ?", [oid]).fetchone()
        if not atual:
            continue
        status = status_revisado(rev, atual[0])
        con.execute("update sinais.ocorrencia set status = ?, nota = ? where id = ?",
                    [status, rev.get("nota"), oid])

    return con.execute("select count(*) from sinais.ocorrencia where ativo").fetchone()[0]
