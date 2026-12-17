# Metodologia

Como o painel chega a cada número e a cada sinal, como refazer as contas e como mostrar que uma regra
está errada. Vale para São Leopoldo e para qualquer cidade montada com o mesmo código
(`docs/replicar.md`).

## O que um sinal é, e o que não é

Sinal é um **ponto de atenção** calculado a partir de dados públicos: um caso que passou do limiar de
uma regra. Não é acusação nem conclusão. Cada regra diz o limiar, a base legal, o que pode explicar o caso
sem problema nenhum e como verificar. Um sinal só aparece no site depois de revisado por uma pessoa
(confirmado ou encaminhado), e a linguagem do painel é neutra: nunca "fraude", "desvio", "corrupção" ou
"irregular" perto de um nome.

## Do dado bruto ao sinal

1. **Coleta** (`slf coletar`, diária): cada fonte é baixada como veio, numa pasta datada que nunca é
   editada depois. Um `manifest.jsonl` guarda, de cada arquivo, a URL, os parâmetros, o número de linhas e
   o sha256. A pasta só vale quando a coleta termina inteira (`_OK`). Fonte fora do ar não segura as
   outras: vale a última coleta boa dela.
2. **Tratamento** (`slf atualizar`): o bruto vira tabelas (`staging`), as tabelas viram o modelo do painel
   (`core`, em `slf/core.sql`) e testes de dados barram o banco novo quando algo não fecha (id repetido,
   código de emenda fora do padrão, fonte com volume caído).
3. **Regras** (`slf/regras/*.yaml`): cada regra é um SQL sobre as tabelas `core`, com versão. Mudou o
   que a regra diz, sobe a versão.
4. **Revisão**: uma pessoa olha cada caso e marca novo, em análise, descartado, confirmado ou encaminhado.
   Descartado volta a "novo" se o valor observado mudar.
5. **Modo público e conferência** (D40): o que vai para a internet passa pelas regras de dados sensíveis
   (`slf/sensivel.py`) e por uma conferência que para a publicação se achar algo que pareça CPF, telefone,
   contato ou nome de dono de MEI.

## Resultado repetível (D43)

As mesmas coletas, com o mesmo commit do código, dão o mesmo resultado, byte a byte:

- **Data de referência** (`core.referencia`): a da coleta mais recente usada, não o dia em que o
  processamento roda. As regras usam `hoje()`, que devolve essa data.
- **Escolhas fixas**: quando um registro aparece com valores diferentes (o nome de um fornecedor que mudou
  de razão social, o partido de um vereador que trocou), vale o mais recente, com o próprio valor no
  desempate. Nada é escolhido ao acaso.
- **Ordem sem empate**: toda lista termina ordenada por um campo único.
- **Proveniência** (`data/proveniencia.json` no site e no pacote): o commit do código, a data de
  referência, a versão de cada regra e, de cada fonte, a coleta usada e o sha256 de cada arquivo bruto.

O teste `test_processar_de_novo_da_o_mesmo_resultado` processa duas vezes e compara a exportação inteira.

## Refazer as contas com o pacote de dados abertos

O pacote (Release do GitHub, `dados-abertos-AAAA-MM-DD.zip`) traz as tabelas tratadas em Parquet, em modo
público, e a proveniência. Para refazer os casos de todas as regras, com Python e DuckDB:

```python
import pathlib
import duckdb

con = duckdb.connect()
for p in sorted(pathlib.Path("tabelas").glob("*.parquet")):
    esquema, tabela = p.stem.split(".")
    con.execute(f"create schema if not exists {esquema}")
    con.execute(f"create view {esquema}.{tabela} as select * from '{p}'")
con.execute("create macro hoje() as (select data from core.referencia)")
for regra, versao, sql in con.execute("select id, versao, sql from sinais.regra order by id").fetchall():
    print(regra, f"v{versao}", len(con.execute(sql).fetchall()), "casos")
```

O resultado é o número de casos calculados de cada regra, revisados ou não; o site mostra só os revisados.
O teste `test_regras_refeitas_sobre_o_pacote_dao_os_mesmos_casos` garante que esse caminho chega aos
mesmos casos do banco. Em contratos de pessoa física o pacote não tem nome, CPF nem objeto, mas tem os
valores e as datas, que é o que as regras usam.

Para testar uma regra sua, escreva o SQL sobre as mesmas tabelas. Para propor uma regra ao projeto, crie um
`slf/regras/RNN-nome.yaml` com os campos das outras (limiar, base legal, o que pode explicar, como verificar)
e um teste com as fixtures.

## Refazer do zero com o código

