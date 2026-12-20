"""API: privacidade nos dois modos, revisão e as rotas que o front usa."""
from __future__ import annotations

import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from slf.config import REVISAO

CPFS = ("12345678901", "98765432100", "22233344455")  # PF e o CPF no nome dos MEIs, nas fixtures
R08_PF = hashlib.md5(b"R08|89814693000160-2-000002/2024").hexdigest()
R07 = hashlib.md5(b"R07|89814693000160/2024").hexdigest()


@pytest.fixture
def cliente(banco):
    from slf import api

    return TestClient(api.app)


@pytest.fixture
def publico(monkeypatch):
    import slf.api

    monkeypatch.setattr(slf.api, "MODO", "publico")


def _confirmar(*ids):
    REVISAO.write_text(json.dumps({i: {"status": "confirmado", "nota": None, "valor": None} for i in ids}),
                       encoding="utf-8")


@pytest.mark.parametrize("modo", ["privado", "publico"])
def test_cpf_nunca_aparece_inteiro(cliente, monkeypatch, modo):
    import slf.api

    monkeypatch.setattr(slf.api, "MODO", modo)
    _confirmar(R08_PF)
    for rota in ("/api/sinais", f"/api/sinais/{R08_PF}", "/api/contratos", "/api/fornecedores"):
        corpo = cliente.get(rota).text
        for cpf in CPFS:
            assert cpf not in corpo, f"{rota} ({modo}) mostrou um CPF inteiro"


def test_privado_mostra_nome_com_cpf_mascarado(cliente):
    sinal = cliente.get(f"/api/sinais/{R08_PF}").json()
    assert sinal["titulo"].startswith("FULANO DE TAL")
    assert sinal["evidencia"]["fornecedor"] == "***.456.789-**"
    mei = [c for c in cliente.get("/api/contratos").json() if c["sequencial"] == 4][0]
    assert mei["fornecedor_nome"] == "MARIA EXEMPLO ***.654.321-**"


def test_publico_so_mostra_sinal_revisado(cliente, publico):
    assert cliente.get("/api/sinais").json() == []
    assert cliente.get(f"/api/sinais/{R07}").status_code == 404
    _confirmar(R08_PF, R07)
    assert {s["id"] for s in cliente.get("/api/sinais").json()} == {R08_PF, R07}


def test_publico_esconde_pessoa_fisica_e_mei(cliente, publico):
    _confirmar(R08_PF)
    sinal = cliente.get(f"/api/sinais/{R08_PF}").json()
    assert sinal["titulo"] == "Pessoa física · contrato 000002/2024"
    assert sinal["evidencia"]["fornecedor"] == "pessoa física"
    assert sinal["ligacoes"]["contratos"][0]["objeto"] == "objeto omitido (pessoa física)"
    assert "FULANO" not in json.dumps(sinal).upper()  # nem no nome do fornecedor, nem no objeto
    assert "Rua das Flores" not in json.dumps(sinal)

    contratos = {c["sequencial"]: c for c in cliente.get("/api/contratos").json()}
    for seq in (2, 4, 5, 6, 7):  # PF, MEI com CPF no fim, MEI no formato novo, MEI só com o nome
        assert contratos[seq]["fornecedor_nome"] == "pessoa física"
        assert contratos[seq]["fornecedor_ni"] is None
        assert contratos[seq]["objeto"] == "objeto omitido (pessoa física)"
    assert contratos[3]["fornecedor_nome"] == "CONSTRUTORA EXEMPLO SA"
    # buscar pelo nome não confirma quem é a pessoa física
    assert cliente.get("/api/contratos", params={"q": "FULANO"}).json() == []
    assert cliente.get("/api/contratos", params={"q": "transporte"}).json() == []  # nem pelo objeto

    nomes = {f["nome"] for f in cliente.get("/api/fornecedores").json()}
    assert "pessoa física" in nomes
    assert not any(dono in n for n in nomes for dono in ("MARIA", "FULANO", "JOANA", "PEDRO"))


def test_publico_nao_edita(cliente, publico):
    assert cliente.patch(f"/api/sinais/{R07}", json={"status": "confirmado"}).status_code == 403


def test_revisao_no_modo_privado(cliente):
    r = cliente.patch(f"/api/sinais/{R07}", json={"status": "em análise", "nota": "ver justificativas"})
    assert r.status_code == 200
    salvo = json.loads(REVISAO.read_text(encoding="utf-8"))[R07]
    assert salvo["status"] == "em análise" and salvo["valor"] == pytest.approx(0.55)
    assert cliente.get(f"/api/sinais/{R07}").json()["status"] == "em análise"
    assert cliente.patch(f"/api/sinais/{R07}", json={"status": "irregular"}).status_code == 422


