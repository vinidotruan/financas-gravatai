"""Registro de diagnóstico: eventos, log, dumps e fechamento por etapa."""
from __future__ import annotations

import json
from datetime import datetime, timedelta

import pytest

from slf import cli, config, diagnostico


def _eventos(ex):
    return [json.loads(linha) for linha in (ex.dir / "eventos.jsonl").read_text().splitlines()]


def test_execucao_grava_eventos_e_fecha_com_problemas():
    with diagnostico.execucao("coleta") as ex:
        diagnostico.registrar("aviso", "pncp.compra_falhou", "3 compras não vieram", fonte="pncp", quantidade=3)
        print("Coletando pncp…")
    meta = json.loads((ex.dir / "execucao.json").read_text())
    assert meta["situacao"] == "com_problemas" and meta["etapa"] == "coleta" and meta["fim"]
    assert meta["inicio"].endswith("-03:00")
    eventos = _eventos(ex)
    assert eventos[0]["codigo"] == "pncp.compra_falhou" and eventos[0]["etapa"] == "coleta"
    assert "Coletando pncp" in (ex.dir / "coleta.log").read_text()


def test_excecao_fecha_como_falhou_e_propaga():
    with pytest.raises(SystemExit):
        with diagnostico.execucao("processar") as ex:
            raise SystemExit(1)
    meta = json.loads((ex.dir / "execucao.json").read_text())
    assert meta["situacao"] == "falhou"
    assert _eventos(ex)[0]["codigo"] == "processar.parou"


def test_parou_nao_duplica_quando_ja_ha_erro():
    with pytest.raises(RuntimeError):
        with diagnostico.execucao("processar") as ex:
            diagnostico.registrar("erro", "processar.regra", "a regra R03 falhou")
            raise RuntimeError("boom")
    assert [e["codigo"] for e in _eventos(ex)] == ["processar.regra"]
    assert json.loads((ex.dir / "execucao.json").read_text())["situacao"] == "falhou"


def test_saida_zero_nao_e_parada():
    with pytest.raises(SystemExit):
        with diagnostico.execucao("conferir") as ex:
            raise SystemExit(0)
    assert json.loads((ex.dir / "execucao.json").read_text())["situacao"] == "ok"


def test_sem_evento_fecha_ok():
    with diagnostico.execucao("publicar") as ex:
        pass
    meta = json.loads((ex.dir / "execucao.json").read_text())
    assert meta["situacao"] == "ok"
    assert not (ex.dir / "eventos.jsonl").exists()


def test_execucao_aberta_tem_fim_e_situacao_nulos():
    ex = diagnostico.Execucao("coleta")
    meta = json.loads((ex.dir / "execucao.json").read_text())
    assert meta["fim"] is None and meta["situacao"] is None and meta["id"] == ex.id


def test_mesmo_segundo_ganha_sufixo(monkeypatch):
    monkeypatch.setattr(config, "agora", lambda: datetime(2026, 11, 20, 6, 10, 3))
    a, b = diagnostico.Execucao("coleta"), diagnostico.Execucao("coleta")
    assert a.id == "2026-11-20T061003-coleta" and b.id == "2026-11-20T061003-coleta-2"
    assert b.dir.name.endswith("-2")


def test_cpf_nunca_inteiro_no_evento_no_csv_e_no_log():
    with diagnostico.execucao("coleta") as ex:
        diagnostico.registrar("erro", "x.y", "contrato do 123.456.789-01 falhou")
        nome = ex.dump_csv("linhas", [{"doc": "123.456.789-01", "n": 1}], descricao="linhas com problema")
        print("linha com 123.456.789-01")
    assert "123.456.789-01" not in (ex.dir / "eventos.jsonl").read_text()
    assert "[CPF omitido]" in (ex.dir / "eventos.jsonl").read_text()
    assert "123.456.789-01" not in (ex.dir / nome).read_text()
    assert "[CPF omitido]" in (ex.dir / nome).read_text()
    log = (ex.dir / "coleta.log").read_text()
    assert "123.456.789-01" not in log and "[CPF omitido]" in log
    meta = json.loads((ex.dir / "execucao.json").read_text())
    assert meta["descricoes"] == {"linhas.csv": "linhas com problema"}


