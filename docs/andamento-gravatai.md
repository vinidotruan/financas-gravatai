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

- Feito (18–19/12/2026): exportação pública e `conferir` sem exceções; três números conferidos nas
  fontes; build estático revisado a 360 px nos temas claro e escuro; 212 testes e lint passando.
  Nada publicado, sem push e sem workflow.
- Exportação: `uv run slf exportar --modo publico --saida site/data` gerou 2.961 fichas de
  fornecedores, 15 fotos, 15 parlamentares e 25 rastros. `uv run slf conferir --pasta site/data`
  passou sem achados e `config/sensivel-liberados.yaml` não mudou. A D54 corrigiu os 4 trechos com
  CPF mascarado que o primeiro `conferir` apontou; nova varredura não achou CPF inteiro nem
  mascarado em `site/data` (fora ids/hashes).
- Build e telas: `cd front && npm run build:estatico` concluiu; o site local abriu em
  `http://127.0.0.1:8766/index.html`. Em 360 px, 164 estados em cada tema (Início, Emendas e filtros
  2021–2026 e detalhe, Pedidos, Fichas de parlamentares e fornecedores com busca, ordenação e
  detalhes, Contas nas 9 áreas e 2 modos, Sinais nas 6 regras e ordenação, Fontes, Diagnóstico e
  botões de tema). Sem rolagem lateral, elemento fora da janela, cartão vazio sem explicação ou
  número divergente. Os cortes de `.nome` (reticências nas barras) e `.limiar` (3 linhas nas
  regras) são do CSS existente (D50/D51) e não foram alterados.

### Estado

- Roda: coleta, processamento, `slf exportar --modo publico`, `slf conferir`, build estático, 212
  testes e `ruff`; nada foi publicado e só há commits locais no ramo `cidade-gravatai`.
- Não roda / não aparece: Câmara (sem coletor, D52), bairros (arquivo vazio, D53), Mínimos da lei
  (sem linhas no banco) e o Diagnóstico no site estático local (sem `indice.json`).
- Achados de tela sem mudança de desenho: link de Diagnóstico em Fontes abre "Não encontrei o
  diagnóstico." no local (o workflow `publicar.yml` gera o diagnóstico, o `slf exportar` não);
  Fontes mostra TCE-RS com "0 linhas" apesar dos 15 ZIPs e dos dados (manifest grava `linhas: null`
  nos CSV.ZIP); `core.minimo_legal` está vazia porque o RREO Anexo 14 coletado (1.447 linhas, 2022 a
  2026) só traz contas simplificadas, sem os `cod_conta` de educação e saúde que o `core.sql` usa.

### Fontes

- Câmara: sem coleta (D52), 0 linhas.
- Congresso: 2.262 linhas; última coleta boa 17/12/2026 03:19:11.
- PNCP: 887 linhas; última coleta boa 17/12/2026 05:21:17; contrato mais recente com assinatura em
  04/12/2026.
- SICONFI: 19.974 linhas; última coleta boa 17/12/2026 03:18:37; RREO/RGF com exercício até 2026.
- TCE-RS: 15 ZIPs (2022 a 2026; prefeitura 49100, Câmara 49101, ISSEG 88405) e `ausentes.json` vazio;
  última coleta boa 17/12/2026 03:34:39; pagamentos de 2026 até 30/10/2026; `fontes.json` registra
  16 arquivos e 0 linhas pelo manifest.
- Transferegov: 238 linhas; última coleta boa 17/12/2026 03:17:05; planos de 2021 a 2026.

### Os três números conferidos

1. **Transferegov (emendas Pix).** Painel: 29 planos e R$ 7.013.452,48 indicados (Emendas e
   `site/data/emendas.json`); por ano: 2021 3/R$ 700.000,00; 2022 4/R$ 405.000,00; 2023 3/R$
   900.000,00; 2024 4/R$ 640.000,00; 2025 8/R$ 1.880.952,48; 2026 7/R$ 2.487.500,00. Fonte: mesma
   contagem e mesmos valores na API. Endereço:
   `https://api.transferegov.gestao.gov.br/transferenciasespeciais/plano_acao_especial?cnpj_beneficiario_plano_acao=eq.87890992000158&limit=1000&offset=0`.
   O total já transferido no painel é R$ 5.511.452,48, menor porque nem todo plano foi pago.