def test_rastro_da_emenda(cliente):
    rastro = cliente.get("/api/emendas/2024/12340001/rastro").json()
    assert rastro["codigo"] == "202412340001"
    assert [p["id_plano_acao"] for p in rastro["planos"]] == [1001, 1002]
    assert sum(t["valor"] for t in rastro["transferencias"]) == 600_000
    assert len(rastro["metas"]) == 2


def test_contas(cliente):
    linha = cliente.get("/api/contas").json()["limite_pessoal"][0]
    assert (linha["pct_rcl"], linha["limite_maximo"]) == (40.4, 54.0)


def test_regras_com_contagem_e_texto_da_tela(cliente):
    regras = {r["id"]: r for r in cliente.get("/api/regras").json()}
    assert regras["R08"]["ativos"] == 2 and regras["R02"]["ativos"] == 1
    assert regras["R03"]["observado"] == {"rotulo": "Transferido sem prestação de contas", "formato": "brl"}
    assert "{prazo_vencido|data}" in regras["R03"]["resumo"]
    assert "sql" not in regras["R03"]


def test_regras_no_publico_contam_so_os_revisados(cliente, publico):
    _confirmar(R07)
    regras = {r["id"]: r for r in cliente.get("/api/regras").json()}
    assert regras["R07"]["ativos"] == 1 and regras["R08"]["ativos"] == 0


def test_nota_nao_sai_no_publico(cliente, monkeypatch):
    import slf.api

    REVISAO.write_text(json.dumps({R07: {"status": "confirmado", "nota": "conversa com fulano", "valor": 0.55}}),
                       encoding="utf-8")
    assert cliente.get(f"/api/sinais/{R07}").json()["nota"] == "conversa com fulano"
    monkeypatch.setattr(slf.api, "MODO", "publico")
    assert cliente.get(f"/api/sinais/{R07}").json()["nota"] is None


def test_sinal_leva_ao_contrato_e_ao_fornecedor(cliente):
    lig = cliente.get(f"/api/sinais/{R08_PF}").json()["ligacoes"]
    assert [c["id"] for c in lig["contratos"]] == ["89814693000160-2-000002/2024"]
    fid = lig["contratos"][0]["fornecedor_id"]
    assert fid and fid != "12345678901"


def test_ficha_de_fornecedor(cliente, publico):
    pj = [f for f in cliente.get("/api/fornecedores").json() if f["nome"] == "CONSTRUTORA EXEMPLO SA"][0]
    ficha = cliente.get(f"/api/fornecedores/{pj['id']}").json()
    assert ficha["contratos"] == 1 and ficha["contratos_lista"][0]["objeto"] == "Reforma de escola municipal"
    assert ficha["sinais"] == []  # no modo público, só sinais revisados aparecem


def test_ficha_de_pessoa_fisica(cliente, monkeypatch):
    import slf.api

    fornecedores = cliente.get("/api/fornecedores").json()
    ids = {f["nome"]: f["id"] for f in fornecedores}
    pf, mei = ids["FULANO DE TAL"], ids["MARIA EXEMPLO ***.654.321-**"]
    corpo = cliente.get(f"/api/fornecedores/{pf}")
    assert corpo.status_code == 200 and "12345678901" not in corpo.text
    assert len(corpo.json()["sinais"]) == 1  # o R08 do contrato dele
    monkeypatch.setattr(slf.api, "MODO", "publico")
    assert cliente.get(f"/api/fornecedores/{pf}").status_code == 404
    assert cliente.get(f"/api/fornecedores/{mei}").status_code == 404
    assert all(f["id"] is None for f in cliente.get("/api/fornecedores").json() if f["nome"] == "pessoa física")


def test_ficha_de_parlamentar(cliente):
    lista = cliente.get("/api/parlamentares").json()
    assert [(p["nome"], p["emendas"], p["planos"]) for p in lista][0] == ("Parlamentar Um", 1, 2)
    assert {p["nome"]: p["cargo"] for p in lista} == {"Parlamentar Um": "Deputada federal",
                                                      "Parlamentar Dois": "Senadora"}
    ficha = cliente.get("/api/parlamentares/1234").json()
    assert ficha["link"] == "https://www.camara.leg.br/deputados/1002"
    assert [f["nome"] for f in ficha["fontes"]] == ["transferegov", "congresso"]
    assert [e["codigo"] for e in ficha["emendas_lista"]] == ["2024/12340001"]
    assert {s["regra_id"] for s in ficha["sinais"]} == {"R02", "R03"}


