"""Registro de diagnóstico: o que deu errado em cada etapa (coleta, processar, conferir, publicar).

Cada execução de etapa tem uma pasta em `config.DIAG` com `execucao.json`, `eventos.jsonl`, o log da
etapa, os CSV das linhas que causaram o problema e as respostas inesperadas das fontes. Tudo que é
gravado passa por `sem_documento`: CPF nunca aparece, nem mascarado. Falha ao gravar diagnóstico vira
um `print` e nunca interrompe a etapa.
"""
from __future__ import annotations

import csv
import io
import json
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path

from . import config
from .sensivel import sem_documento

ETAPAS = ("coleta", "processar", "conferir", "publicar")
LIMITE_RESPOSTA = 1_000_000
LIMITE_ARQUIVO = 5_000_000
LIMITE_PUBLICADO = 50_000_000
DIAS = 30
EVENTOS_NO_INDICE = 50

_atual: ContextVar[Execucao | None] = ContextVar("diagnostico_atual", default=None)


def agora() -> datetime:
    return config.agora()


def _iso(quando: datetime) -> str:
    """Hora local da cidade (sem fuso) como ISO com o deslocamento do fuso."""
    return quando.replace(tzinfo=config.fuso()).isoformat(timespec="seconds")


def _commit_atual() -> str | None:
    if os.environ.get("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"][:7]
    try:
        from .consultas import _commit
        c = _commit()
        return c[:7] if c else None
    except Exception:  # noqa: BLE001
        return None


def _url_actions() -> str | None:
    env = os.environ
    if env.get("GITHUB_SERVER_URL") and env.get("GITHUB_REPOSITORY") and env.get("GITHUB_RUN_ID"):
        return f"{env['GITHUB_SERVER_URL']}/{env['GITHUB_REPOSITORY']}/actions/runs/{env['GITHUB_RUN_ID']}"
    return None


def _cortar_texto(texto: str, limite: int) -> tuple[bytes, bool]:
    """UTF-8 com no máximo `limite` bytes; True se cortou."""
    corpo = texto.encode("utf-8")
    if len(corpo) <= limite:
        return corpo, False
    return corpo[:limite].decode("utf-8", errors="ignore").encode("utf-8"), True