2. **TCE-RS (2025).** Painel: Início e `site/data/inicio.json` mostram R$ 575.081.708,76 pagos pela
   prefeitura a empresas em 2025 (1.082 empresas), o que também fecha em `fornecedores.json` depois de
   excluir pessoa física e repasses. Fonte: `49100-2025.csv.zip` tem 158.584 linhas; 59.820
   pagamentos (`tipo_operacao = P`) com data em 2025 somam R$ 1.187.593.817,34 brutos, antes das
   exclusões do painel; sha256
   `a9dc3b97ac315ebea6c5859adfc131c1848c43b4787cbd699a5db8d0fe0e1d58`. Endereço:
   `https://dados.tce.rs.gov.br/dados/municipal/empenhos/2025/49100.csv.zip`.
3. **PNCP (contrato e aditivos).** Painel: ficha `3f6fdb343e59`, da Pacheco Administradora de Bens
   Imóveis Ltda (CNPJ 94.600.756/0001-15), mostra 1 contrato, R$ 491.036,52 e "Contratado R$ 491
   mil". Fonte: contrato `87890992000158-2-000001/2022`, assinado em 02/02/2022, com valor inicial e
   global de R$ 491.036,52 e vigência até 01/02/2025; `/termos` traz 2 aditivos (02/02/2023 e
   02/02/2024), ambos com `valorAcrescido` 0,0 e `valorGlobal` 0,0. Endereços:
   `https://pncp.gov.br/api/pncp/v1/orgaos/87890992000158/contratos/2022/1` e
   `https://pncp.gov.br/api/pncp/v1/orgaos/87890992000158/contratos/2022/1/termos`.

### Privacidade e risco residual

- `site/data` não tem CPF inteiro nem mascarado. Os 4 trechos da D54 foram resolvidos; sobraram dois
  números de 11 dígitos que não eram CPF (emenda e alvará) como `[CPF omitido]`.
- Ainda há dados de terceiros no texto livre do objeto de contratos do PNCP, que o modo público não
  redige: no contrato da Pacheco aparece o nome do proprietário do imóvel e o endereço do imóvel
  locado; em 4 contratos da Residencial Inclusivo aparecem nomes de pessoas atendidas em serviço de
  acolhimento/Residência Inclusiva e, em um deles, número de processo penal. Não há CPF nesses trechos
  depois da D54. O mesmo texto está no contrato público do PNCP.
- Nada em `data/` ou `revisao.json` entrou no git; `data/raw` não foi alterado.

### O que ficou de fora e por quê

- Câmara: D52; portal Legisoft/Virtualiza sem JSON aberto e `robots.txt` bloqueia `/documentos` e
  `/documento`; seção comentada, aba Pedidos mostra o estado vazio.
- Bairros: D53; sem lista oficial completa, `slf/bairros.yaml` vazio; a tela de bairros mostra estado
  vazio explicado.
- TCE-RS do IPG (49104): fora por conter CPF de aposentados e pensionistas; filiais do CNPJ da
  prefeitura no PNCP ficaram comentadas por não terem unidade.
- Mínimos da lei: sem linhas no RREO Anexo 14 coletado para os `cod_conta` esperados; não foi
  inventado número nem incluída exceção.
- Diagnóstico local e contagem de linhas do TCE-RS em Fontes: achados de tela relatados, sem mudar
  o desenho nem o exportador nesta fase.

### O que o Ruan precisa decidir

- Podemos publicar os objetos de contrato do PNCP com nomes de pessoas atendidas em acolhimento
  (Residencial Inclusivo) ou o modo público deve redigir/suprimir esses trechos? Recomendação:
  redigir antes de publicar; são dados de pessoas vulneráveis, ainda que o contrato seja público.
- O nome do proprietário e o endereço do imóvel no objeto do contrato da Pacheco devem sair do modo
  público? Recomendação: aplicar a mesma redação de dados pessoais de terceiros.
- O link de Diagnóstico no site estático local deve ser escondido quando `indice.json` não existe, ou
  o roteiro local deve rodar `uv run slf diagnostico publicar --saida site/data/diagnostico`?
  Recomendação: rodar o comando no build local (o workflow de publicação já o executa) ou ocultar o
  link quando o arquivo faltar.