def test_rastro_mostra_cada_fonte(cliente):
    rastro = cliente.get("/api/emendas/202412340001/rastro").json()
    assert rastro["parlamentar"] == {"codigo": "1234", "nome": "Parlamentar Um", "cargo": "Deputada federal"}
    assert {e["codigo_emenda"]: e["cargo"] for e in cliente.get("/api/emendas").json()}["202412340001"] == (
        "Deputada federal")
    valores = {v["etapa"]: v for v in rastro["valores"]}
    assert valores["Indicado"]["valor"] == 600_000 and valores["Transferido"]["valor"] == 600_000
    assert valores["Executado (relatório de gestão)"]["valor"] == 5_000
    assert valores["Pago"]["valor"] is None and "fase 2" in valores["Pago"]["nota"]


def test_cidade_vem_da_configuracao(cliente):
    assert cliente.get("/api/fontes").json()["ente"] == {"nome": "São Leopoldo", "uf": "RS", "ibge": 4318705}


def test_pedidos_por_vereador_tema_e_bairro(cliente):
    p = cliente.get("/api/pedidos").json()
    assert p["total"] == 6 and p["anos"] == [2026, 2025]
    assert p["temas"][-1] == "Outros"
    por_vereador = {}
    for linha in p["por_vereador"]:
        por_vereador[linha["nome"]] = por_vereador.get(linha["nome"], 0) + linha["pedidos"]
    assert por_vereador == {"Ana Exemplo": 3, "Beto Exemplo": 4,
                            "Comissão de Obras Públicas, Transporte e Habitação": 1}
    assert {x["nome"]: x["cargo"] for x in p["por_vereador"]}["Ana Exemplo"] == "Vereadora"
    placas = [x for x in p["por_vereador"] if x["tema"] == "Sinalização e trânsito"]
    assert [(x["nome"], x["pedidos"]) for x in placas] == [("Ana Exemplo", 1)]
    assert sum(x["pedidos"] for x in p["sem_bairro"]) == 1
    assert p["fontes"][0]["link"] == "https://www.camara.exemplo"


def test_pedidos_de_um_vereador(cliente):
    v = cliente.get("/api/vereadores/702").json()
    assert v["nome"] == "Beto Exemplo" and v["partido"] == "MDB" and v["cargo"] == "Vereador"
    assert [x["id"] for x in v["pedidos"]] == [9007, 9005, 9004, 9003]
    assert {x["id"]: x["bairros"] for x in v["pedidos"]}[9005] == "Feitoria"
    assert cliente.get("/api/vereadores/999").status_code == 404


def test_emendas_trazem_o_valor_por_area(cliente):
    emendas = {e["codigo_emenda"]: e["areas"] for e in cliente.get("/api/emendas").json()}
    assert emendas["202412340001"] == [{"area": "Saúde", "indicado": 500000.0},
                                       {"area": "Mais de uma área", "indicado": 100000.0}]
    assert emendas["202556780002"] == [{"area": "Desporto e Lazer", "indicado": 300000.0}]
    assert emendas["202556780003"] == [{"area": "Sem área informada", "indicado": 200000.0}]


def test_publico_tira_contato_e_casa_de_morador_dos_pedidos(cliente, publico):
    pedidos = {p["id"]: p["ementa"] for p in cliente.get("/api/vereadores/702").json()["pedidos"]}
    assert pedidos[9007] == ("Solicita providências quanto ao horário de atendimento. "
                             "Solicitante: [nome omitido]. Contato: [contato omitido].")
    assert pedidos[9003] == "Indica a capina e a limpeza da praça da Rua C, [nº omitido], em frente à casa da moradora."
    assert cliente.get("/api/vereadores/701").json()["pedidos"][-1]["ementa"] == (
        "Solicita a troca de lâmpadas na Rua A, número 120, no bairro Centro.")  # lugar do serviço fica


def test_privado_mostra_o_pedido_inteiro(cliente):
    pedidos = {p["id"]: p["ementa"] for p in cliente.get("/api/vereadores/702").json()["pedidos"]}
    assert "Solicitante: Fulana Exemplo. Contato: (51) 99999-1234." in pedidos[9007]


def test_foto_do_vereador_na_api(cliente):
    fotos = {v["id"]: v["foto"] for v in cliente.get("/api/pedidos").json()["por_vereador"]}
    assert fotos[702] == "vereador-702.jpg" and fotos[701] is None
    assert cliente.get("/api/vereadores/702").json()["foto"] == "vereador-702.jpg"
    r = cliente.get("/api/fotos/vereador-702.jpg")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    assert cliente.get("/api/fotos/vereador-701.jpg").status_code == 404
    assert cliente.get("/api/fotos/..%2Fslf.duckdb").status_code == 404