def test_resposta_corta_em_1mb_e_ignora_binario():
    ex = diagnostico.Execucao("coleta")
    nome = ex.resposta("pncp-erro", b"<p>" + b"a" * 2_000_000, "text/html; charset=utf-8", descricao="corpo do erro")
    assert nome == "pncp-erro.html"
    assert 0 < (ex.dir / nome).stat().st_size <= 1_000_000
    assert _eventos(ex)[0]["codigo"] == "diagnostico.arquivo_cortado"
    assert ex.resposta("foto", b"\x89PNG", "image/png") is None
    assert not (ex.dir / "foto.bin").exists() and not (ex.dir / "foto.png").exists()
    assert ex.resposta("ruim", b"ol\xe1", "text/plain") == "ruim.txt"
    assert "�" in (ex.dir / "ruim.txt").read_text(encoding="utf-8")


def test_fechar_abertas_marca_interrompida():
    ex = diagnostico.Execucao("coleta")  # aberta e nunca fechada, como num timeout
    assert diagnostico.fechar_abertas("o job terminou com cancelled") == [ex.id]
    meta = json.loads((ex.dir / "execucao.json").read_text())
    assert meta["situacao"] == "falhou" and meta["fim"]
    ev = _eventos(ex)[0]
    assert ev["codigo"] == "coleta.interrompida" and ev["mensagem"] == "o job terminou com cancelled"
    assert diagnostico.fechar_abertas("de novo") == []


def test_registrar_sem_execucao_so_imprime(capsys):
    assert diagnostico.registrar("aviso", "a.b", "algo aconteceu") is None
    assert "  aviso: algo aconteceu" in capsys.readouterr().out
    assert diagnostico.atual() is None


def test_cli_registrar_erro_fecha_como_falhou():
    cli.main(["diagnostico", "registrar", "--etapa", "publicar", "--tipo", "erro", "--codigo", "publicar.falhou",
              "--mensagem", "deu ruim", "--fonte", "pages"])
    pasta = next(config.DIAG.iterdir())
    meta = json.loads((pasta / "execucao.json").read_text())
    assert meta["etapa"] == "publicar" and meta["situacao"] == "falhou"
    assert json.loads((pasta / "eventos.jsonl").read_text())["fonte"] == "pages"


def test_cli_fechar_abertas(capsys):
    ex = diagnostico.Execucao("processar")
    cli.main(["diagnostico", "fechar-abertas", "--motivo", "cancelado"])
    assert ex.id in capsys.readouterr().out
    assert json.loads((ex.dir / "execucao.json").read_text())["situacao"] == "falhou"


def test_pasta_inacessivel_nao_impede_a_etapa(monkeypatch, tmp_path, capsys):
    arquivo = tmp_path / "arquivo"
    arquivo.write_text("x")
    monkeypatch.setattr(config, "DIAG", arquivo / "diagnostico")  # o pai é um arquivo: mkdir falha
    executou = []
    with diagnostico.execucao("coleta") as ex:
        diagnostico.registrar("aviso", "a.b", "algo")
        ex.dump_csv("l", [{"a": 1}])
        assert ex.resposta("r", b"x", "text/plain") is None
        executou.append(True)
    assert executou and "não criei a pasta" in capsys.readouterr().out
    assert ex.fechar(False)["situacao"] == "com_problemas"


def test_cli_registrar_com_pasta_inacessivel_nao_quebra(monkeypatch, tmp_path):
    arquivo = tmp_path / "arquivo"
    arquivo.write_text("x")
    monkeypatch.setattr(config, "DIAG", arquivo / "diagnostico")
    cli.main(["diagnostico", "registrar", "--etapa", "coleta", "--tipo", "aviso", "--codigo", "a.b",
              "--mensagem", "m"])


def test_falha_ao_fechar_o_log_nao_troca_a_excecao_nem_deixa_aberta(monkeypatch):
    def quebrado(self):
        raise OSError("disco cheio")
    monkeypatch.setattr(diagnostico._Tee, "finalizar", quebrado)
    with pytest.raises(ValueError, match="original"):
        with diagnostico.execucao("processar") as ex:
            raise ValueError("original")
    meta = json.loads((ex.dir / "execucao.json").read_text())
    assert meta["fim"] and meta["situacao"] == "falhou"


# ===== Índice, publicação e poda =====

def _execucao_em(monkeypatch, quando: datetime, etapa="coleta", eventos=0, dump=None, fechar=True):
    monkeypatch.setattr(config, "agora", lambda: quando)
    ex = diagnostico.Execucao(etapa)
    for i in range(eventos):
        ex.registrar("aviso", "teste.aviso", f"aviso {i}")
    if dump:
        ex.dump_csv("linhas", [{"a": dump}], descricao="linhas de teste")
    if fechar:
        ex.fechar(False)
    return ex