Com o repositório: `uv run slf coletar`, `uv run slf atualizar` e `uv run slf exportar`. As fontes mudam
com o tempo (corrigem dados, publicam atrasado), então uma coleta nova não reproduz uma publicação antiga;
compare os sha256 da sua coleta com os da proveniência para saber se partiu do mesmo dado. Os dados brutos
não são publicados porque trazem CPF de fornecedor pessoa física.

**Refazer uma publicação exata.** Pegue a proveniência dela (`data/proveniencia.json` no site, ou o
`proveniencia.json` da Release `dados-AAAA-MM-DD`), volte o código ao commit que ela registra
(`git checkout <commit>`) e rode:

```bash
uv run slf atualizar --proveniencia proveniencia.json
uv run slf exportar --modo publico
```

O `atualizar` usa, de cada fonte, a coleta que a publicação usou, e não a última. Antes, confere cada arquivo
bruto: se faltar a pasta ou um arquivo, se um sha256 não bater ou se sobrar arquivo na pasta, ele para, lista
cada diferença (fonte, coleta, arquivo, sha256 esperado e achado) e o banco anterior continua valendo. Com
outro commit, avisa e segue: serve para medir o efeito de uma mudança no código sobre os mesmos dados, sabendo
que o resultado pode mudar. Precisa das mesmas pastas em `data/raw`, que só tem quem coletou: no Mac o projeto
guarda o raw inteiro; no Actions, só as duas últimas coletas de cada fonte (D32). Num commit sem a opção
`--proveniencia`, o mesmo efeito vem de deixar em `data/raw/{fonte}` só as coletas listadas, porque o
`atualizar` usa a última coleta boa. O teste `test_refazer_pela_proveniencia_da_o_mesmo_resultado` refaz uma
publicação com uma coleta mais nova presente e compara a exportação inteira, byte a byte.

## As regras

Para cada regra: o que ela testa, o limiar, o que pode explicar o caso sem problema e como mostrar que o
caso (ou a regra) está errado. O texto completo de cada uma está no YAML e em `sinais.regra`.

### R02 · Dinheiro de emenda parado · versão 2

- **Testa:** dinheiro de emenda que chegou à prefeitura e quase não andou.
- **Limiar:** transferido há mais de 180 dias e o último relatório de gestão entregue mostra menos de 10%
  executado. Plano sem relatório entregue fica para a R03.
- **Pode ser normal:** projeto e licitação de obra são lentos; a enchente de maio de 2024; relatório de
  gestão atrasado em relação ao gasto real.
- **Como refutar:** cronograma do plano de trabalho e situação das licitações ligadas à emenda. Se o
  dinheiro foi empenhado e pago (portal da prefeitura), o caso não se sustenta.

### R03 · Relatório de gestão ausente · versão 2

- **Testa:** prestação de contas da transferência especial que não foi entregue no prazo.
- **Limiar:** dinheiro transferido e nenhum relatório entregue depois de 30/06 do ano seguinte ao repasse,
  ou prazo do plano de trabalho vencido sem relatório final.
- **Pode ser normal:** a API atrasada em relação ao sistema do Transferegov; prazo prorrogado; relatório em
  elaboração; plano dispensado da análise (situação CONCLUIDO_NT_TCU).
- **Como refutar:** a interface do Transferegov e as listas do TCU e do STF de quem não prestou contas.

### R05 · Contrato emergencial prorrogado · versão 3

- **Testa:** contrato emergencial (Lei 14.133, art. 75, VIII) que foi prorrogado, o que a lei veda.
- **Limiar:** contrato emergencial com termo aditivo que altere a vigência. Apostilamento não conta.
- **Pode ser normal:** prorrogação dentro do teto de um ano; regime de calamidade (MP 1.221/2024 e Lei
  14.981/2024). A leitura do aditivo é feita pelo texto e pode errar.
- **Como refutar:** a justificativa de cada aditivo e se a licitação definitiva foi aberta.

### R06 · Licitação publicada depois de fechar · versão 1

- **Testa:** compra com disputa que só apareceu no PNCP depois do prazo de propostas.
- **Limiar:** primeira publicação no PNCP depois do encerramento das propostas (licitação ou dispensa com
  disputa; inexigibilidade fica de fora).
- **Pode ser normal:** o edital saiu em outro meio e o PNCP serviu só de registro posterior.
- **Como refutar:** a data de publicação no diário oficial do município e a plataforma da licitação.

### R07 · Contratação direta alta · versão 2

- **Testa:** órgão que contratou mais sem licitação do que com licitação no ano. Só entram na conta os
  contratos cuja compra de origem está nos dados; contrato sem a compra (por exemplo, quando a consulta ao
  PNCP falhou) não é contado como "com licitação" e a evidência diz quantos ficaram de fora.
