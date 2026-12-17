import type { Meta, StoryObj } from '@storybook/preact-vite'
import { BarraProgresso, BarrasValor, Cartao, CartaoCapa, Grupo } from '../componentes/cartoes'
import { Legenda } from '../componentes/legenda'
import { BlocoPadrao, capaPadrao, ColunasAno } from '../componentes/padrao'

const meta: Meta = { title: 'Fundamentos/Regra', parameters: { layout: 'padded' } }
export default meta

const pct = (n: number) => `${n.toFixed(1).replace('.', ',')}%`
const reais = (n: number) => `R$ ${(n / 1e6).toFixed(1).replace('.', ',')} mi`

/** A regra única do painel (D50). Todo bloco, em qualquer tela, tem as mesmas partes na mesma ordem:
 *  título dentro do cartão, controles só dele, resposta, gráfico ou lista, nota, método e link. */
export const AnatomiaDoCartao: StoryObj = {
  name: '1. Anatomia do cartão',
  render: () => (
    <BlocoPadrao pergunta="1. Título: a pergunta, dentro do cartão" mudou="3. Resposta: a frase ou o número grande."
      controles={<div class="filtros"><button type="button" class="filtro" aria-pressed="true">2. Controles</button><button type="button" class="filtro" aria-pressed="false">só deste cartão</button></div>}
      metodo={<p>6. Método: abre e fecha, sempre com este nome.</p>} href="#" rotuloLink="7. Link para o detalhe">
      <ColunasAno pontos={[{ ano: 2023, valor: 49.4 }, { ano: 2024, valor: 47.1 }, { ano: 2025, valor: 51.2 }]}
        formato={pct} referencia={{ valor: 49.4, rotulo: 'mediana' }} destaque={2025} rotuloValor="4. Gráfico ou lista" />
      <p class="apagado pequeno">5. Nota: o que o número não diz.</p>
    </BlocoPadrao>
  ),
}

/** Cada cor responde a uma pergunta. Fora dela, não aparece. Interface e número grande usam a cor do texto. */
export const Cores: StoryObj = {
  name: '2. O que cada cor diz',
  render: () => (
    <Cartao titulo="O que cada cor diz">
      <Legenda itens={[
        { marca: 'contexto', texto: 'cinza: comparação, rankings' },
        { marca: 'foco', texto: 'azul: o dado de que a frase fala' },
        { marca: 'cumprido', texto: 'verde: chegou ou foi cumprido' },
        { marca: 'vazada', texto: 'contorno: o todo que ainda não chegou' },
        { marca: 'referencia', texto: 'tracejado: mediana, média ou mínimo' },
        { marca: 'lim-alerta', texto: 'âmbar pontilhado: alerta' },
        { marca: 'lim-prudencial', texto: 'âmbar tracejado: prudencial' },
        { marca: 'lim-maximo', texto: 'vermelho contínuo: máximo da lei' },
      ]} />
      <p class="apagado pequeno">Verde e vermelho ficam iguais para quem tem deuteranopia no tema escuro, e âmbar e
        vermelho são próximos para todos. Por isso todo limite tem nome, valor e traço próprio, e a cor nunca vai sozinha.</p>
    </Cartao>
  ),
}

/** Sem destaque na frase, todas as colunas ficam cinza. Com destaque, só o ano de que a frase fala fica azul. */
export const QualGrafico: StoryObj = {
  name: '3. Qual gráfico usar',
  render: () => (
    <div style={{ display: 'grid', gap: 'var(--e-4)' }}>
      <Cartao titulo="Ano a ano: colunas">
        <ColunasAno pontos={[{ ano: 2022, valor: 43.4 }, { ano: 2023, valor: 49.4 }, { ano: 2024, valor: 47.1 }, { ano: 2025, valor: 51.2 }]}
          formato={pct} rotuloValor="parte das 10 maiores" />
        <p class="apagado pequeno">Sem destaque na frase: tudo cinza.</p>
      </Cartao>
      <Cartao titulo="Partes de um todo e rankings: barras, da maior para a menor">
        <BarrasValor formato={reais} linhas={[
          { chave: 's', nome: 'Saúde · 27%', valor: 2835000 }, { chave: 'd', nome: 'Desporto e Lazer · 19%', valor: 1976000 },
          { chave: 'a', nome: 'Assistência Social · 10%', valor: 1042750 }]} />
        <p class="apagado pequeno">Pizza não entra: comparar comprimento é mais preciso do que comparar ângulo.</p>
      </Cartao>
      <Cartao titulo="Quanto chegou: barra verde">
        <BarraProgresso parte={1.2} todo={2} rotulo="60% transferido" />
        <p class="apagado pequeno">Exemplo: R$ 1,2 mi transferidos de R$ 2,0 mi indicados.</p>
      </Cartao>
    </div>
  ),
}

