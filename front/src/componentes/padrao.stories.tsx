import type { Meta, StoryObj } from '@storybook/preact-vite'
import { BlocoPadrao, capaPadrao, ColunasAno } from './padrao'

const meta: Meta = { title: 'Padrões' }
export default meta

const pct = (n: number) => `${n.toFixed(1).replace('.', ',')}%`
const reais = (n: number) => `R$ ${(n / 1e6).toFixed(1).replace('.', ',')} mi`

const metodo = <p>Soma das 10 maiores sobre o total do ano. Anos completos entram na mediana.</p>

/** Quatro anos completos, com a mediana de referência e um ano em destaque. */
export const QuatroAnos: StoryObj = {
  name: 'Quatro anos com referência',
  render: () => (
    <BlocoPadrao pergunta="Quanto as 10 maiores concentram?" mudou="A parte subiu de 2022 para 2025." metodo={metodo} href="#/x" rotuloLink="Ver detalhe">
      <ColunasAno pontos={[{ ano: 2022, valor: 43.4 }, { ano: 2023, valor: 49.4 }, { ano: 2024, valor: 47.1 }, { ano: 2025, valor: 51.2 }]}
        formato={pct} referencia={{ valor: 48.3, rotulo: 'mediana' }} destaque={2025} rotuloValor="parte das 10 maiores" />
    </BlocoPadrao>
  ),
}

/** Capa (teste de 17/12/2026): a mesma frase em manchete, número de cartaz e nota; o gráfico fica embaixo. */
export const ComCapa: StoryObj = {
  name: 'Com capa (teste)',
  render: () => (
    <BlocoPadrao pergunta="A prefeitura pagou mais a empresas em algum ano?" mudou="" metodo={metodo}
      capa={capaPadrao({ manchete: 'Em 2024, a prefeitura pagou a empresas', valor: 'R$ 633,34 mi', depois: '', outros: { min: 'R$ 297,66 mi', max: 'R$ 361,59 mi' } })}>
      <ColunasAno compacto pontos={[{ ano: 2022, valor: 297.7e6 }, { ano: 2023, valor: 360.3e6 }, { ano: 2024, valor: 633.3e6 }, { ano: 2025, valor: 361.6e6 }]}
        formato={reais} destaque={2024} rotuloValor="Pago a empresas" />
    </BlocoPadrao>
  ),
}

/** Último ano parcial, hachurado, com o texto embaixo do ano. */
export const AnoParcial: StoryObj = {
  name: 'Com ano parcial',
  render: () => (
    <ColunasAno pontos={[{ ano: 2023, valor: 49.4 }, { ano: 2024, valor: 47.1 }, { ano: 2025, valor: 51.2 }, { ano: 2026, valor: 49.2, parcial: 'até 27/02' }]}
      formato={pct} referencia={{ valor: 49.4, rotulo: 'mediana dos anos completos' }} destaque={2026} rotuloValor="parte das 10 maiores" />
  ),
}

/** Versão baixa, usada dentro do cartão "Quem mais recebeu" do Início. */
export const Compacto: StoryObj = {
  name: 'Compacto (dentro de um cartão)',
  render: () => (
    <ColunasAno compacto pontos={[{ ano: 2022, valor: 43.4 }, { ano: 2023, valor: 49.4 }, { ano: 2024, valor: 55.0 }, { ano: 2025, valor: 46.5 }, { ano: 2026, valor: 49.2, parcial: 'até 27/02' }]}
      formato={pct} referencia={{ valor: 48.0, rotulo: 'mediana dos anos completos' }} destaque={2024} rotuloValor="parte das 10 maiores" />
  ),
}

/** Valor indicado como coluna e valor transferido preenchido por dentro. */
export const ComParte: StoryObj = {
  name: 'Com parte (indicado e transferido)',
  render: () => (
    <ColunasAno pontos={[{ ano: 2023, valor: 2800000, parte: 2100000 }, { ano: 2024, valor: 3100000, parte: 2500000 }, { ano: 2025, valor: 3267000, parte: 2277000 }]}
      formato={reais} rotuloValor="indicado" rotuloParte="transferido" destaque={2025} />
  ),
}

/** Um ano só: a coluna não ocupa a tela inteira. */
export const UmAno: StoryObj = {
  name: 'Um ano só',
  render: () => <ColunasAno pontos={[{ ano: 2025, valor: 51.2 }]} formato={pct} rotuloValor="parte das 10 maiores" />,
}

/** Seis anos, o limite para 360 px; dois com texto parcial longo. */
export const SeisAnos: StoryObj = {
  name: 'Seis anos',
  render: () => (
    <div style={{ width: 328 }}>
      <ColunasAno pontos={[
        { ano: 2021, valor: 1250000, parte: 900000 }, { ano: 2022, valor: 2800000, parte: 2100000 },
        { ano: 2023, valor: 3100000, parte: 2500000 }, { ano: 2024, valor: 2950000, parte: 2400000 },
        { ano: 2025, valor: 3267000, parte: 2277000 }, { ano: 2026, valor: 1800000, parte: 600000, parcial: 'a partir do nº 937' },
      ]} formato={reais} referencia={{ valor: 2900000, rotulo: 'mediana' }} destaque={2025} rotuloValor="indicado" rotuloParte="transferido" />
    </div>
  ),
}