def test_foto_do_parlamentar_na_api(cliente):
    assert {p["codigo"]: p["foto"] for p in cliente.get("/api/parlamentares").json()} == {
        "1234": "camara-1002.jpg", "5678": "senado-9001.jpg"}
    assert cliente.get("/api/parlamentares/5678").json()["foto"] == "senado-9001.jpg"
    assert cliente.get("/api/fotos/senado-9001.jpg").status_code == 200


def test_situacao_do_pedido_na_api(cliente):
    ficha = cliente.get("/api/vereadores/702").json()
    pedidos = {p["id"]: (p["situacao"], p["situacao_data"]) for p in ficha["pedidos"]}
    assert pedidos[9003] == ("Encaminhado à Comissão", "2025-04-01")
    assert pedidos[9005] == (None, None)


def test_proveniencia_diz_de_onde_veio_cada_numero(cliente):

    from slf.raw import ultima_coleta_boa

    p = cliente.get("/api/proveniencia").json()
    from slf.config import agora

    assert p["data_referencia"] == agora().date().isoformat()  # as fixtures são coletadas na hora do teste
    assert {r["id"]: r["versao"] for r in p["regras"]}["R05"] == 3
    fontes = {f["fonte"]: f for f in p["fontes"]}
    assert set(fontes) == {"transferegov", "siconfi", "pncp", "camara", "congresso", "tce"}
    assert fontes["pncp"]["coleta"] == ultima_coleta_boa("pncp").name
    contratos = next(a for a in fontes["pncp"]["arquivos"] if a["arquivo"] == "contratos.json")
    bruto = (ultima_coleta_boa("pncp") / "contratos.json").read_bytes()
    assert contratos["sha256"] == hashlib.sha256(bruto).hexdigest()
    assert contratos["linhas"] == 7
    assert p["commit"] is None or len(p["commit"]) == 40


# ===== Início (D44) =====

def _referencia_em(data_hora: str) -> None:
    """Fixa a data de referência reescrevendo a hora das coletas e processa de novo."""
    from slf import processar
    from slf.config import RAW

    for manifesto in RAW.rglob("manifest.jsonl"):
        itens = [json.loads(linha) for linha in manifesto.read_text(encoding="utf-8").splitlines() if linha]
        manifesto.write_text("".join(json.dumps({**i, "coletado_em": data_hora}) + "\n" for i in itens),
                             encoding="utf-8")
    processar.atualizar()


def test_inicio_quem_mais_recebeu(cliente):
    _referencia_em("2026-11-19T10:00:00")
    r = cliente.get("/api/inicio").json()["recebeu"]
    # 2025 é o último ano com pagamento em dezembro; o total inclui pessoa física e repasses
    assert (r["ano"], r["total"]) == (2025, 1928000)
    assert [(e["nome"], e["valor"]) for e in r["empresas"]] == [
        ("GREEN EXEMPLO REFEICOES LTDA", 400000), ("CONSTRUTORA EXEMPLO SA", 200000)]
    assert r["empresas"][0]["id"] == hashlib.md5(b"66777888000199").hexdigest()[:12]
    assert (r["ano_corrente"], r["ate"]) == (2026, "2026-02-20")


def test_inicio_partido_da_epoca(cliente):
    # a Ana é PSOL no cadastro de hoje e PT nos pedidos; a comissão do 9007 não conta
    assert cliente.get("/api/inicio").json()["partidos"] == [
        {"partido": "MDB", "pedidos": 4}, {"partido": "PT", "pedidos": 3}]


def test_pedido_de_dois_do_mesmo_partido_conta_uma_vez(cliente):
    import shutil

    from slf import processar
    from slf.config import RAW
    from slf.raw import ultima_coleta_boa

    nova = RAW / "camara" / "2099-01-01T000000"
    shutil.copytree(ultima_coleta_boa("camara"), nova)
    arq = nova / "proposicoes.json"
    props = json.loads(arq.read_text(encoding="utf-8"))
    for p in props:
        if p["ID"] == 9004:
            p["proponente"].append({"ID": 703, "nome": "Ver. Caio Exemplo", "partido": "MDB", "url_imagem": None})
    arq.write_text(json.dumps(props, ensure_ascii=False), encoding="utf-8")
    processar.atualizar()
    partidos = {p["partido"]: p["pedidos"] for p in cliente.get("/api/inicio").json()["partidos"]}
    assert partidos["MDB"] == 4


