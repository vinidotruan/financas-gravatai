# Gravataí (RS): andamento local

Painel de finanças públicas de Gravataí, adaptado de São Leopoldo pelo roteiro `docs/replicar.md`.
Só trabalho local: nada publicado. Dados da cidade em `config/ente.yaml`.

## Fase 0: cópia de trabalho

- Feito: clone de `vinidotruan/financas-sl` em `~/studies/financas-gravatai`, envio desligado
  (`git remote set-url --push origin NAO-ENVIAR`), ramo `cidade-gravatai`. `uv sync` ok,
  `uv run pytest` 210 testes passando, `uv run ruff check slf tests` ok, em `front/`: `npm install`
  ok e `npx tsc --noEmit` exit 0. Disco livre em `/` depois disso: cerca de 3,8 Gi.
- Falta: Fase 1 (cidade e fontes nacionais).
- Travou: nada.

## Fase 1: a cidade e as fontes nacionais

- Feito (17/12/2026): `config/ente.yaml` com Gravataí (IBGE 4309209, CNPJ 87890992000158, início
  2022-01-01). `orgaos_pncp` com 5 órgãos, todos com unidade só em Gravataí no cadastro do PNCP
  (prefeitura 95 unidades, Fundo de Saúde 1, Câmara 8, IPG 9, ISSEG 2); as 4 filiais do CNPJ da
  prefeitura ficam comentadas (404, sem unidade). Coletas boas: `transferegov` (238 linhas, 29 planos
  de ação, igual à consulta direta na fonte), `siconfi` (19.974 linhas), `congresso` (2.262 linhas).
  `uv run pytest` 210 passando e `uv run ruff check .` ok antes do commit.
- Falta: `pncp` (coleta em segundo plano, iniciada 03:19; saída em `data/pncp-coleta.log`).
- Travou: o agente gratuito parou às 03:21 por limite de uso do modelo; o orquestrador (Finanças SL)
  conferiu e fechou a fase. Seções `camara` (fase 3) e `tce_rs` (fase 2) ficam comentadas até lá,
  para não coletar dado de São Leopoldo.

## Fase 2: quem recebeu dinheiro da prefeitura (TCE-RS)

- Feito (17/12/2026): seção `tce_rs` com 49100 (prefeitura), 49101 (Câmara) e 88405 (ISSEG); o IPG
  (49104) fica de fora pelo CPF de aposentados e pensionistas. `uv run slf coletar tce`: 5 arquivos
  por órgão (2022 a 2026), 47,1 MB + 1,0 MB + 1,9 MB, `ausentes.json` vazio.
- Falta: `uv run slf atualizar` (só depois que a coleta do PNCP terminar) e conferir os números.
- Travou: o modelo local (Ollama, qwen3.5 9b) não executou a fase: o servidor carrega o modelo com
  contexto de 4.096 tokens, pequeno demais para o agente. O orquestrador fez esta fase direto.

## Fase 3: pedidos dos vereadores (Câmara)

- Feito (17/12/2026): a Câmara de Gravataí usa o Legisoft (Sistema Legislativo, da Virtualiza), não o
  Legiflow nem o SAPL. O portal `https://www.cmgravatai.rs.gov.br` é HTML montado no servidor, sem
  JSON aberto; o `robots.txt` proíbe `/documentos` e `/documento` (as páginas com ementa). O
  `/DadosAbertos` só tem CSV, sem ementa, bairro, partido por autor ou tramitação; e nos CSVs de
  2022 a 2026 há só 3 Pedidos de Providências (2022) e nenhuma Indicação. Decisão D52: a seção `camara`
  fica comentada no `config/ente.yaml` (sem coletor novo, código intacto). Com `uv run slf servir` e a
  aba Pedidos aberta no navegador, aparece "Ainda não há pedidos coletados da Câmara." (estado vazio).
- Falta: Fases 4 e 5. O que o Ruan teria de baixar à mão para `inbox/`, se quiser: as páginas públicas de
  listagem/detalhe de Pedido de Providências (3 em 2022) e de Indicação (nenhuma); se quiser incluir
  Requerimentos (a espécie que domina o CSV: 2022 2.490, 2023 2.800, 2024 3.496, 2025 1.383, 2026
  1.219), as listagens com ementa de 2022 a 2026, porque o CSV não traz a ementa. Não há importador de
  `inbox/` para a Câmara: isso depende de decisão dele.
- Travou: nada.

## Fase 4: o que é da cidade e não está no `ente.yaml`

- Feito (17/12/2026): `slf/bairros.yaml` ficou vazio (só comentários), com a decisão D53: a malha de
  bairros do IBGE do Censo 2022 não inclui Gravataí; o GeoServer oficial (`gm_gravatai:st_bairro`) tem
  118 polígonos sem nome e o ARCA lista só 11 bairros. `slf/repasses.yaml`: CNPJ `01455352000102` (IPG,
  Instituto de Previdência dos Servidores Municipais de Gravataí, conferido na BrasilAPI em 17/12/2026)
  e padrão `^ISSEG` (Instituto de Saúde dos Servidores de Gravataí, credor que aparece nos dados do
  TCE-RS); demais padrões revisados e mantidos. Textos: `README.md`, `pyproject.toml` (`name`
  `financas-gravatai`, descrição), `front/package.json` (`name` `financas-gravatai-front`;
  `package-lock.json` e `uv.lock` acompanham só o nome), título do `slf/web/index.html` e descrições
  das fontes e contas no front trocadas para entidades de Gravataí. `slf/temas.yaml` não mudou. O que
  sobrou de "Leopoldo": docs históricos (`CLAUDE.md`, `docs/replicar.md`, `docs/metodologia.md`,
  `docs/superpowers/*`, `docs/decisoes.md`), comentários de código (`slf/coletores/camara.py`, story de
  exemplo), fixtures/testes e este andamento (origem/histórico). Nenhuma tela ou texto de Gravataí
  ficou com "Leopoldo".
- Verificação: `uv run pytest -q` (210 testes passando) e `uv run ruff check .` ok. Sem build/export
  nesta fase.
- Falta: Fase 5 (conferir e montar o site local).
- Travou: nada.


## Fase 5: conferir e montar o site local

- Feito (18/12/2026, parcial): `uv run slf exportar --modo publico`, `uv run slf conferir` e o build
  estático rodaram. O primeiro `conferir` achou 4 trechos com CPF mascarado em `site/data`; a correção é
  a D54 (CPF com pontuação fora do padrão no fim do nome marca pessoa física; no público, CPF nenhum,
  nem mascarado). Depois dela, `conferir` sem achados e nenhum CPF em `site/data`.
- Verificação: `uv run pytest -q` e `uv run ruff check .` ok.
- Falta: três números conferidos na fonte com URL; olhar as telas em 360 px, claro e escuro.
- Travou: o limite do modelo gratuito acabou no meio da fase (18/12, ~13:47).
