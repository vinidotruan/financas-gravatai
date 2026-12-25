"""Linha de comando: slf coletar | atualizar | diario | servir | status"""
from __future__ import annotations

import argparse
import socket
import sys
import traceback

COLETORES = ("transferegov", "siconfi", "pncp", "camara", "congresso", "tce")


def _coletar(fontes) -> list[tuple[str, Exception]]:
    import httpx

    from . import diagnostico
    from .coletores import camara, congresso, pncp, siconfi, tce, transferegov
    mods = {"transferegov": transferegov, "siconfi": siconfi, "pncp": pncp, "camara": camara,
            "congresso": congresso, "tce": tce}
    falhas: list[tuple[str, Exception]] = []
    with diagnostico.execucao("coleta") as ex:
        for nome in fontes:
            print(f"Coletando {nome}…")
            try:
                mods[nome].coletar()
            except Exception as e:  # uma fonte falhar não para as outras
                falhas.append((nome, e))
                print(f"  {nome} falhou: {e}")
                traceback.print_exc(limit=2)
                try:
                    arquivo = None
                    if isinstance(e, httpx.HTTPStatusError):
                        arquivo = ex.resposta(f"{nome}-resposta", e.response.content,
                                              e.response.headers.get("content-type"),
                                              descricao=f"Corpo da resposta que fez {nome} falhar")
                    mensagem = f"{type(e).__name__}: {e}"[:300] + "; vale a coleta anterior"
                    diagnostico.registrar("erro", "coleta.fonte_falhou", mensagem, fonte=nome, arquivo=arquivo)
                except Exception as erro:  # noqa: BLE001 (o diagnóstico nunca para as outras fontes)
                    print(f"  aviso: não registrei a falha de {nome} no diagnóstico ({erro})")
    return falhas


def coletar(fontes) -> list[str]:
    return [nome for nome, _ in _coletar(fontes)]


def _fonte_fora_do_ar(erro: Exception) -> bool:
    """Erro de rede, tempo ou HTTP: a fonte não respondeu, não é bug de código nem dado inválido."""
    import ssl

    import httpx
    return isinstance(erro, (httpx.HTTPError, TimeoutError, ConnectionError, ssl.SSLError))


def _ip_local() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "IP-do-Mac"


