import { brlCurto, num, pct } from '../formato'
import type { Emenda } from '../tipos'
import { BarrasValor, Numeros } from './cartoes'

/* Emendas por área (função do orçamento que o Transferegov põe no plano de ação). Barras, como as áreas
   do Início e de Contas: comprimento se lê melhor que ângulo (D50). Todas as áreas da fonte aparecem,
   da maior para a menor, com a parte de cada uma no total. */

export function AreasEmendas({ emendas }: { emendas: Emenda[] }) {
  const total = new Map<string, number>()
  for (const e of emendas) {
    for (const a of e.areas ?? []) total.set(a.area, (total.get(a.area) ?? 0) + a.indicado)
  }
  const areas = [...total].filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
  const soma = areas.reduce((s, [, v]) => s + v, 0)
  if (!soma) return null
  return (
    <BarrasValor formato={brlCurto}
      linhas={areas.map(([nome, valor]) => ({ chave: nome, nome: `${nome} · ${pct(valor / soma)}`, valor }))} />
  )
}

/* Quanto cada cargo indicou. São duas partes (deputados federais e senadores), então números dizem
   mais que um gráfico. Autor sem cadastro no Congresso aparece à parte, sem cargo. */

function grupo(cargo: string | null): string {
  if (cargo?.startsWith('Deputad')) return 'Deputados federais'
  if (cargo?.startsWith('Senador')) return 'Senadores'
  return 'Sem cargo identificado'
}

const ORDEM = ['Deputados federais', 'Senadores', 'Sem cargo identificado']

export function CargosEmendas({ emendas }: { emendas: Emenda[] }) {
  const total = emendas.reduce((s, e) => s + e.indicado, 0)
  if (!total) return null
  const grupos = new Map<string, { indicado: number; transferido: number; planos: number; autores: Set<string> }>()
  for (const e of emendas) {
    const g = grupo(e.cargo)
    const atual = grupos.get(g) ?? { indicado: 0, transferido: 0, planos: 0, autores: new Set<string>() }
    atual.indicado += e.indicado
    atual.transferido += e.transferido
    atual.planos += e.planos
    atual.autores.add(e.codigo_autor)
    grupos.set(g, atual)
  }
  return (
    <Numeros itens={ORDEM.filter((g) => grupos.has(g)).map((g) => {
      const v = grupos.get(g)!
      return {
        rotulo: g,
        valor: brlCurto(v.indicado),
        notas: [
          `${pct(v.indicado / total)} do indicado · ${brlCurto(v.transferido)} transferidos`,
          `${num(v.autores.size)} ${v.autores.size === 1 ? 'parlamentar' : 'parlamentares'} · ${num(v.planos)} ${v.planos === 1 ? 'plano' : 'planos'}`,
        ],
      }
    })} />
  )
}