def test_inicio_parados(cliente):
    _referencia_em("2026-11-19T10:00:00")
    # 9003 está em comissão desde 2025-04-01; 9007 está na pauta há 1 dia; 9005 ainda sem situação
    assert cliente.get("/api/inicio").json()["parados"] == {
        "dias": 60, "total": 1, "por_situacao": [{"situacao": "Encaminhado à Comissão", "pedidos": 1}],
        "sem_situacao": 1}


def test_inicio_emendas_e_folha(cliente):
    inicio = cliente.get("/api/inicio").json()
    emendas = cliente.get("/api/emendas").json()
    assert inicio["emendas"] == {"indicado": sum(e["indicado"] for e in emendas),
                                 "transferido": sum(e["transferido"] for e in emendas)}
    assert inicio["folha"] == cliente.get("/api/contas").json()["limite_pessoal"][0]
    assert [b["nome"] for b in inicio["bairros"]] and len(inicio["bairros"]) <= 5


def test_inicio_publico_sem_pessoa_fisica(cliente, publico):
    corpo = cliente.get("/api/inicio").text
    assert "FULANA" not in corpo and "JOANA" not in corpo


# ===== Fornecedores com o pago do TCE-RS (D44) =====

def _fornecedores(cliente) -> dict:
    return {f["nome"]: f for f in cliente.get("/api/fornecedores").json()}


def test_fornecedor_so_do_tce_entra_com_pago(cliente):
    fs = _fornecedores(cliente)
    green = fs["GREEN EXEMPLO REFEICOES LTDA"]
    assert (green["contratos"], green["valor_total"], green["pago_total"]) == (0, 0, 1469999)
    assert green["pago_prefeitura"] == {"2024": 999999, "2025": 400000, "2026": 70000}
    papelaria = fs["PAPELARIA EXEMPLO LTDA"]  # só a Câmara pagou
    assert (papelaria["pago_total"], papelaria["pago_prefeitura"]) == (1000, {})


def test_fornecedor_com_contrato_e_pago(cliente):
    construtora = _fornecedores(cliente)["CONSTRUTORA EXEMPLO SA"]
    assert construtora["contratos"] == 1
    assert construtora["pago_prefeitura"] == {"2024": 10000, "2025": 200000, "2026": 30000}
    ficha = cliente.get(f"/api/fornecedores/{construtora['id']}").json()
    assert [(p["ano"], p["valor"]) for p in ficha["pagos"]] == [(2026, 30000), (2025, 200000), (2024, 10000)]
    assert all(p["orgao_nome"] for p in ficha["pagos"])


def test_repasse_tem_selo(cliente):
    fs = _fornecedores(cliente)
    assert fs["CAIXA ECONOMICA FEDERAL"]["repasse"] is True
    assert fs["GREEN EXEMPLO REFEICOES LTDA"]["repasse"] is False


@pytest.mark.parametrize("modo", ["privado", "publico"])
def test_pessoa_fisica_do_tce_nao_vira_fornecedor(cliente, monkeypatch, modo):
    import slf.api

    monkeypatch.setattr(slf.api, "MODO", modo)
    fs = cliente.get("/api/fornecedores").json()
    # a Fulana (CPF) e o MEI 12.345.678 só aparecem no TCE-RS: não viram fornecedor
    assert not any("FULANA" in f["nome"] for f in fs)
    assert not any(f["ni"] in ("04567890123", "12345678000190") for f in fs)
    if modo == "publico":
        assert not any("JOANA" in f["nome"] for f in fs)


def test_inicio_no_comeco_do_ano_mostra_o_ano_parcial(cliente):
    # em janeiro de 2027 o TCE-RS ainda não tem 2027: o cartão diz até quando vai o último ano parcial (2026)
    _referencia_em("2027-01-10T10:00:00")
    r = cliente.get("/api/inicio").json()["recebeu"]
    assert (r["ano"], r["ano_corrente"], r["ate"]) == (2025, 2026, "2026-02-20")


@pytest.fixture
def cliente_diag():
    from slf import api

    return TestClient(api.app)


