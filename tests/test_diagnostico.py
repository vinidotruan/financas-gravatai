"""Registro de diagnóstico: eventos, log, dumps e fechamento por etapa."""
from __future__ import annotations

import json
from datetime import datetime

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