def main(argv=None):
    p = argparse.ArgumentParser(prog="slf", description="Finanças municipais: coleta, sinais e painel")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("coletar", help="baixa os dados das fontes")
    c.add_argument("fontes", nargs="*", help=", ".join(COLETORES) + " (padrão: todas)")
    a = sub.add_parser("atualizar", help="monta o banco e roda as regras de sinal")
    a.add_argument("--forcar", action="store_true", help="troca o banco mesmo com teste falhando")
    a.add_argument("--proveniencia", metavar="CAMINHO",
                   help="refaz uma publicação: usa as coletas do proveniencia.json dela, conferindo o sha256 (D43)")
    a.add_argument("--exigir-fontes", action="store_true",
                   help="sai com erro se alguma fonte obrigatória estiver sem coleta (depois de trocar o banco)")
    sub.add_parser("fontes-faltantes",
                   help="lista as fontes obrigatórias sem nenhuma coleta boa (vazio: todas prontas)")
    sub.add_parser("diario", help="coletar tudo e atualizar (o que o agendamento roda)")
    s = sub.add_parser("servir", help="sobe a API e a tela pro celular")
    s.add_argument("--host", default="0.0.0.0")
    s.add_argument("--porta", type=int, default=8765)
    sub.add_parser("status", help="mostra a última coleta de cada fonte e os sinais")
    e = sub.add_parser("exportar", help="grava um JSON por rota da API, para o site estático")
    e.add_argument("--modo", choices=("publico", "privado"), default="publico",
                   help="publico (padrão): o que pode ir para a internet")
    e.add_argument("--saida", default="site/data", help="pasta de saída (padrão: site/data)")
    po = sub.add_parser("podar", help="apaga coletas antigas de data/raw, mantendo as N últimas boas de cada fonte")
    po.add_argument("--manter", type=int, default=3)
    pc = sub.add_parser("pacote", help="tabelas tratadas em Parquet, modo público, para dados abertos (D43)")
    pc.add_argument("--saida", default="pacote-aberto", help="pasta de saída (padrão: pacote-aberto)")
    cf = sub.add_parser("conferir", help="procura dado sensível nos JSON exportados, antes de publicar (D40)")
    cf.add_argument("--pasta", default="site/data", help="pasta exportada (padrão: site/data)")
    cf.add_argument("--liberados", default="config/sensivel-liberados.yaml",
                    help="falsos positivos aprovados, pela chave (padrão: config/sensivel-liberados.yaml)")
    r = sub.add_parser("revisao-publica", help="gera config/revisao-publica.json (sem notas) para publicar")
    r.add_argument("--saida", default="config/revisao-publica.json")
    d = sub.add_parser("diagnostico", help="registro de diagnóstico das etapas")
    ds = d.add_subparsers(dest="sub", required=True)
    dr = ds.add_parser("registrar", help="abre, registra um evento e fecha uma execução")
    dr.add_argument("--etapa", required=True, choices=("coleta", "processar", "conferir", "publicar"))
    dr.add_argument("--tipo", required=True, choices=("erro", "aviso"))
    dr.add_argument("--codigo", required=True)
    dr.add_argument("--mensagem", required=True)
    dr.add_argument("--fonte")
    dp = ds.add_parser("publicar", help="grava o índice e os arquivos que passam na conferência")
    dp.add_argument("--saida", required=True)
    dp.add_argument("--liberados", default="config/sensivel-liberados.yaml")
    dp.add_argument("--dias", type=int, default=30)
    dd = ds.add_parser("podar", help="apaga as execuções de mais de 30 dias")
    dd.add_argument("--dias", type=int, default=30)
    df = ds.add_parser("fechar-abertas", help="fecha como falhou as execuções que ficaram abertas")
    df.add_argument("--motivo", required=True)
    args = p.parse_args(argv)

    if args.cmd == "coletar":
        invalidas = set(args.fontes) - set(COLETORES)
        if invalidas:
            p.error(f"fonte desconhecida: {', '.join(invalidas)}")
        falhas = _coletar(args.fontes or COLETORES)
        if not falhas:
            sys.exit(0)
        reais = [(nome, erro) for nome, erro in falhas if not _fonte_fora_do_ar(erro)]
        for nome, erro in reais:
            print(f"  erro de código ou dado inválido em {nome}: {type(erro).__name__}: {erro}", file=sys.stderr)
        sys.exit(1 if reais else 75)  # 75 (EX_TEMPFAIL): só fonte fora do ar; 1: erro de verdade
    if args.cmd == "fontes-faltantes":
        from .processar import fontes_faltantes
        print(" ".join(fontes_faltantes()))
    if args.cmd == "atualizar":
        from pathlib import Path

        from .processar import atualizar
        atualizar(forcar=args.forcar, proveniencia=Path(args.proveniencia) if args.proveniencia else None,
                  exigir_fontes=args.exigir_fontes)
    if args.cmd == "diario":
        falhas = coletar(COLETORES)
        from .processar import atualizar
        atualizar()
        if falhas:
            print("Fontes com falha (usadas da coleta anterior):", ", ".join(falhas))
    if args.cmd == "servir":
        import uvicorn
        print(f"No Mac: http://localhost:{args.porta}")
        print(f"No celular, na mesma rede: http://{_ip_local()}:{args.porta}")
        uvicorn.run("slf.api:app", host=args.host, port=args.porta)
    if args.cmd == "exportar":
        from pathlib import Path

        from .exportar import exportar
        contagem = exportar(Path(args.saida), args.modo)
        print(f"Exportado em {args.saida} (modo {args.modo}): "
              + ", ".join(f"{k} {v}" for k, v in sorted(contagem.items())))
    if args.cmd == "podar":
        from .raw import podar
        removidas = podar(args.manter)
        print(f"{len(removidas)} coletas antigas apagadas de data/raw "
              f"(mantidas as {args.manter} últimas boas por fonte)")
    if args.cmd == "pacote":
        from pathlib import Path

        from .pacote import montar_pacote
        linhas = montar_pacote(Path(args.saida))
        print(f"Pacote em {args.saida}: {len(linhas)} tabelas, {sum(linhas.values())} linhas")
    if args.cmd == "conferir":
        from pathlib import Path

        from . import diagnostico
        from .sensivel import conferir, ler_liberados
        with diagnostico.execucao("conferir"):
            achados = conferir(Path(args.pasta), ler_liberados(Path(args.liberados)))
            for a in achados:
                print(f"{a.regra}: {a.arquivo} {a.caminho} (chave {a.chave}) …{a.trecho}…")
                diagnostico.registrar("erro", "conferir.dado_sensivel",
                                      f"{a.regra} em {a.arquivo} {a.caminho}: …{a.trecho}…")
            print(f"{len(achados)} trechos parecem dado sensível em {args.pasta}." if achados
                  else f"Nada parece dado sensível em {args.pasta}.")
            sys.exit(1 if achados else 0)
    if args.cmd == "revisao-publica":
        from pathlib import Path

        from .config import DATA
        from .exportar import revisao_publica
        n = revisao_publica(DATA / "revisao.json", Path(args.saida))
        print(f"{args.saida}: {n} sinais confirmados ou encaminhados (sem notas)")
    if args.cmd == "diagnostico":
        from . import diagnostico
        if args.sub == "registrar":
            ex = diagnostico.Execucao(args.etapa)
            ex.registrar(args.tipo, args.codigo, args.mensagem, fonte=args.fonte)
            ex.fechar(parou=args.tipo == "erro")
        elif args.sub == "publicar":
            from pathlib import Path

            from .sensivel import ler_liberados
            indice = diagnostico.publicar(Path(args.saida), ler_liberados(Path(args.liberados)), args.dias)
            print(f"Diagnóstico publicado em {args.saida}: {len(indice['execucoes'])} execuções")
        elif args.sub == "podar":
            removidas = diagnostico.podar(args.dias)
            print(f"{len(removidas)} execuções de diagnóstico apagadas (mais de {args.dias} dias)")
        else:
            ids = diagnostico.fechar_abertas(args.motivo)
            print(f"{len(ids)} execuções abertas fechadas" + (": " + ", ".join(ids) if ids else ""))
    if args.cmd == "status":
        import duckdb

        from .config import DB
        if not DB.exists():
            print("Banco ainda não existe. Rode: slf diario")
            return
        con = duckdb.connect(str(DB), read_only=True)
        for f in con.execute("select fonte, coletado_em, linhas from core.fonte order by 1").fetchall():
            print(f"{f[0]:<14} última coleta boa: {f[1] or 'nunca'}  ({f[2]} linhas)")
        print()
        for r in con.execute("""select r.id, r.nome, count(*) filter (where o.ativo),
                                       count(*) filter (where o.ativo and o.status = 'novo')
                                from sinais.regra r left join sinais.ocorrencia o on o.regra_id = r.id
                                group by 1, 2 order by 1""").fetchall():
            print(f"{r[0]}  {r[1]:<40} {r[2]:>4} ativos  {r[3]:>4} novos")
        for e in con.execute("select * from sinais.erro").fetchall():
            print(f"Regra {e[0]} falhou: {e[1]}")


if __name__ == "__main__":
    main()