def test_api_diagnostico_e_caminho_malicioso(cliente_diag):
    from slf import diagnostico

    with diagnostico.execucao("coleta") as ex:
        diagnostico.registrar("aviso", "a.b", "algo")
    r = cliente_diag.get("/api/diagnostico")
    assert r.status_code == 200 and [e["id"] for e in r.json()["execucoes"]] == [ex.id]
    ok = cliente_diag.get(f"/api/diagnostico/{ex.id}/eventos.jsonl")
    assert ok.status_code == 200 and "a.b" in ok.text
    for ruim in ("../slf.duckdb", "x/../../slf.duckdb", ".execucao.json", "nao-existe.csv"):
        assert cliente_diag.get(f"/api/diagnostico/2026-11-20T061003-coleta/{ruim}").status_code == 404
    for ruim_id in ("..", "x", "2026-11-20T061003-outra"):
        assert cliente_diag.get(f"/api/diagnostico/{ruim_id}/eventos.jsonl").status_code == 404


# ===== Concentração dos pagamentos a empresas por ano (D46) =====

def test_inicio_concentracao_por_ano(cliente):
    _referencia_em("2026-11-19T10:00:00")
    r = cliente.get("/api/inicio").json()["recebeu"]
    # 2025: as duas empresas (400 mil e 200 mil); o ano do cartão não conta pessoa física nem repasse
    assert r["total_empresas"] == 600000
    assert r["concentracao"]["anos"] == [
        {"ano": 2024, "empresas": 2, "total_empresas": 1009999, "top10": 1009999, "pct_top10": 100.0, "ate": None},
        {"ano": 2025, "empresas": 2, "total_empresas": 600000, "top10": 600000, "pct_top10": 100.0, "ate": None},
        {"ano": 2026, "empresas": 2, "total_empresas": 100000, "top10": 100000, "pct_top10": 100.0,
         "ate": "2026-02-20"},
    ]


def test_inicio_concentracao_sem_tres_anos_completos(cliente):
    c = cliente.get("/api/inicio").json()["recebeu"]["concentracao"]
    assert (c["mediana"], c["destaque"]) == (None, None)


def test_inicio_concentracao_fora_pessoa_fisica_e_repasse(cliente):
    r = cliente.get("/api/inicio").json()["recebeu"]
    # o total geral de 2025 (1.928.000) tem pessoa física e repasse; o das empresas não
    assert r["total"] == 1928000 and r["total_empresas"] == 600000
    ano_2025 = next(a for a in r["concentracao"]["anos"] if a["ano"] == 2025)
    assert ano_2025["total_empresas"] == 600000 and ano_2025["empresas"] == 2


def test_inicio_concentracao_no_publico(cliente, publico):
    r = cliente.get("/api/inicio").json()["recebeu"]
    assert r["total_empresas"] == 600000
    assert [a["ano"] for a in r["concentracao"]["anos"]] == [2024, 2025, 2026]


def _anos(*pcts, parcial=None):
    anos = [{"ano": 2020 + i, "pct_top10": p, "ate": None} for i, p in enumerate(pcts)]
    if parcial is not None:
        anos.append({"ano": 2020 + len(pcts), "pct_top10": parcial, "ate": "2026-02-27"})
    return anos


def test_destaque_concentracao():
    from slf.consultas import _destaque_concentracao

    # números reais: o ano parcial (2026, 49.2) fica de fora; a mediana dos quatro completos é 47.95,
    # que round(x, 1) leva a 48.0
    anos = [{"ano": a, "pct_top10": p, "ate": None} for a, p in
             ((2022, 43.4), (2023, 49.4), (2024, 55.0), (2025, 46.5))]
    anos.append({"ano": 2026, "pct_top10": 49.2, "ate": "2026-02-27"})
    assert _destaque_concentracao(anos) == (48.0, {"ano": 2024, "pct_top10": 55.0, "min_outros": 43.4,
                                                    "max_outros": 49.4})
    # com dois anos completos não há mediana nem destaque
    assert _destaque_concentracao(_anos(40.0, 60.0, parcial=50.0)) == (None, None)
    # distância menor que 3 pontos: a mediana vem, o destaque não
    assert _destaque_concentracao(_anos(40.0, 41.0, 42.0)) == (41.0, None)
    # empate de distância: 2020 (30) e 2022 (50) ficam a 15 pontos da mediana dos outros; ganha o mais recente
    d = _destaque_concentracao(_anos(30.0, 40.0, 50.0))[1]
    assert d["ano"] == 2022 and (d["min_outros"], d["max_outros"]) == (30.0, 40.0)


def test_pedidos_cobertura_marca_ano_corrente(cliente):
    _referencia_em("2026-11-19T10:00:00")
    c = cliente.get("/api/pedidos").json()["cobertura"]
    anos = sorted(cliente.get("/api/pedidos").json()["anos"])
    assert [i["ano"] for i in c] == anos
    assert c[-1] == {"ano": 2026, "parcial": "corrente", "ate": "2026-11-19"}
    assert all(i == {"ano": i["ano"], "parcial": None, "ate": None} for i in c[:-1])