- **Limiar:** mais de 50% do valor contratado no ano sem licitação, por órgão.
- **Pode ser normal:** ano de calamidade (2024, enchente); fornecedor exclusivo.
- **Como refutar:** os maiores contratos diretos do ano e a justificativa de cada um.

### R08 · Aditivo acima do teto legal · versão 1

- **Testa:** contrato que cresceu além do limite de acréscimo da Lei 14.133 (art. 125).
- **Limiar:** valor global atual mais de 25% acima do valor inicial.
- **Pode ser normal:** reforma (teto de 50%); reajuste ou repactuação, que não contam no limite; valor
  inicial de uma parcela só; contrato por consumo ou demanda (energia, passagens, combustível).
- **Como refutar:** os termos aditivos e o objeto do contrato.

## Os padrões por ano (D46)

Além dos sinais, o painel mostra três contas por ano. Cada uma aparece num bloco com a pergunta, uma frase
do que mudou, o gráfico e o método. A frase só compara anos completos; o ano que ainda não fechou aparece
hachurado no gráfico, com a data até onde o dado vai.

- **Concentração dos pagamentos a empresas.** Para cada ano, soma-se o que a prefeitura pagou a cada
  credor (TCE-RS, `core.credor_ano`). Entram só empresas: ficam de fora pessoa física e repasses (órgãos
  públicos e bancos). O número é a soma das 10 maiores dividida pela soma de todas, em porcentagem com uma
  casa. Ano completo é o que tem pagamento em dezembro. A linha de referência é a mediana dos anos
  completos. O ano em destaque é o ano completo mais distante da mediana dos outros anos completos, e só
  existe com três anos completos ou mais e pelo menos 3 pontos de distância. Para refazer:
  `select ano, sum(pago) from core.credor_ano where orgao = <prefeitura> and not pessoa_fisica and not
  repasse and pago > 0 group by ano`, e o mesmo só com as 10 maiores de cada ano.
- **Emendas por ano de indicação.** Soma do valor indicado e do transferido (ordens bancárias do
  Transferegov) das emendas de cada ano. Emenda recente tem menos transferido porque o repasse leva meses:
  a diferença entre anos não mede atraso.
- **Pedidos por ano.** Conta os pedidos de providência e as indicações pelo ano da proposição na Câmara.
  Só o ano da data de referência é parcial. A numeração dos pedidos continua de um ano para o outro dentro
  da legislatura (o primeiro de 2022 é o 937 porque 2021 terminou no 936), então número alto no começo
  do ano não é falta de dado. Um pedido feito não diz se a prefeitura atendeu.

### Os quatro padrões dos pagamentos a empresas (D47)

Abrem o Início. Usam os pagamentos da prefeitura no TCE-RS (`core.despesa`), só a empresas: o credor
precisa estar em `core.credor_ano` no mesmo ano como empresa (sem pessoa física, sem repasse, com pago
maior que zero). Estorno entra com sinal negativo, no mês em que foi lançado. Os valores são os de cada
ano, sem correção pela inflação.

- **Total por ano.** Soma do pago a empresas. O destaque é o ano completo que fica a 1,5 vez ou mais da
  mediana dos outros anos completos (o maior dividido pelo menor).
- **Dezembro.** Pago a empresas com data em dezembro, dividido pelo pago a empresas no ano. Se todo mês
  pagasse igual, cada um teria 8,3%. Só anos completos. Destaque a 3 pontos ou mais da mediana dos outros.
- **Primeiro semestre.** Pago a empresas de janeiro a junho, dividido pelo pago no ano. Só anos
  completos. Mesma régua de 3 pontos.
- **Recorrência.** Empresa é o CNPJ. O grupo é quem recebeu em todos os anos completos; o número é a
  parte do pago a empresas em cada ano que foi para esse grupo. O grupo encolhe quando um ano novo fecha
  e uma empresa não recebe nele, então a série muda um pouco a cada ano fechado.

Nenhum dos quatro diz por que o número mudou. Para refazer o de dezembro: `select d.ano, sum(d.valor)
filter (where d.mes = 12) / sum(d.valor) from core.despesa d join core.credor_ano c on c.orgao = d.orgao
and c.ano = d.ano and c.ni = d.ni where d.orgao = <prefeitura> and not c.pessoa_fisica and not c.repasse
and c.pago > 0 group by d.ano`.

### O gasto da prefeitura por área (D48)

Abre a aba Contas e tem um cartão no Início. A área é a função orçamentária que a prefeitura informa
ao TCE-RS em cada pagamento (`ds_funcao`), casada com a lista oficial da Portaria MOG 42/1999, porque o
TCE-RS mudou a grafia em 2025. Entra tudo o que a prefeitura pagou (a empresas, pessoas e outros
órgãos), no ano da data do pagamento, com estorno em sinal negativo. A tabela é `core.despesa_funcao`.