- Corrigimos o manifest para contar linhas dos CSV.ZIP do TCE-RS (hoje Fontes mostra "0 linhas")?
  Recomendação: contar na coleta ou derivar do banco; não é bloqueio de privacidade.
- Os Mínimos da lei ficam fora da tela até existir RREO Anexo 14 com as contas de educação e saúde, ou
  o Ruan quer mapear outra fonte? Recomendação: manter fora e registrar "não confirmado" em vez de
  estimar.

- Falta: nada nesta fase; as decisões acima ficam para o Ruan.
- Travou: nada. O limite do modelo gratuito interrompeu em 18/12 (~13:47); retomado em 19/12.

## Depois da fase 5: informação sensível no modo público (D55)

- Feito (19/12/2026): regra do Ruan "esconder toda informação sensível sempre", trazida do original
  (D52 de lá). Objeto de contrato que cita pessoa atendida ou ordem judicial e pode ter nome sai
  omitido (43 em `site/data`, entre eles os do Residencial Inclusivo e o da ação penal); em locação,
  nome do dono, endereço e matrícula saem. `slf conferir` sem achados; pytest e ruff ok.

## Depois da fase 5: pessoa física no fim do nome e preparo de publicação (D56)

- Feito (20/12/2026): porte das D56/D57 de Macaubal para Gravataí (D56 daqui). `eh_pessoa_fisica`
  passou a reconhecer raiz na frente com espaços, raiz no fim (com ponto ou espaço), CNPJ inteiro no
  fim e documento de 9 a 12 dígitos no fim; `slf conferir` acusa esses dois últimos formatos.
- Medida: `slf atualizar` deixou `core.fornecedor` com 3.036 linhas (77 pessoa física), `core.credor_ano`
  com 18.414 (11.807 pessoa física), `core.contrato` com 490 (83 pessoa física) e `core.despesa` com
  316.155 (49.171 pessoa física). Novos no TCE-RS: "59 103 019 CINTHIA CAROLINA DE SOUZA GERBER"
  (raiz com espaços) e "LEANDRO ROBERTO GARCIA LTDA 46.198.080/0001-32" (CNPJ no fim; LTDA escondida
  por precaução, como na D57 de Macaubal).
- Exportação pública refeita: 2.959 fornecedores (eram 2.961), 15 fotos, 15 parlamentares, 15
  vereadores, 10 raiz, 25 rastros. `slf conferir --pasta site/data`: nada. Nenhum CPF inteiro ou
  mascarado em `site/data` fora ids/hashes; os dois nomes novos não aparecem em `site/data`.
- Conferência de privacidade: D55 (texto livre sensível, equivalente à D58 de Macaubal) mantida; D56
  cobre pessoa física (equivalente às D56/D57 de Macaubal); CPF nenhum no público (D54). Exceção em
  `config/sensivel-liberados.yaml` continua só a de 19/11/2026; nenhuma nova.
- Testes: `uv run pytest -q` → 254 passed; `uv run ruff check .` → All checks passed! `data/` e
  `site/` seguem fora do git; só commit local no ramo `cidade-gravatai`.

### Escopo de publicação (preparado, não executado)

- Nada foi criado, enviado ou disparado: sem repositório novo, sem push, sem workflow, sem Pages.
- Proposta para o ok do Ruan: repositório público `vinidotruan/financas-gravatai` (novo), com o ramo
  `cidade-gravatai` enviado como `main` (é o ramo que os workflows usam); Pages em GitHub Actions;
  variável `PUBLICAR_PAGES=true`; depois rodar `coleta`/`processar`/`publicar`. URL prevista:
  `https://vinidotruan.github.io/financas-gravatai/` (o build usa base relativa).
- Fica público no repositório: código (`slf/`, `front/`, `tests/`, `scripts/`), `docs/`, `config/`,
  workflows e arquivos de projeto. Fica público no site: o build estático em `site/` (front e
  Storybook) e o pacote de `slf exportar --modo publico` (2.959 fornecedores, 15 fotos, 15
  parlamentares, 15 vereadores, 10 raiz, 25 rastros, emendas, contas, sinais, fontes e diagnóstico
  gerado pelo workflow). Ficam de fora: `data/` inteiro (bruto, banco, `revisao.json`, logs) e o site
  local; o remoto atual aponta para `financas-sl` e está com push desativado (`NAO-ENVIAR`).
