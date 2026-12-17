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

- Feito: a preencher.
- Falta: a preencher.
- Travou: a preencher.