- **Parte do total.** O pago na área dividido por tudo o que a prefeitura pagou no mesmo ano.
- **Destaque.** No valor, o ano completo a 1,5 vez ou mais da mediana dos outros; na parte do total, a
  3 pontos ou mais. O ano parcial fica hachurado e fora da frase.
- **Outras áreas.** Área que não chega a 1% do total em nenhum ano completo entra somada numa linha só.
- **Só a prefeitura.** Hospital Centenário, SEMAE e Câmara têm contas próprias e não entram; por isso
  o total é menor que a despesa paga do SICONFI, que é a conta consolidada do município.

Os valores são os de cada ano, sem correção pela inflação, e a tela não diz por que um ano mudou. Para
refazer: `select ano, funcao, pago, 100 * pago / sum(pago) over (partition by ano) from
core.despesa_funcao where orgao = <prefeitura>`. Não há gasto por bairro: nenhuma fonte coletada
classifica pagamento ou contrato por bairro.

### Os mínimos da lei em educação e saúde (D49)

Ficam na aba Contas, depois do gasto por área. A lei manda o município aplicar em ensino pelo menos 25%
da receita de impostos, contando os repasses de impostos do estado e da União (Constituição, art. 212),
e em saúde pelo menos 15% (Lei Complementar 141/2012, art. 7º).

- **De onde vem.** Do RREO Anexo 14, o demonstrativo simplificado que a prefeitura envia ao Tesouro
  (SICONFI): valor aplicado, percentual mínimo e percentual aplicado. A tabela é `core.minimo_legal`.
- **Ano completo.** O mínimo é anual. Vale o 6º bimestre; o ano que ainda não fechou aparece hachurado,
  com o mês do último bimestre publicado, e fica fora da frase.
- **Não é a "Parte do total".** A base aqui é a receita de impostos, não tudo o que a prefeitura paga, e
  do lado do gasto só entra o que a lei aceita: manutenção e desenvolvimento do ensino, e ações e
  serviços públicos de saúde pagos com impostos.
- **Declarado, não julgado.** O número é o da prefeitura. O TCE-RS confere as contas e decide se o
  mínimo foi cumprido, e o número dele pode ser outro.

Para refazer: `select exercicio, bimestre, area, aplicado, pct_minimo, pct_aplicado from
core.minimo_legal order by area, exercicio`.

## O que cada cor diz (D50)

Cada cor do painel responde a uma pergunta e não aparece fora dela. Links, abas, filtros, botões e o
número grande usam a cor do texto.

| Cor | Significa | Onde aparece |
|---|---|---|
| Cinza | comparação | os anos e itens que a frase não destaca; rankings |
| Azul | o dado de que a frase fala | um ano, o valor atual |
| Verde | chegou ou foi cumprido | emenda transferida; número declarado igual ou acima do mínimo da lei |
| Âmbar | perto do limite | linhas de alerta e prudencial; sinal de atenção |
| Vermelho | limite da lei | linha do máximo; sinal alto. Nunca em barra nem junto de nome de pessoa ou empresa |

- **Sem destaque, tudo cinza.** Se a frase não aponta um ano, nenhuma coluna ganha cor.
- **A cor nunca vai sozinha.** Todo gráfico com mais de uma cor tem legenda. Todo limite tem nome, valor
  e traço próprio (alerta pontilhado, prudencial tracejado, máximo contínuo). Motivo: no tema escuro,
  verde e vermelho ficam iguais para quem tem deuteranopia, e âmbar e vermelho são próximos para todos.
- **Verde não é julgamento.** Nos mínimos da lei, verde diz só que o número declarado pela prefeitura
  ficou igual ou acima do mínimo. Quem julga o cumprimento é o TCE-RS (D49).
- **Barras, não pizza.** Comprimento é lido com mais precisão do que ângulo.

A regra se apoia em estudos de percepção e de leitura de gráficos, listados com o link na D50
(`docs/decisoes.md`), junto com o que eles não provam: nada foi medido com moradores de São Leopoldo, o
azul do destaque é escolha do projeto, e dos artigos foram lidos os resumos. Para refazer o teste de
contraste e de daltonismo: `python3 scripts/teste-cores.py`.

## Limites conhecidos

- As fontes atrasam e corrigem dados; o painel mostra a data da última coleta boa de cada uma.
- Algumas leituras são feitas pelo texto (o tema do pedido, se o aditivo mexe na vigência) e podem errar;
  a tela mostra o texto para conferir.
- Pessoa física aparece como "pessoa física": quem quiser ligar um caso a uma pessoa precisa ir à fonte.
- O agendamento do GitHub pode atrasar a coleta diária em horas.