- Pendências do Ruan continuam as mesmas da Fase 5 (objetos de contrato do PNCP com pessoas atendidas
  e com nome/endereço do proprietário; link local de Diagnóstico; "0 linhas" do TCE-RS em Fontes;
  Mínimos da lei).

## Publicação do site em 20/12/2026 com o export local revisado (17/12/2026)

- O Ruan aprovou publicar as duas cidades e, depois de a coleta falhar, autorizou "Usar os dados já
  conferidos". O repositório público `vinidotruan/financas-gravatai` foi criado e está em
  https://github.com/vinidotruan/financas-gravatai; o ramo local `cidade-gravatai` foi enviado como
  `main` com os 3 commits de `contatoruanvinicius@proton.me` reescritos para
  `Ruan <vinidotruan@users.noreply.github.com>` (trailer OpenBot mantido).
- A coleta manual `50583916949` terminou `success`, mas sem as fontes obrigatórias: PNCP falhou com
  `CERTIFICATE_VERIFY_FAILED` (hostname mismatch em `pncp.gov.br`), TCE-RS deu timeout e a Câmara foi
  pulada por falta de configuração Legiflow. Os dois `processar` e os dois `publicar` disparados
  terminaram em `failure`; nenhum contorno de SSL foi tentado.
- O texto do Início foi ajustado para "dados até 17/12/2026" (data de referência do export local) no
  commit local `0dabb48`, e o front foi reconstruído com `npm run build:estatico` usando `site/data`
  revisado. `slf conferir --pasta site/data`: nada; `pytest -q` 254 passed; `ruff check .` ok; sem
  `localhost`, `/Users/`, e-mail pessoal ou CPF no conteúdo publicado.
- O deploy único foi feito pelo branch temporário `publicar-local` com um workflow `publicar-local`
  usando `actions/upload-pages-artifact@v4` e `actions/deploy-pages@v5`; run `50626513003` terminou
  `success`. Depois o branch e o workflow temporários foram removidos, mantendo `publicar.yml` e o
  fluxo automático normais para quando o PNCP voltar.
- No ar: https://vinidotruan.github.io/financas-gravatai/ (HTTP 200), com
  https://vinidotruan.github.io/financas-gravatai/data/inicio.json mostrando `data_referencia`
  `2026-12-17` e a linha "Para onde vai o dinheiro da cidade · dados até 17/12/2026" na tela.
- Prints reais do site publicado em `/private/var/folders/_w/7xb4yx5s1nq03mm348c9998m0000gn/T/opencode/prints/publicado-celular.png`
  (390×844, DPR 2 = 780×1688) e `publicado-desktop.png` (1440×900, DPR 1).

## Workflows: fonte fora do ar pula com aviso (25/12/2026)

- `coleta.yml`: saída 75 do `slf coletar` (só fonte fora do ar: rede, tempo, SSL ou HTTP) vira
  `::warning::` + resumo do job e termina verde; erro de código ou dado inválido (saída 1) continua
  vermelho. `continue-on-error` saiu.
- `processar.yml`: confere `slf fontes-faltantes` antes de montar o banco; com fonte obrigatória sem
  coleta (a Câmara desconfigurada não conta, D52), registra aviso no diagnóstico, escreve `::warning::`
  + resumo e pula montagem, exportação, conferência, resumo e cache do pacote, terminando verde. Cache
  `dados` vazio, teste, core e conferência continuam saindo 1.
- `publicar.yml`: sem pacote no cache, marca `::warning::` + resumo, pula build, artefato e deploy e
  termina verde; com pacote, o caminho de falha da D45 segue igual.
- Verificação: `uv run pytest -o addopts="" -q` → 259 passed (4 testes novos em
  `tests/test_pipeline.py`); `uv run ruff check .` → All checks passed!; YAML e `bash -n` dos workflows
  ok; simulação local dos passos cobrindo saída 75, saída 1, fontes faltantes e pacote ausente.