# ===== Padrões dos pagamentos a empresas por ano: total, dezembro, primeiro semestre e recorrência (D47) =====

def test_inicio_padroes_pagamentos(cliente):
    _referencia_em("2026-11-19T10:00:00")
    p = cliente.get("/api/inicio").json()["recebeu"]["padroes"]
    # 2024: 999.999 em novembro e 10.000 em dezembro. 2025: 550.000 até junho (300 mil + 250 mil), estorno
    # de 50 mil em outubro e 100.000 em dezembro. 2026 não tem dezembro: parcial, sem dezembro nem semestre
    assert p["anos"] == [
        {"ano": 2024, "empresas": 2, "pago": 1009999, "pct_dezembro": 1.0, "pct_semestre1": 0.0,
         "pct_fixas": 100.0, "ate": None},
        {"ano": 2025, "empresas": 2, "pago": 600000, "pct_dezembro": 16.7, "pct_semestre1": 91.7,
         "pct_fixas": 100.0, "ate": None},
        {"ano": 2026, "empresas": 2, "pago": 100000, "pct_dezembro": None, "pct_semestre1": None,
         "pct_fixas": 100.0, "ate": "2026-02-20"},
    ]
    # as duas empresas receberam nos dois anos completos; pessoa física e repasse ficam fora
    assert (p["anos_completos"], p["empresas_fixas"]) == (2, 2)


def test_inicio_padroes_batem_com_a_concentracao(cliente):
    r = cliente.get("/api/inicio").json()["recebeu"]
    assert [(a["ano"], a["pago"], a["empresas"]) for a in r["padroes"]["anos"]] == [
        (a["ano"], a["total_empresas"], a["empresas"]) for a in r["concentracao"]["anos"]]


def test_inicio_padroes_sem_tres_anos_completos(cliente):
    p = cliente.get("/api/inicio").json()["recebeu"]["padroes"]
    vazio = {"mediana": None, "destaque": None}
    assert (p["total"], p["dezembro"], p["semestre1"]) == (vazio, vazio, vazio)


def test_inicio_padroes_no_publico(cliente, publico):
    p = cliente.get("/api/inicio").json()["recebeu"]["padroes"]
    assert [a["ano"] for a in p["anos"]] == [2024, 2025, 2026] and p["empresas_fixas"] == 2


def _serie(*valores, parcial=None):
    pontos = [{"ano": 2020 + i, "valor": v, "ate": None} for i, v in enumerate(valores)]
    if parcial is not None:
        pontos.append({"ano": 2020 + len(valores), "valor": parcial, "ate": "2026-02-27"})
    return pontos


def test_destaque_serie_em_pontos():
    from slf.consultas import _destaque_serie

    # menos de 3 anos completos: nada; o parcial não conta como ano
    assert _destaque_serie(_serie(14.3, 9.4, parcial=30.0), 3) == (None, None)
    # o ano mais longe da mediana dos outros, com 3 pontos ou mais de distância
    assert _destaque_serie(_serie(14.3, 13.1, 17.0, 9.4), 3) == (
        13.7, {"ano": 2023, "valor": 9.4, "min_outros": 13.1, "max_outros": 17.0})
    # abaixo do limiar: mediana sem destaque
    assert _destaque_serie(_serie(14.3, 13.1, 15.0, 13.0), 3) == (13.7, None)
    # empate de distância: vale o ano mais recente
    assert _destaque_serie(_serie(40.0, 50.0, 60.0), 3)[1]["ano"] == 2022
    # ano parcial e ano sem valor ficam fora da conta, mesmo destoando
    pontos = _serie(44.0, 45.0, 46.0, parcial=99.0) + [{"ano": 2019, "valor": None, "ate": None}]
    assert _destaque_serie(pontos, 3) == (45.0, None)


def test_destaque_serie_em_vezes():
    from slf.consultas import _destaque_serie

    # 633 é 1,76 vez a mediana dos outros (360): passa do limiar de 1,5
    assert _destaque_serie(_serie(297.0, 360.0, 633.0, 361.0), 1.5, relativo=True) == (
        360.5, {"ano": 2022, "valor": 633.0, "min_outros": 297.0, "max_outros": 361.0})
    # 1,2 vez não passa; para baixo a conta é a mesma (o maior dividido pelo menor)
    assert _destaque_serie(_serie(300.0, 360.0, 361.0), 1.5, relativo=True) == (360.0, None)
    assert _destaque_serie(_serie(360.0, 361.0, 200.0), 1.5, relativo=True)[1]["ano"] == 2022
    # valor zero não divide: fica sem destaque em vez de quebrar
    assert _destaque_serie(_serie(0.0, 0.0, 0.0), 1.5, relativo=True) == (0.0, None)