/** Lista e tabela ficam sempre dentro de um cartão com título, de borda a borda, com uma linha entre os itens. */
export const AnatomiaDaLista: StoryObj = {
  name: '4. Anatomia da lista',
  render: () => (
    <Cartao titulo="Título da lista" href="#" rotuloLink="Ver todas">
      <p class="apagado pequeno">Nota curta antes da lista, quando precisa.</p>
      <ul class="lista">
        <li><a href="#"><span class="linha-topo"><span>Nome do item</span><span class="num">R$ 2,8 mi</span></span><span class="apagado pequeno">linha de apoio</span></a></li>
        <li><a href="#"><span class="linha-topo"><span>Outro item</span><span class="num">R$ 1,9 mi</span></span><span class="apagado pequeno">linha de apoio</span></a></li>
      </ul>
    </Cartao>
  ),
}

/** Entre cartões do mesmo assunto: 16 px. Entre grupos: 40 px acima do título do grupo e 12 px abaixo. */
export const Espacos: StoryObj = {
  name: '5. Espaço entre as seções',
  render: () => (
    <div class="conteudo" style={{ padding: 0 }}>
      <Grupo titulo="Título do grupo">
        <Cartao titulo="Cartão do grupo"><p class="apagado pequeno">16 px até o próximo cartão.</p></Cartao>
        <Cartao titulo="Outro cartão do grupo"><p class="apagado pequeno">40 px até o próximo grupo.</p></Cartao>
      </Grupo>
      <Grupo titulo="Outro grupo">
        <Cartao titulo="Cartão"><p class="apagado pequeno">O título do cartão fica sempre dentro dele.</p></Cartao>
      </Grupo>
    </div>
  ),
}

/** Cartão que responde com um número abre com a capa (D51): a manchete começa a frase, o número é o dado
 *  e a nota termina a frase. O gráfico ou a lista vêm depois do fio, como a prova. Sem número a destacar,
 *  o cartão fica com o título e a frase da história 1. */
export const CapaDoCartao: StoryObj = {
  name: '6. Capa: o cartão que responde com um número',
  render: () => (
    <div style={{ display: 'grid', gap: 'var(--e-4)' }}>
      <BlocoPadrao pergunta="" mudou="" href="#" rotuloLink="6. Link para o detalhe"
        capa={capaPadrao({ manchete: '1. Manchete: o começo da frase', valor: 'R$ 633,34 mi', depois: '3. Nota: o resto da frase',
          outros: { min: 'R$ 297,66 mi', max: 'R$ 361,59 mi' } })}
        metodo={<p>5. Método: abre e fecha, sempre com este nome.</p>}>
        <ColunasAno compacto pontos={[{ ano: 2022, valor: 297.66 }, { ano: 2023, valor: 361.59 }, { ano: 2024, valor: 633.34 }]}
          formato={(n) => `R$ ${Math.round(n)} mi`} destaque={2024} rotuloValor="4. Prova: o gráfico ou a lista" />
      </BlocoPadrao>
      <CartaoCapa capa={{ manchete: 'Receberam da prefeitura em todos os 4 anos completos', valor: '318', unidade: 'empresas',
        nota: 'O número (2) ocupa uma linha só e encolhe para caber. "R$", "mi", "%" e a unidade saem menores, em cinza.' }} />
    </div>
  ),
}
