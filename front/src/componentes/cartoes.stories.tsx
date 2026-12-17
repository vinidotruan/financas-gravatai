import type { Meta, StoryObj } from '@storybook/preact-vite'
import { brlCurto, num, pct } from '../formato'
import { BarraProgresso, BarrasValor, CartaoCapa } from './cartoes'

const meta: Meta = { title: 'Cartões do Início' }
export default meta

const EMPRESAS = [
  { chave: '1', nome: 'Green Card (refeição)', valor: 29_450_000, href: '#' },
  { chave: '2', nome: 'IDEAS (saúde)', valor: 28_440_000, href: '#' },
  { chave: '3', nome: 'Instaladora Elétrica Mercúrio', valor: 24_650_000, href: '#' },
  { chave: '4', nome: 'Construsinos', valor: 17_380_000, href: '#' },
  { chave: '5', nome: 'RGE Sul (energia)', valor: 16_880_000, href: '#' },
]

/* Os cartões do Início que respondem com um número usam a capa (D51): manchete, número, nota e a prova embaixo. */

export const CapaComBarras: StoryObj = {
  name: 'Capa com barras',
  render: () => (
    <CartaoCapa href="#" rotuloLink="Ver todas" capa={{
      manchete: 'Em 2025, a prefeitura pagou',
      valor: brlCurto(944_600_000),
      nota: <><strong>R$ 512,30 mi</strong> deles a empresas. As cinco empresas que mais receberam somam <strong>22,8%</strong> disso:</>,
    }}>
      <BarrasValor linhas={EMPRESAS} formato={brlCurto} />
    </CartaoCapa>
  ),
}

export const CapaComProgresso: StoryObj = {
  name: 'Capa com progresso',
  render: () => (
    <CartaoCapa href="#" rotuloLink="Ver emendas" capa={{
      manchete: 'Das emendas Pix indicadas para a cidade, já foi transferido',
      valor: pct(5_545_122.5 / 10_373_122.5),
      nota: <><strong>R$ 5,55 mi</strong> de <strong>R$ 10,37 mi</strong> indicados.</>,
    }}>
      <BarraProgresso parte={5_545_122.5} todo={10_373_122.5} rotulo="53% transferido" />
    </CartaoCapa>
  ),
}

export const CapaComNome: StoryObj = {
  name: 'Capa com nome no lugar do número',
  render: () => (
    <CartaoCapa capa={{ manchete: 'Partido que mais pediu obras e serviços', valor: 'PDT' }}>
      <BarrasValor formato={num} linhas={[
        { chave: 'PDT', nome: 'PDT', valor: 3163 }, { chave: 'PSD', nome: 'PSD', valor: 2002 },
        { chave: 'PSB', nome: 'PSB', valor: 1462 }]} />
    </CartaoCapa>
  ),
}

export const CapaSoComNumero: StoryObj = {
  name: 'Capa só com o número',
  render: () => (
    <CartaoCapa capa={{ manchete: 'Todos os temas, em todos os anos', valor: num(41_872), unidade: 'pedidos', nota: 'de providência e indicações.' }} />
  ),
}
