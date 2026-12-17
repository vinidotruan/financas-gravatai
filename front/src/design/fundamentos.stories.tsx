import type { Meta, StoryObj } from '@storybook/preact-vite'
import { Cartao, CartaoCapa, NumeroCapa, Numeros } from '../componentes/cartoes'
import { Amostra, Grupo } from './Amostra'

const meta: Meta = { title: 'Fundamentos', parameters: { layout: 'padded' } }
export default meta

/** As cores do painel (tokens.css), com nome de função. Visual sóbrio: cinza na base, cor só com motivo.
 *  Links, abas, filtros, botões e número grande usam a cor do texto. A regra inteira está em Fundamentos/Regra.
 *  Troque o tema na barra de cima para ver as duas versões. */
export const Cores: StoryObj = {
  render: () => (
    <>
      <Grupo titulo="Neutros: tudo o que não precisa chamar atenção">
        <Amostra token="--fundo" nota="fundo da página" />
        <Amostra token="--superficie" nota="cartões e listas" />
        <Amostra token="--linha" nota="bordas" />
        <Amostra token="--texto" />
        <Amostra token="--apagado" nota="texto de apoio" />
        <Amostra token="--neutro-suave" nota="chip neutro, trilho da barra, caixa vazia" />
      </Grupo>
      <Grupo titulo="Dados: cada cor responde a uma pergunta (D50)">
        <Amostra token="--dado-contexto" nota="cinza: comparação, rankings" />
        <Amostra token="--dado-foco" nota="azul: o dado de que a frase fala" />
        <Amostra token="--dado-cumprido" nota="verde: chegou ou foi cumprido" />
        <Amostra token="--dado-cumprido-suave" nota="fundo do chip ok" />
      </Grupo>
      <Grupo titulo="Limites: sempre com nome, valor e traço próprio">
        <Amostra token="--limite-atencao" nota="âmbar: perto do limite" />
        <Amostra token="--limite-atencao-suave" nota="fundo do chip de aviso" />
        <Amostra token="--limite-maximo" nota="vermelho: limite da lei, nunca em barra" />
      </Grupo>
    </>
  ),
}

/** Os tamanhos de texto (tokens.css). A hierarquia vem do tamanho e do peso; a cor fica para o dado (D50). */
export const Tipografia: StoryObj = {
  render: () => (
    <div style={{ display: 'grid', gap: '18px' }}>
      <div><span class="rotulo">--t-capa, Archivo até 72, peso 800, na cor do texto: o número principal de um cartão (encolhe para caber na largura)</span><NumeroCapa valor="R$ 10,37 mi" /></div>
      <div><span class="rotulo">--t-titulo, Archivo 22: título da tela e título de grupo</span><h1>Pedidos à prefeitura</h1></div>
      <div><span class="rotulo">--t-sub, Archivo 17: título e valor de cartão</span><h2 class="titulo-cartao">Quem mais pediu</h2><div class="valor" style={{ fontSize: 'var(--t-sub)' }}>R$ 2,69 mi</div></div>
      <div><span class="rotulo">--t-texto, Public Sans 15: texto corrido e listas</span><p>Solicita ao Poder Executivo Municipal a colocação de duas tampas de bueiro.</p></div>
      <div><span class="rotulo">--t-apoio, Public Sans 13: apoio e rótulos</span><p class="pequeno apagado">Pedido assinado por mais de um vereador conta para cada um.</p></div>
      <div><span class="rotulo">--t-mini, Public Sans 12: chips, abas e texto dentro de gráfico</span><span class="chip">Limpeza e capina</span></div>
      <div><span class="rotulo">Mono só para códigos</span><span class="mono">2026/42710013</span></div>
    </div>
  ),
}

/** O cartão com o número principal da tela e os números lado a lado das fichas. */
export const Cartoes: StoryObj = {
  name: 'Cartões',
  render: () => (
    <div style={{ display: 'grid', gap: '16px' }}>
      <CartaoCapa capa={{
        manchete: 'Indicado para a cidade', valor: 'R$ 10,37 mi',
        nota: <><strong>R$ 5,55 mi</strong> já transferidos, em <strong>34</strong> planos.</>,
      }} />
      <Cartao titulo="Emendas para a cidade">
        <Numeros itens={[{ rotulo: 'Planos', valor: '34' }, { rotulo: 'Indicado', valor: 'R$ 10,37 mi' }, { rotulo: 'Transferido', valor: 'R$ 5,55 mi' }]} />
      </Cartao>
    </div>
  ),
}

/** Espaços em múltiplos de 4 e três cantos (tokens.css). Entre cartões: --e-4. Entre grupos: --e-6. Ajustes finos de 2 a 7 px dentro de chips e legendas
 *  ficam no próprio componente. */
export const EspacosECantos: StoryObj = {
  name: 'Espaços e cantos',
  render: () => (
    <div style={{ display: 'grid', gap: 'var(--e-5)' }}>
      <Cartao titulo="Espaços">
        {['--e-1', '--e-2', '--e-3', '--e-4', '--e-5', '--e-6'].map((t) => (
          <div key={t} style={{ display: 'grid', gridTemplateColumns: '64px minmax(0, 1fr)', gap: 'var(--e-3)', alignItems: 'center' }}>
            <code class="mono pequeno">{t}</code>
            <span style={{ display: 'block', height: '12px', width: `var(${t})`, background: 'var(--dado-contexto)', borderRadius: '2px' }} />
          </div>
        ))}
      </Cartao>
      <Cartao titulo="Cantos">
        <div style={{ display: 'flex', gap: 'var(--e-4)', flexWrap: 'wrap' }}>
          {['--raio-p', '--raio-m', '--raio-pilula'].map((t) => (
            <div key={t} style={{ display: 'grid', gap: 'var(--e-2)', justifyItems: 'center' }}>
              <span style={{ width: '96px', height: '48px', background: 'var(--superficie)', border: '1px solid var(--linha)', borderRadius: `var(${t})` }} />
              <code class="mono pequeno">{t}</code>
            </div>
          ))}
        </div>
      </Cartao>
    </div>
  ),
}