# ===== Pago por área (função do orçamento) por ano (D48) =====

def test_contas_areas_por_ano(cliente):
    a = cliente.get("/api/contas").json()["areas"]
    assert a["ano"] == 2025
    assert a["anos"] == [{"ano": 2024, "total": 1009999, "ate": None}, {"ano": 2025, "total": 1928000, "ate": None},
                         {"ano": 2026, "total": 105000, "ate": "2026-02-20"}]
    # a folha com documento todo zero entra no total por área (é gasto), mas não como empresa
    # da maior para a menor em 2025; a Educação de 2025 é 250 mil menos o estorno de 50 mil
    # a Saúde não chega a 1% do total em nenhum ano completo: entra somada em "Outras áreas", por último;
    # a Educação fica abaixo de 1% em 2024 e acima em 2025, e por isso tem nome
    assert [x["funcao"] for x in a["areas"]] == ["Administração", "Educação", "Outras áreas"]
    assert a["outras"] == ["Saúde"]
    educacao = a["areas"][1]
    assert educacao["anos"] == [{"ano": 2024, "pago": 10000, "pct": 1.0}, {"ano": 2025, "pago": 200000, "pct": 10.4},
                                {"ano": 2026, "pago": 30000, "pct": 28.6}]
    # área sem pagamento num ano entra com zero, para o gráfico ter todos os anos
    assert a["areas"][2]["anos"][0] == {"ano": 2024, "pago": 0, "pct": 0.0}
    # dois anos completos: sem mediana nem destaque
    vazio = {"mediana": None, "destaque": None}
    assert (educacao["valor"], educacao["parte"]) == (vazio, vazio)
    # em cada ano as áreas somam o total pago
    for i, ano in enumerate(a["anos"]):
        assert round(sum(x["anos"][i]["pago"] for x in a["areas"]), 2) == ano["total"]


def test_contas_minimos_da_lei(cliente):
    educacao, saude = cliente.get("/api/contas").json()["minimos"]
    # 2025 tem o 5º e o 6º bimestre: vale o 6º. 2026 só tem o 2º e fica fora da frase
    assert educacao["area"] == "educacao" and educacao["minimo"] == 25
    assert (educacao["ano"], educacao["pct"], educacao["completos"]) == (2025, 25.03, 2)
    assert (educacao["menor"], educacao["maior"]) == (24.5, 25.03)
    assert educacao["abaixo"] == [2024]
    assert educacao["anos"] == [
        {"ano": 2024, "pct": 24.5, "aplicado": 171500000.0, "bimestre": None},
        {"ano": 2025, "pct": 25.03, "aplicado": 175210000.0, "bimestre": None},
        {"ano": 2026, "pct": 19.75, "aplicado": 138250000.0, "bimestre": 2}]
    assert saude["area"] == "saude" and saude["minimo"] == 15
    assert (saude["ano"], saude["pct"], saude["menor"], saude["maior"]) == (2025, 32.05, 30.55, 32.05)
    assert saude["abaixo"] == []


def test_contas_sem_o_anexo_14_nao_tem_minimos(api_falsa, monkeypatch):
    # coleta de antes da D49: o raw só tem o Anexo 01, e a tela fica sem o bloco em vez de quebrar
    from slf import api, cli, processar
    from slf.coletores import siconfi

    monkeypatch.setattr(siconfi, "ANEXOS_RREO", ("RREO-Anexo 01",))
    assert cli.coletar(cli.COLETORES) == []
    processar.atualizar()
    assert TestClient(api.app).get("/api/contas").json()["minimos"] == []


def test_inicio_resumo_das_areas(cliente):
    a = cliente.get("/api/inicio").json()["areas"]
    assert (a["ano"], a["total"]) == (2025, 1928000)
    # só área com nome: "Outras áreas" não entra no resumo
    assert a["itens"] == [{"funcao": "Administração", "pago": 1723000, "pct": 89.4},
                          {"funcao": "Educação", "pago": 200000, "pct": 10.4}]


def test_areas_no_publico(cliente, publico):
    assert [x["funcao"] for x in cliente.get("/api/contas").json()["areas"]["areas"]] == [
        "Administração", "Educação", "Outras áreas"]
    assert cliente.get("/api/inicio").json()["areas"]["ano"] == 2025
