import type { ComponentChildren } from 'preact'
import { useRef } from 'preact/hooks'

/* Bloco de padrão (D46): uma pergunta, o que mudou, um gráfico simples e o método de cálculo.
   O gráfico descreve, não acusa: só tons de marca e neutros, nunca as cores de alerta. */

export interface PontoAno {
  ano: number
  valor: number
  /** Fatia preenchida dentro da coluna (ex.: transferido dentro do indicado). */
  parte?: number
  /** Texto curto embaixo do ano (ex.: "até 27/02"); a coluna fica hachurada. */
  parcial?: string | null
}

let contador = 0

/** Quebra um texto curto em até duas linhas, no espaço mais próximo do meio. */
function emLinhas(texto: string): string[] {
  if (texto.length <= 10 || !texto.includes(' ')) return [texto]
  const meio = texto.length / 2
  let corte = -1
  for (let i = 0; i < texto.length; i++) {
    if (texto[i] === ' ' && (corte < 0 || Math.abs(i - meio) < Math.abs(corte - meio))) corte = i
  }
  return [texto.slice(0, corte), texto.slice(corte + 1)]
}

export function ColunasAno(props: {
  pontos: PontoAno[]
  formato: (n: number) => string
  referencia?: { valor: number; rotulo: string }
  destaque?: number
  rotuloValor: string
  rotuloParte?: string
  /** Versão baixa, para caber dentro de um cartão que já tem outro gráfico. */
  compacto?: boolean
}) {
  const idRef = useRef(0)
  if (!idRef.current) idRef.current = ++contador
  const { pontos, formato, referencia, destaque, rotuloValor, rotuloParte } = props
  if (!pontos.length) return null
  const id = `hach-${idRef.current}`

  const W = 340, L = 10, R = 330, T = 38, B = props.compacto ? 98 : 150
  const temParcial = pontos.some((p) => p.parcial)
  const H = B + (temParcial ? (props.compacto ? 34 : 46) : 24)
  const topo = Math.max(...pontos.map((p) => p.valor), referencia?.valor ?? 0, 0) || 1
  const y = (v: number) => B - (Math.max(v, 0) / topo) * (B - T)
  const passo = (R - L) / pontos.length
  const largura = Math.min(passo * 0.62, 56)
  const cx = (i: number) => L + passo * (i + 0.5)

  const texto = pontos.map((p) => {
    let t = `${p.ano} ${formato(p.valor)}`
    if (p.parte != null) t += rotuloParte ? `, ${rotuloParte} ${formato(p.parte)}` : `, parte ${formato(p.parte)}`
    if (p.parcial) t += ` (${p.parcial})`
    return t
  }).join('; ')
  const aria = `${rotuloValor} por ano: ${texto}${referencia ? `. ${referencia.rotulo}: ${formato(referencia.valor)}` : ''}`

  return (
    <svg class="colunas-ano" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={aria}>
      <defs>
        {['n', 'd'].map((t) => (
          <pattern key={t} id={`${id}-${t}`} width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="6" height="6" class="hach-fundo" />
            <line x1="0" y1="0" x2="0" y2="6" class={`hach-traco ${t === 'd' ? 'destaque' : ''}`} />
          </pattern>
        ))}
      </defs>
      <line class="base" x1={L} x2={R} y1={B} y2={B} />
      {pontos.map((p, i) => {
        const forte = destaque === undefined || p.ano === destaque
        const x0 = cx(i) - largura / 2
        const alto = B - y(p.valor)
        const fundo = p.parcial ? `url(#${id}-${forte ? 'd' : 'n'})` : undefined
        const linhasParcial = p.parcial ? emLinhas(p.parcial) : []
        const negrito = destaque !== undefined && p.ano === destaque
        return (
          <g key={p.ano}>
            <rect class={`col ${forte ? 'forte' : ''} ${p.parte != null || p.parcial ? 'vazada' : ''}`}
              x={x0} y={y(p.valor)} width={largura} height={alto} rx="2"
              // por style: o fill do CSS ganha do atributo fill do SVG, e a hachura sumiria
              style={fundo ? { fill: fundo } : undefined} />
            {p.parte != null && (
              <rect class={`col-parte ${forte ? 'forte' : ''}`} x={x0} y={y(Math.min(p.parte, p.valor))} width={largura}
                height={B - y(Math.min(p.parte, p.valor))} rx="2" />
            )}
            <text class={`ano ${negrito ? 'neg' : ''}`} x={cx(i)} y={B + 15} text-anchor="middle">{p.ano}</text>
            {linhasParcial.map((l, k) => (
              <text key={k} class="parcial" x={cx(i)} y={B + 28 + k * 11} text-anchor="middle">{l}</text>
            ))}
          </g>
        )
      })}
      {referencia && (
        <g>
          <line class="ref" x1={L} x2={R} y1={y(referencia.valor)} y2={y(referencia.valor)} />
          <line class="ref" x1={L} x2={L + 20} y1="8" y2="8" />
          <text class="ref-txt" x={L + 26} y="12">{`${referencia.rotulo}: ${formato(referencia.valor)}`}</text>
        </g>
      )}
      {/* os valores vêm por último: o contorno do texto cobre a linha de referência que passa por trás */}
      {pontos.map((p, i) => (
        <text key={p.ano} class={`val ${destaque !== undefined && p.ano === destaque ? 'neg' : ''}`} x={cx(i)}
          y={y(p.valor) - 5} text-anchor="middle">{formato(p.valor)}</text>
      ))}
    </svg>
  )
}

export function BlocoPadrao(props: {
  pergunta: string
  mudou: string
  children: ComponentChildren
  metodo: ComponentChildren
  href?: string
  rotuloLink?: string
}) {
  return (
    <section class="cartao padrao">
      <h2 class="rotulo">{props.pergunta}</h2>
      <p class="mudou">{props.mudou}</p>
      {props.children}
      <details class="pequeno">
        <summary>Como foi calculado</summary>
        {props.metodo}
      </details>
      {props.href && <a class="ver" href={props.href}>{props.rotuloLink ?? 'Ver mais'}</a>}
    </section>
  )
}
