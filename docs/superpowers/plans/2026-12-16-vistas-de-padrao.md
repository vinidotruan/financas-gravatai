# Vistas de padrão e os três pontos graves da crítica · plano de implementação

> **Para quem executa:** uma tarefa por vez, um subagente de código por vez no mesmo diretório. Cada passo tem
> caixa (`- [ ]`) para marcar. O andamento vai em `.superpowers/sdd/2026-12-16-vistas-de-padrao/progress.md`.

**Objetivo:** o painel deixa de só listar e classificar e passa a mostrar três padrões que os dados já trazem
(concentração dos pagamentos, emendas por ano, pedidos por ano), cada um num bloco que responde "o que mudou,
comparado com quê, quão fora do normal e como foi calculado". No mesmo plano entram os três achados graves (P1)
da crítica de 16/12/2026.

**De onde vem:** crítica do impeccable em `.impeccable/critique/2026-12-16T23-57-10Z__front-src.md` (29 de 40) e o
pedido do Ruan: "eu quero entender padrões com esses dados", "resultado e método, não achismo e classificação",
"visual, eu gosto de ver as coisas".

**Stack:** Python 3 + uv, DuckDB, FastAPI, pytest; Preact 10 + TypeScript + Vite 7; Storybook. Dependência nova:
nenhuma. Fonte nova: nenhuma.

## Desenho

### O bloco de padrão (vira a decisão D46)

Todo padrão aparece no mesmo componente, `BlocoPadrao`, com quatro partes fixas, nesta ordem:

1. **Pergunta** como título (`h2`), no tom da aba Início.
2. **Frase do que mudou**, uma só, com o número e a comparação ("Em 2024 ... 55%. Nos outros anos completos,
   entre 43% e 49%."). Sem adjetivo e sem causa.
3. **Gráfico** de colunas por ano (`ColunasAno`), com linha de referência quando existe, e ano parcial hachurado
   com o rótulo "até dd/mm".
4. **"Como foi calculado"** recolhido num `<details>`: o que entra, o que fica de fora, a fonte e o limite do dado.

Regras do bloco:
- A frase só compara **anos completos**. Ano parcial aparece no gráfico, hachurado, e nunca na frase.
- A conta que escolhe o ano em destaque é feita no **backend** e testada no pytest (o front não tem teste
  unitário). O front só monta a frase com os campos que recebe. A exceção é a soma por ano das emendas, que é
  uma soma simples sobre a lista já carregada.
- Sem palavra de causa ("por causa de", "devido a"). O bloco descreve; quem lê conclui.
- Vale nos dois modos (privado e público): nenhum dos três padrões usa pessoa física nem sinal não revisado.

### Onde cada padrão aparece

| Padrão | Tela | Dado |
|---|---|---|
| Concentração dos pagamentos a empresas | bloco completo em Fichas > Fornecedores; uma frase no cartão "Quem mais recebeu" do Início, com link | campo novo em `inicio.recebeu` (mesma tabela `core.credor_ano` do cartão) |
| Emendas: indicado e transferido por ano | topo da tela Emendas, com o filtro em "Todos" | lista `emendas` que a tela já carrega |
| Pedidos por ano | topo da tela Pedidos, respeitando o filtro de tema | `pedidos.por_tema` que a tela já carrega, mais o campo novo `pedidos.cobertura` |

Não entra aba nova: a barra já tem seis.

### O que foi testado nos dados antes de escrever (banco local de 16/12/2026)

- **Concentração** (prefeitura, órgão 58700, só empresas: sem pessoa física e sem repasse): as 10 maiores ficaram
  com 43,4% (2022), 49,4% (2023), 55,0% (2024), 46,5% (2025). 2026 vai só até 27/02 e dá 49,2%.
- **Emendas:** indicado e transferido por ano de indicação: 2022 1,55 mi e 1,40 mi; 2023 0,10 e 0,10; 2024 1,60 e
  1,30; 2025 3,27 e 2,28; 2026 3,86 e 0,47.
- **Pedidos:** 920 (2022), 2.420 (2023), 2.134 (2024), 2.700 (2025), 2.381 (2026). **2022 é completo.** O menor
  número de pedido de providência daquele ano é 937 porque a numeração continua dentro da legislatura: a API
  pública da Câmara mostra 2021 terminando no 936 (conferido em 16/12, durante a execução). A primeira versão
  deste plano dizia que 2022 era parcial; o teste derrubou. Parcial é só o ano corrente.

## Restrições gerais

- Tudo em pt-BR (código, comentários, commits, textos de tela). Nunca travessão em texto entregue.
- Linguagem neutra: "sinal", "ponto de atenção", "indicador acima do limiar". Nunca "fraude", "desvio",
  "corrupção" ou "irregular" junto do nome de pessoa ou empresa.
- CPF nunca inteiro, em nenhum modo. Pessoa física fora das contas de concentração e fora do modo público.
- `data/` e `revisao.json` nunca vão ao git.
- Commit local só com `uv run pytest -q` e `uv run ruff check slf tests` passando; no front,
  `cd front && nvm use && npx tsc --noEmit && npm run build && npm run build-storybook`.
- Commit termina com `Co-authored-by: OpenBot <335604065+openbotgit[bot]@users.noreply.github.com>`.
- **Push e publicação só com o ok do Ruan.** O plano termina em commits locais.
- Front: tokens de `front/src/tokens.css`, dois temas, 360 px sem rolagem lateral; componente novo ganha story.
- Antes da suíte, conferir o disco com `df -h /` (em 16/12 o disco cheio derrubou a suíte).

## Foco da revisão

1. **Ano parcial dentro de uma comparação.** 2026 no TCE-RS vai até 27/02 e o ano corrente da Câmara é sempre
   parcial. Nenhum deles pode entrar na frase nem na linha de referência.
2. **Denominador da concentração.** É o pago a empresas (sem pessoa física, sem repasse), só da prefeitura. Com
   pessoa física o número cai uns 10 pontos e deixa de bater com o cartão do Início.
3. **Menos de três anos completos.** Sem base para dizer o que é "fora do normal": o bloco mostra o gráfico e a
   frase vira descritiva, sem destaque. Com zero anos completos, o bloco não aparece.
4. **Nome de empresa ao lado de cor de alerta.** Depois da Tarefa 1, nenhuma linha com nome de empresa carrega
   selo vermelho, nem de gravidade nem de status.
5. **Modo público.** `slf exportar --modo publico` seguido de `slf conferir` tem que passar, e os JSON novos não
   podem trazer pessoa física.

---

### Tarefa 1 (P1, F2): gravidade fora da linha que tem nome de empresa

**Arquivos:** `front/src/componentes/pecas.tsx`, `front/src/telas/sinal.tsx`, `front/src/componentes/pecas.stories.tsx`

- [x] `ListaSinais`: trocar `<ChipSeveridade severidade area />` por um selo neutro só com a área
      (`<span class="chip">{AREA[s.area] ?? s.area}</span>`). A gravidade continua no cartão e no cabeçalho da regra.
- [x] `sinal.tsx`: tirar o `ChipSeveridade` do topo (linha 125) e pôr dentro do cartão "Regra" (perto da linha 150),
      ao lado do nome da regra.
- [x] `CLASSE_STATUS`: `confirmado` deixa de usar a classe `alto` (vermelho) e fica sem classe de cor (selo neutro). Motivo: no site
      público todo sinal mostrado é "confirmado" ou "encaminhado", então o vermelho ficava sempre ao lado do nome.
- [x] Atualizar as stories de `ListaSinais` e conferir no Storybook, nos dois temas.
- [x] Prova: abrir `#/regra/R05` e `#/fornecedor/<id com sinal>` em 360 px e conferir que nenhuma linha com nome de
      empresa tem selo vermelho. Verificação do front completa. Commit.

### Tarefa 2 (P1, F1): aba Sinais no modo público sem sinal revisado

**Arquivo:** `front/src/telas/sinais.tsx`

- [x] Quando `publico` e nenhuma regra tem `ativos > 0`: não mostrar os filtros de área nem a caixa "vazio".
      Mostrar um bloco `aviso info` com o texto: "Ainda não há sinal revisado para mostrar. O painel calcula os
      sinais a cada coleta, e cada um só aparece aqui depois de uma revisão humana. Abaixo, as {N} regras que ele
      aplica, com o que cada uma procura e o que pode explicá-la."
- [x] Na mesma situação, a lista de regras ganha o rótulo "O que o painel olha" (em vez de "Regras sem sinal
      revisado").
- [x] Corrigir a frase do vazio com o filtro em "Todos": hoje diz "nesta área" sem área escolhida. Com `area ===
      'todas'` vira "Nenhum sinal revisado ainda." (público) ou "Nenhum sinal por enquanto." (privado).
- [x] Prova: `uv run slf exportar --modo publico --saida /tmp/site-publico/data`, servir o front apontando para lá
      (ou abrir o site público depois do push) e conferir em 360 px. No modo privado nada muda. Commit.

### Tarefa 3 (P1, F3): "Contratado" e "Pago" na ficha do fornecedor

**Arquivo:** `front/src/telas/fichas.tsx` (função `TelaFornecedor`)

- [x] Os dois cartões ganham fonte e período no rótulo: "Contratado · PNCP" com a linha pequena "contratos desde
      {mês/ano de `primeiro_contrato`}"; "Pago · TCE-RS" com a linha pequena "{menor ano} a {maior ano}" tirada de
      `f.pagos`.
- [x] Logo abaixo do trio, quando existem os dois números, uma linha `apagado pequeno`: "Os dois números não se
      comparam direto. O PNCP traz contratos assinados a partir de {mês/ano}; o TCE-RS traz tudo o que foi pago
      desde {menor ano}, inclusive por contratos mais antigos."
- [x] Sem contrato no PNCP ou sem pagamento no TCE-RS: a linha não aparece e o cartão vazio continua com `VAZIO`.
- [x] Prova em 360 px numa ficha em que o pago passa do contratado (a do achado: R$ 143 mi pagos, R$ 111 mi
      contratados). Commit.

### Tarefa 4: os componentes `BlocoPadrao` e `ColunasAno`

**Arquivos:** criar `front/src/componentes/padrao.tsx` e `front/src/componentes/padrao.stories.tsx`; mexer em
`front/src/estilo.css`.

**Interface:**

```ts
export interface PontoAno {
  ano: number
  valor: number
  parte?: number          // fatia preenchida dentro da coluna (ex.: transferido dentro do indicado)
  parcial?: string | null // texto curto embaixo do ano, ex.: "até 27/02"; coluna hachurada
}

export function ColunasAno(props: {
  pontos: PontoAno[]
  formato: (n: number) => string
  referencia?: { valor: number; rotulo: string }  // linha horizontal, ex.: mediana dos anos completos
  destaque?: number                               // ano com o rótulo em negrito
  rotuloValor: string                             // entra no aria-label, ex.: "parte das 10 maiores"
  rotuloParte?: string
}): JSX.Element

export function BlocoPadrao(props: {
  pergunta: string
  mudou: string
  children: ComponentChildren      // o gráfico
  metodo: ComponentChildren        // conteúdo do <details> "Como foi calculado"
  href?: string; rotuloLink?: string
}): JSX.Element
```

- [x] `ColunasAno` em SVG, no estilo da `Serie` de `contas.tsx` (viewBox de 340 de largura, texto perto de 11 px):
      valor escrito em cima de cada coluna, ano embaixo, até 6 colunas em 360 px sem rolagem. Ano parcial com
      hachura (`<pattern>`) e o texto de `parcial` embaixo. `aria-label` com todos os valores por extenso.
- [x] A linha de referência tem o rótulo escrito no gráfico, nunca só a cor (achado F14 da crítica).
- [x] `BlocoPadrao`: `section.cartao.padrao` com `h2.rotulo`, `p.mudou` (texto normal, não apagado), o gráfico e
      `<details class="pequeno"><summary>Como foi calculado</summary>...</details>`.
- [x] Stories: 4 anos completos com referência; com ano parcial; com `parte`; com 1 ano só; com 6 anos em 360 px.
- [x] Verificação do front completa nos dois temas. Commit.

### Tarefa 5: concentração por ano no backend (e o total de empresas do achado F4)

**Arquivos:** `slf/consultas.py` (método `inicio`), `tests/test_api.py`, `front/src/tipos.ts`

**Campos novos em `inicio.recebeu`:**

```python
"total_empresas": float,   # pago a empresas no ano do cartão (sem pessoa física, sem repasse)
"concentracao": {
    "anos": [{"ano": int, "empresas": int, "total_empresas": float, "top10": float,
              "pct_top10": float,            # 0 a 100, uma casa
              "ate": "AAAA-MM-DD" | None}],  # preenchido só no ano parcial
    "mediana": float | None,                 # mediana do pct_top10 dos anos completos; None com menos de 3
    "destaque": {"ano": int, "pct_top10": float, "min_outros": float, "max_outros": float} | None,
}
```

- Ano completo: tem pagamento em dezembro (a mesma regra que já escolhe `recebeu.ano`). O resto é parcial.
- `destaque`: entre os anos completos, o que fica mais longe da mediana dos outros; só existe com 3 anos completos
  ou mais e diferença de pelo menos 3 pontos. Empate: o ano mais recente.
- Empresa: `not pessoa_fisica and not repasse and pago > 0`, só `orgao = prefeitura`. Desempate do top 10 por `ni`,
  para o resultado ser repetível (D43).

- [x] Escrever primeiro os testes que falham em `tests/test_api.py`, no estilo de `test_inicio_quem_mais_recebeu`:
      `test_inicio_concentracao_por_ano` (valores exatos da fixture; ano parcial com `ate`),
      `test_inicio_concentracao_sem_tres_anos_completos` (`mediana` e `destaque` nulos),
      `test_inicio_concentracao_fora_pessoa_fisica_e_repasse`, e o mesmo conteúdo no modo público.
      Se a fixture não tiver 3 anos completos, acrescentar linhas a ela sem quebrar os testes que já existem.
- [x] Implementar com uma consulta sobre `core.credor_ano` (janela `row_number() over (partition by ano order by
      pago desc, ni)`).
- [x] Prova no banco real: `uv run slf servir` e conferir `pct_top10` igual a 43,4 / 49,4 / 55,0 / 46,5 de 2022 a
      2025, 2026 com `ate = 2026-02-27`, e `destaque.ano == 2024`.
- [x] Atualizar `Inicio` em `tipos.ts`. `pytest`, `ruff`, `tsc`. Commit.

### Tarefa 6: concentração na tela

**Arquivos:** `front/src/telas/inicio.tsx`, `front/src/telas/fichas.tsx`

- [x] Início, cartão "Quem mais recebeu": depois do número grande, a linha "{brlCurto(total_empresas)} foram para
      empresas; as cinco maiores somam {pct}." (fecha o achado F4). Se houver `destaque` ou pelo menos um ano
      completo, uma frase de concentração com link "Ver evolução" para `#/fichas/fornecedores/pago-{ano}`.
- [x] Fichas > Fornecedores, com a ordem "Maior pago em {ano}": `BlocoPadrao` no topo da lista, lendo
      `dados.inicio()` (já fica em cache). Pergunta: "O dinheiro pago a empresas está concentrado em poucas?".
      Gráfico: `pct_top10` por ano, referência na `mediana` com o rótulo "mediana dos anos completos".
- [x] Frase com `destaque`: "Em {ano}, as 10 maiores empresas ficaram com {pct} do que a prefeitura pagou a
      empresas. Nos outros anos completos, entre {min} e {max}." Sem `destaque`: "As 10 maiores empresas ficaram
      com {pct} do que a prefeitura pagou a empresas em {último ano completo}."
- [x] "Como foi calculado": soma do pago por credor no ano (TCE-RS), só a prefeitura; ficam de fora pessoa física,
      órgãos públicos e bancos; ano hachurado ainda não fechou na fonte.
- [x] Prova em 360 px e desktop, dois temas, modo privado e exportação pública. Commit.

### Tarefa 7: emendas por ano

**Arquivo:** `front/src/telas/emendas.tsx`

- [x] Com o filtro em "Todos", um `BlocoPadrao` entre o cartão do total e a seção "Indicado por área". Pergunta:
      "Quanto das emendas de cada ano já chegou?". `ColunasAno` com `valor = indicado` e `parte = transferido` por
      ano de indicação, `formato = brlCurto`. Com um ano escolhido no filtro, o bloco some.
- [x] Frase: "Das emendas indicadas em {ano mais recente}, {pct} já foi transferido. Das de {ano anterior}, {pct}."
      Com um ano só: só a primeira parte.
- [x] "Como foi calculado": o ano é o da indicação da emenda; transferido é a soma das ordens bancárias do
      Transferegov; emenda recente costuma ter menos transferido porque o repasse leva meses, então a diferença
      entre anos não mede atraso.
- [x] Prova no banco real: 2026 com R$ 3,86 mi indicados e R$ 0,47 mi transferidos (12%); 2025 com 3,27 e 2,28
      (70%). 360 px, dois temas. Commit.

### Tarefa 8: pedidos por ano, com a cobertura de cada ano

**Arquivos:** `slf/consultas.py` (método `pedidos`), `tests/test_api.py`, `front/src/tipos.ts`,
`front/src/telas/pedidos.tsx`

**Campo novo:** `pedidos.cobertura: [{"ano": int, "parcial": "corrente" | None}]`
- `corrente`: o ano da data de referência. Os outros anos são completos: o coletor traz o ano inteiro.
- Número alto no começo do ano não é falta de dado: a numeração continua dentro da legislatura.

- [x] Teste que falha primeiro: `test_pedidos_cobertura_marca_ano_corrente`.
- [x] Implementar e atualizar `Pedidos` em `tipos.ts`.
- [x] Tela Pedidos: `BlocoPadrao` depois do cartão do total. Pergunta: "Os pedidos aumentaram?" (com tema
      escolhido: "Os pedidos de {tema} aumentaram?"). `ColunasAno` com a soma de `por_tema` por ano, respeitando
      o filtro de tema; `destaque` no ano escolhido no filtro de ano. Rótulo do ano parcial: "até {data de
      referência}".
- [x] Frase, só com anos completos: "Entre os anos completos, {ano} teve mais pedidos ({n}) e {ano} teve menos
      ({n})." Com menos de 2 anos completos: "Ainda não há dois anos completos para comparar."
- [x] "Como foi calculado": pedidos de providência e indicações pelo ano da proposição na Câmara; a numeração
      continua de um ano para o outro dentro da legislatura; o ano corrente ainda não fechou; um pedido feito não
      diz se a prefeitura atendeu.
- [x] Prova no banco real: só 2026 hachurado; frase com 2025 (2.700) e 2022 (920). Commit.

### Tarefa 9: decisão D46, documentação e verificação final

**Arquivos:** `docs/decisoes.md`, `CLAUDE.md` (parte "Telas"), `docs/metodologia.md`

- [x] D46 "Bloco de padrão: o que mudou, comparado com quê, como foi calculado", com as quatro partes, as regras
      do bloco e os três padrões desta entrega. Registrar o que ficou de fora (lista abaixo).
- [x] `metodologia.md`: a definição de cada conta (denominador da concentração, ano completo, cobertura dos
      pedidos).
- [x] Verificação completa: `df -h /`, `ruff`, `pytest`, `tsc`, build, Storybook, `slf exportar --modo publico` e
      `slf conferir`. Conferir as 6 abas em 360 px, sem rolagem lateral, nos dois temas.
- [x] Rodar de novo `impeccable detect --json front/src` e comparar com a crítica de 16/12 (F1, F2, F3 e F4 devem
      sair como resolvidos).
- [x] Atualizar `progress.md` e `tempos.md`.
- [ ] Pedir ao Ruan o ok para o push.

## Como ficou a execução (16/12/2026)

Executado em commits locais, sem push. O que saiu diferente do escrito acima:

- **Tarefa 1:** não existia story de `ListaSinais`; nada a atualizar.
- **Tarefa 3:** a fonte e o período ficaram na linha pequena do cartão ("PNCP, desde 05/2024" e "TCE-RS, 2022 a
  2026"), não no rótulo.
- **Tarefa 6:** o cartão do Início não ganhou um segundo link. O link que já existia passou a se chamar "Ver
  todas e a evolução por ano", para não ter dois links para o mesmo lugar.
- **Tarefa 8:** `cobertura` ficou `{ano, parcial: "corrente" | None, ate}`. O caso "inicio" saiu, porque 2022 é
  ano inteiro (ver "O que foi testado").
- **Prova final:** 198 testes, `ruff`, `tsc`, build e Storybook passando; exportação pública e `slf conferir`
  sem achado; as 6 abas em 360 px, nos dois temas e nos dois modos, sem rolagem lateral; `impeccable detect`
  sem achado.

## Fora deste plano

- **Pagamento por mês (pico de dezembro) e contratação sem licitação por ano:** os dois precisam de agregado novo
  no backend e de uma tela para morar. Ficam para o próximo plano, já no formato do bloco de padrão.
- **Barras por ano na ficha do fornecedor**, linha do tempo dos sinais e recorrência por empresa.
- Os 19 achados P2 e os 10 P3 restantes da crítica (o F4 entra na Tarefa 6; o F14 só vale para o gráfico novo).
- A falha de coleta do TCE-RS vista em 16/12 ("timed out").