def test_indice_segue_o_contrato(monkeypatch):
    velha = _execucao_em(monkeypatch, datetime(2026, 11, 19, 6, 0, 0), eventos=1)
    nova = _execucao_em(monkeypatch, datetime(2026, 11, 20, 6, 0, 0), etapa="processar", dump="x")
    (nova.dir / "processar.log").write_text("linha\n")
    (nova.dir / "resposta.html").write_text("<p>x</p>")
    monkeypatch.setattr(config, "agora", lambda: datetime(2026, 11, 20, 8, 0, 0))
    idx = diagnostico.indice()
    assert set(idx) == {"gerado_em", "dias", "execucoes"} and idx["dias"] == 30
    assert idx["gerado_em"].endswith("-03:00")
    assert [e["id"] for e in idx["execucoes"]] == [nova.id, velha.id]  # mais nova primeiro
    chaves = {"id", "etapa", "inicio", "fim", "situacao", "commit", "url_actions", "contagem", "eventos", "arquivos"}
    assert set(idx["execucoes"][0]) == chaves
    assert idx["execucoes"][1]["contagem"] == {"erro": 0, "aviso": 1}
    assert len(idx["execucoes"][1]["eventos"]) == 1
    arquivos = {a["nome"]: a for a in idx["execucoes"][0]["arquivos"]}
    assert "execucao.json" not in arquivos
    assert {n: a["tipo"] for n, a in arquivos.items()} == {
        "linhas.csv": "dump", "processar.log": "log", "resposta.html": "resposta"}
    assert arquivos["linhas.csv"]["descricao"] == "linhas de teste"
    assert "descricao" not in arquivos["processar.log"]
    assert arquivos["processar.log"]["bytes"] == 6
    ev = idx["execucoes"][1]["arquivos"][0]
    assert ev == {"nome": "eventos.jsonl", "tipo": "eventos", "bytes": ev["bytes"]}


def test_indice_deixa_de_fora_execucao_aberta(monkeypatch):
    _execucao_em(monkeypatch, datetime(2026, 11, 20, 6, 0, 0), fechar=False)
    assert diagnostico.indice()["execucoes"] == []


def test_indice_corta_em_50_eventos(monkeypatch, tmp_path):
    ex = _execucao_em(monkeypatch, datetime(2026, 11, 20, 6, 0, 0), eventos=60)
    assert len(diagnostico.indice()["execucoes"][0]["eventos"]) == 50
    assert diagnostico.indice()["execucoes"][0]["contagem"]["aviso"] == 60
    idx = diagnostico.publicar(tmp_path / "saida", set())
    assert len(idx["execucoes"][0]["eventos"]) == 50
    assert len((tmp_path / "saida" / ex.id / "eventos.jsonl").read_text().splitlines()) == 60


def test_publicar_retem_arquivo_com_cpf(monkeypatch, tmp_path):
    ex = _execucao_em(monkeypatch, datetime(2026, 11, 20, 6, 0, 0), dump="ok")
    (ex.dir / "coleta.log").write_text("contrato 123.456.789-01 falhou\nsegunda 12345678901\n")
    saida = tmp_path / "saida"
    indice = diagnostico.publicar(saida, set())
    e = indice["execucoes"][0]
    assert "coleta.log" not in {a["nome"] for a in e["arquivos"]}
    assert "linhas.csv" in {a["nome"] for a in e["arquivos"]}
    assert not (saida / e["id"] / "coleta.log").exists() and (saida / e["id"] / "linhas.csv").exists()
    retido = [v for v in e["eventos"] if v["codigo"] == "conferir.arquivo_retido"]
    assert retido and retido[0]["tipo"] == "aviso" and retido[0]["arquivo"] == "coleta.log"
    publicados = [json.dumps(indice)] + [p.read_text() for p in saida.rglob("*") if p.is_file()]
    for texto in publicados:
        assert "123.456.789-01" not in texto and "12345678901" not in texto
    assert json.loads((saida / "indice.json").read_text()) == indice
    assert any("conferir.arquivo_retido" in linha
               for linha in (saida / e["id"] / "eventos.jsonl").read_text().splitlines())


def test_publicar_respeita_a_lista_de_liberados(monkeypatch, tmp_path):
    from slf import sensivel
    ex = _execucao_em(monkeypatch, datetime(2026, 11, 20, 6, 0, 0))
    (ex.dir / "coleta.log").write_text("12345678901\n")
    chave = sensivel.conferir_arquivo(ex.dir / "coleta.log", "coleta.log")[0].chave
    indice = diagnostico.publicar(tmp_path / "saida", {chave})
    assert "coleta.log" in {a["nome"] for a in indice["execucoes"][0]["arquivos"]}


