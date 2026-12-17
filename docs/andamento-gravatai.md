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