class Execucao:
    """Uma execução de etapa. Nasce aberta (`fim` e `situacao` nulos em execucao.json) e fecha em `fechar`."""

    def __init__(self, etapa: str):
        self.etapa = etapa
        self.ativa = True
        try:
            self.dir, self.id = self._criar_pasta(etapa)
        except Exception as e:  # noqa: BLE001 (sem pasta, a etapa roda sem diagnóstico)
            print(f"  aviso: não criei a pasta de diagnóstico ({e}); a etapa segue sem registro")
            self.ativa = False
            self.dir, self.id = config.DIAG / "_indisponivel", f"{self._inicio.strftime('%Y-%m-%dT%H%M%S')}-{etapa}"
        self.meta: dict = {
            "id": self.id, "etapa": etapa, "inicio": _iso(self._inicio), "fim": None, "situacao": None,
            "commit": _commit_atual(), "url_actions": _url_actions(), "descricoes": {},
        }
        self._erros = 0
        self._eventos = 0
        self._gravar_meta()

    def _criar_pasta(self, etapa: str) -> tuple[Path, str]:
        self._inicio = agora()
        base = f"{self._inicio.strftime('%Y-%m-%dT%H%M%S')}-{etapa}"
        config.DIAG.mkdir(parents=True, exist_ok=True)
        n = 1
        while True:
            nome = base if n == 1 else f"{base}-{n}"
            try:
                (config.DIAG / nome).mkdir()
                return config.DIAG / nome, nome
            except FileExistsError:
                n += 1

    @classmethod
    def _reabrir(cls, pasta: Path) -> Execucao:
        """Uma execução deixada aberta por outro processo (timeout, cancelamento)."""
        ex = cls.__new__(cls)
        ex.ativa = True
        ex.dir, ex.id = pasta, pasta.name
        ex.meta = json.loads((pasta / "execucao.json").read_text(encoding="utf-8"))
        ex.meta.setdefault("descricoes", {})
        ex.etapa = ex.meta["etapa"]
        ex._erros = ex._eventos = 0
        return ex

    def _gravar_meta(self) -> None:
        if not self.ativa:
            return
        try:
            (self.dir / "execucao.json").write_text(
                json.dumps(self.meta, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            print(f"  aviso: não gravei o diagnóstico ({e})")

    def registrar(self, tipo: str, codigo: str, mensagem: str, *, fonte: str | None = None,
                  passo: str | None = None, quantidade: int | None = None,
                  arquivo: str | None = None) -> dict:
        evento = {
            "quando": _iso(agora()), "etapa": self.etapa, "passo": passo, "fonte": fonte, "tipo": tipo,
            "codigo": codigo, "mensagem": sem_documento(mensagem), "quantidade": quantidade,
            "arquivo": arquivo,
        }
        self._eventos += 1
        if tipo == "erro":
            self._erros += 1
        if not self.ativa:
            return evento
        try:
            with open(self.dir / "eventos.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(evento, ensure_ascii=False) + "\n")
        except Exception as e:  # noqa: BLE001
            print(f"  aviso: não gravei o diagnóstico ({e})")
        return evento

    def dump_csv(self, nome: str, linhas: list[dict], *, descricao: str | None = None) -> str:
        arquivo = f"{nome}.csv"
        if not self.ativa:
            return arquivo
        try:
            colunas: list[str] = []
            for linha in linhas:
                colunas += [c for c in linha if c not in colunas]
            saida = io.StringIO()
            w = csv.writer(saida, lineterminator="\n")
            w.writerow(colunas)
            for linha in linhas:
                w.writerow([sem_documento("" if linha.get(c) is None else str(linha.get(c))) for c in colunas])
            corpo, cortou = _cortar_texto(saida.getvalue(), LIMITE_ARQUIVO)
            (self.dir / arquivo).write_bytes(corpo)
            if descricao:
                self.meta["descricoes"][arquivo] = sem_documento(descricao)
                self._gravar_meta()
            if cortou:
                self.registrar("aviso", "diagnostico.arquivo_cortado",
                               f"{arquivo} passou de {LIMITE_ARQUIVO} bytes e foi cortado", arquivo=arquivo)
        except Exception as e:  # noqa: BLE001
            print(f"  aviso: não gravei {arquivo} ({e})")
        return arquivo

    def resposta(self, nome: str, corpo: bytes, tipo_conteudo: str | None, *,
                 descricao: str | None = None) -> str | None:
        """Guarda o corpo de uma resposta inesperada. Binário não é guardado: devolve None."""
        if not self.ativa:
            return None
        try:
            tipo = (tipo_conteudo or "").split(";")[0].strip().lower()
            if "json" in tipo:
                ext = "json"
            elif "html" in tipo:
                ext = "html"
            elif tipo.startswith("text/") or tipo.endswith("xml") or (not tipo and b"\x00" not in corpo[:1024]):
                ext = "txt"
            else:
                return None
            arquivo = f"{nome}.{ext}"
            texto = sem_documento(corpo.decode("utf-8", errors="replace"))
            dados, cortou = _cortar_texto(texto, LIMITE_RESPOSTA)
            (self.dir / arquivo).write_bytes(dados)
            if descricao:
                self.meta["descricoes"][arquivo] = sem_documento(descricao)
                self._gravar_meta()
            if cortou:
                self.registrar("aviso", "diagnostico.arquivo_cortado",
                               f"{arquivo} passou de {LIMITE_RESPOSTA} bytes e foi cortado", arquivo=arquivo)
            return arquivo
        except Exception as e:  # noqa: BLE001
            print(f"  aviso: não gravei a resposta {nome} ({e})")
            return None

    def fechar(self, parou: bool) -> dict:
        self.meta["fim"] = _iso(agora())
        self.meta["situacao"] = "falhou" if parou else ("com_problemas" if self._eventos else "ok")
        self._gravar_meta()
        return self.meta


class _Tee:
    """Espelha um fluxo no log da etapa, mascarando documento linha a linha."""

    def __init__(self, original, log):
        self.original, self.log, self.resto = original, log, ""

    def write(self, texto):
        n = self.original.write(texto)
        try:
            self.resto += texto
            *linhas, self.resto = self.resto.split("\n")
            for linha in linhas:
                self.log.write(sem_documento(linha) + "\n")
            self.log.flush()
        except Exception:  # noqa: BLE001 (o log nunca derruba a etapa)
            pass
        return n

    def finalizar(self):
        if self.resto:
            self.log.write(sem_documento(self.resto) + "\n")
            self.resto = ""

    def __getattr__(self, nome):
        return getattr(self.original, nome)


def _parada(exc: BaseException) -> bool:
    return not (isinstance(exc, SystemExit) and exc.code in (0, None))


@contextmanager
def execucao(etapa: str) -> Iterator[Execucao]:
    ex = Execucao(etapa)
    token = _atual.set(ex)
    out, err = sys.stdout, sys.stderr
    log = None
    tees: list[_Tee] = []
    try:
        if not ex.ativa:
            raise OSError("diagnóstico indisponível")
        log = open(ex.dir / f"{etapa}.log", "a", encoding="utf-8")
        tees = [_Tee(out, log), _Tee(err, log)]
        sys.stdout, sys.stderr = tees
    except Exception as e:  # noqa: BLE001
        print(f"  aviso: não gravei o log ({e})")
    parou = False
    try:
        yield ex
    except BaseException as exc:
        if _parada(exc):
            parou = True
            if not ex._erros:
                msg = f"{type(exc).__name__}: {exc}" if not isinstance(exc, SystemExit) \
                    else f"saiu com código {exc.code}"
                ex.registrar("erro", f"{etapa}.parou", f"A etapa {etapa} parou ({msg})")
        raise
    finally:
        sys.stdout, sys.stderr = out, err
        try:
            for t in tees:
                t.finalizar()
            if log:
                log.close()
        except Exception as e:  # noqa: BLE001 (o log nunca impede o fechamento)
            print(f"  aviso: não fechei o log ({e})")
        try:
            ex.fechar(parou)
        finally:
            _atual.reset(token)


def atual() -> Execucao | None:
    return _atual.get()


def registrar(tipo: str, codigo: str, mensagem: str, **campos) -> dict | None:
    """Registra na execução atual; sem execução, só imprime."""
    ex = atual()
    if ex is None:
        print(f"  {tipo}: {mensagem}")
        return None
    return ex.registrar(tipo, codigo, mensagem, **campos)


def fechar_abertas(motivo: str) -> list[str]:
    """Fecha como `falhou` as execuções que ficaram abertas (timeout, cancelamento)."""
    fechadas: list[str] = []
    if not config.DIAG.is_dir():
        return fechadas
    for pasta in sorted(config.DIAG.iterdir()):
        try:
            if not (pasta / "execucao.json").is_file():
                continue
            ex = Execucao._reabrir(pasta)
            if ex.meta.get("fim") is not None:
                continue
            ex.registrar("erro", f"{ex.etapa}.interrompida", motivo)
            ex.fechar(parou=True)
            fechadas.append(ex.id)
        except Exception as e:  # noqa: BLE001
            print(f"  aviso: não fechei {pasta.name} ({e})")
    return fechadas