def test_publicar_tira_so_o_evento_com_achado_do_jsonl(monkeypatch, tmp_path):
    ex = _execucao_em(monkeypatch, datetime(2026, 11, 20, 6, 0, 0), eventos=2)
    with open(ex.dir / "eventos.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"tipo": "aviso", "codigo": "x.y", "mensagem": "doc 12345678901"}) + "\n")
    saida = tmp_path / "saida"
    indice = diagnostico.publicar(saida, set())
    codigos = [e["codigo"] for e in indice["execucoes"][0]["eventos"]]
    assert codigos.count("teste.aviso") == 2 and "x.y" not in codigos and "conferir.arquivo_retido" in codigos
    assert "12345678901" not in (saida / ex.id / "eventos.jsonl").read_text()


def test_publicar_sem_pasta_da_indice_vazio(tmp_path):
    assert diagnostico.publicar(tmp_path / "saida", set())["execucoes"] == []
    assert json.loads((tmp_path / "saida" / "indice.json").read_text())["execucoes"] == []


def test_publicar_nao_bloqueia_com_execucao_quebrada(monkeypatch, tmp_path, capsys):
    ruim = _execucao_em(monkeypatch, datetime(2026, 11, 20, 6, 0, 0), dump="x")
    (ruim.dir / "execucao.json").write_text("{quebrado")
    boa = _execucao_em(monkeypatch, datetime(2026, 11, 20, 7, 0, 0), dump="y")
    indice = diagnostico.publicar(tmp_path / "saida", set())
    assert [e["id"] for e in indice["execucoes"]] == [boa.id]


def test_publicar_deixa_de_fora_mais_de_30_dias_e_passa_de_50_mb(monkeypatch, tmp_path):
    agora = datetime(2026, 11, 20, 12, 0, 0)
    _execucao_em(monkeypatch, agora - timedelta(days=31), dump="a" * 880)
    for h in (1, 2, 3):
        _execucao_em(monkeypatch, agora - timedelta(hours=h), dump=f"{h}" * 880)
    monkeypatch.setattr(config, "agora", lambda: agora)
    monkeypatch.setattr(diagnostico, "LIMITE_PUBLICADO", 2_000)
    indice = diagnostico.publicar(tmp_path / "saida", set())
    assert [e["inicio"][11:13] for e in indice["execucoes"]] == ["11", "10"]
    assert sorted(p.name for p in (tmp_path / "saida").iterdir() if p.is_dir()) == [
        e["id"] for e in reversed(indice["execucoes"])]


def test_podar_apaga_so_as_de_mais_de_30_dias(monkeypatch):
    agora = datetime(2026, 11, 20, 12, 0, 0)
    velha = _execucao_em(monkeypatch, agora - timedelta(days=31))
    nova = _execucao_em(monkeypatch, agora - timedelta(days=29))
    monkeypatch.setattr(config, "agora", lambda: agora)
    assert diagnostico.podar() == [velha.dir]
    assert not velha.dir.exists() and nova.dir.exists()


def test_cli_diagnostico_publicar_e_podar(monkeypatch, tmp_path, capsys):
    _execucao_em(monkeypatch, datetime(2026, 11, 20, 6, 0, 0))
    monkeypatch.setattr(config, "agora", lambda: datetime(2026, 11, 20, 8, 0, 0))
    cli.main(["diagnostico", "publicar", "--saida", str(tmp_path / "s"),
              "--liberados", str(tmp_path / "nao-existe.yaml")])
    assert len(json.loads((tmp_path / "s" / "indice.json").read_text())["execucoes"]) == 1
    cli.main(["diagnostico", "podar"])


def test_retencao_nao_publica_chave_json_com_cpf(monkeypatch, tmp_path):
    ex = _execucao_em(monkeypatch, datetime(2026, 11, 20, 6, 0, 0))
    (ex.dir / "resposta.json").write_text(
        json.dumps({"123.456.789-01": "contato 12345678901", "98765432100": ["x"]}), encoding="utf-8")
    saida = tmp_path / "saida"
    indice = diagnostico.publicar(saida, set())
    retido = [e for e in indice["execucoes"][0]["eventos"] if e["codigo"] == "conferir.arquivo_retido"]
    assert retido and "resposta.json" in retido[0]["mensagem"]
    publicados = [json.dumps(indice)] + [p.read_text() for p in saida.rglob("*") if p.is_file()]
    for texto in publicados:
        for proibido in ("123.456.789-01", "12345678901", "98765432100", "456.789", "654.321"):
            assert proibido not in texto
