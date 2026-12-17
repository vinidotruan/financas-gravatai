import type { ComponentChildren } from 'preact'
import { useRef } from 'preact/hooks'
import { type PartesPadrao, separarUnidade } from '../formato'
import { Cartao, Detalhe } from './cartoes'
import { useLargura } from './largura'
import { type ItemLegenda, Legenda } from './legenda'

/* Bloco de padrão (D46): uma pergunta, o que mudou, um gráfico simples e o método de cálculo.
   As cores seguem a regra do D50: cinza compara, azul é o ano de que a frase fala, verde é o que
   chegou ou atingiu a linha. Sem destaque na frase, todas as colunas ficam cinza. */

export interface PontoAno {
  ano: number
  valor: number
  /** Fatia preenchida dentro da coluna: o que já chegou (transferido dentro do indicado). Sai em verde. */
  parte?: number
  /** Texto curto embaixo do ano (ex.: "até 27/02"); a coluna fica hachurada. */
  parcial?: string | null
  /** Só em gráfico com uma linha a atingir (o mínimo da lei): true pinta a coluna de verde. */
  atingiu?: boolean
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

/** Largura média de um caractere do texto do gráfico, em relação ao tamanho da fonte. */
const LARGURA_LETRA = 0.56

export function ColunasAno(props: {
  pontos: PontoAno[]
  formato: (n: number) => string
  referencia?: { valor: number; rotulo: string }
  destaque?: number
  /** O que o azul quer dizer na legenda. Padrão: o ano de que a frase fala. */
  rotuloDestaque?: string
  rotuloValor: string
  rotuloParte?: string
  /** Textos da legenda quando os pontos trazem `atingiu`. */
  rotuloAtingiu?: string
  rotuloNaoAtingiu?: string
  /** Versão baixa, para caber dentro de um cartão que já tem outro gráfico. */
  compacto?: boolean
}) {
  const idRef = useRef(0)
  if (!idRef.current) idRef.current = ++contador
  const [caixa, W] = useLargura()
  const { pontos, formato, referencia, destaque, rotuloValor, rotuloParte } = props
  if (!pontos.length) return null
  const id = `hach-${idRef.current}`

  // o desenho usa a largura real da caixa: 1 unidade é 1 px, e o texto sai no tamanho de tokens.css.
  // Só encolhe (até 9,5 px) quando as colunas ficam estreitas demais para o valor caber em cima.
  const passo = W / pontos.length
  const largura = Math.min(passo * 0.62, 64)
  const cx = (i: number) => passo * (i + 0.5)
  const caber = (letras: number, folga: number, min: number, max: number) =>
    Math.max(min, Math.min(max, Math.floor(((passo - folga) / (letras * LARGURA_LETRA)) * 2) / 2))
  const fonteValor = caber(Math.max(...pontos.map((p) => formato(p.valor).length)), 6, 9.5, 12)
  const linhasParcial = pontos.map((p) => (p.parcial ? emLinhas(p.parcial) : []))
  const maiorParcial = Math.max(0, ...linhasParcial.flat().map((l) => l.length))
  const fonteParcial = maiorParcial ? caber(maiorParcial, 4, 9, 11) : 11
  const T = Math.ceil(fonteValor) + 8
  const B = T + (props.compacto ? 76 : 128)
  const H = B + 22 + Math.max(0, ...linhasParcial.map((l) => l.length)) * 13
  const topo = Math.max(...pontos.map((p) => p.valor), referencia?.valor ?? 0, 0) || 1
  const y = (v: number) => B - (Math.max(v, 0) / topo) * (B - T)
  // o número nunca fica em cima da linha de referência: se ela passa na altura dele, ele sobe para cima dela
  const yRef = referencia ? y(referencia.valor) : null
  const yValor = (v: number) => {
    const yv = y(v)
    return yRef != null && yRef <= yv && yv - yRef < fonteValor + 9 ? yRef - 5 : yv - 5
  }

  const temParte = pontos.some((p) => p.parte != null)
  const temFoco = destaque !== undefined && pontos.some((p) => p.ano === destaque)
  const legenda: ItemLegenda[] = []
  if (temParte) {
    legenda.push({ marca: 'cumprido', texto: rotuloParte ?? 'parte' })
    legenda.push({ marca: 'vazada', texto: rotuloValor.toLowerCase() })
  }
  if (pontos.some((p) => p.atingiu === true)) legenda.push({ marca: 'cumprido', texto: props.rotuloAtingiu ?? 'atingiu' })
  if (pontos.some((p) => p.atingiu === false)) legenda.push({ marca: 'contexto', texto: props.rotuloNaoAtingiu ?? 'não atingiu' })
  if (temFoco) {
    legenda.push({ marca: temParte ? 'vazada-foco' : 'foco', texto: props.rotuloDestaque ?? 'o ano de que a frase fala' })
    if (!temParte && pontos.length > 1) legenda.push({ marca: 'contexto', texto: 'os outros anos' })
  }
  if (referencia) legenda.push({ marca: 'referencia', texto: `${referencia.rotulo}: ${formato(referencia.valor)}` })

  const texto = pontos.map((p) => {
    let t = `${p.ano} ${formato(p.valor)}`
    if (p.parte != null) t += rotuloParte ? `, ${rotuloParte} ${formato(p.parte)}` : `, parte ${formato(p.parte)}`
    if (p.parcial) t += ` (${p.parcial})`
    return t
  }).join('; ')
  const aria = `${rotuloValor} por ano: ${texto}${referencia ? `. ${referencia.rotulo}: ${formato(referencia.valor)}` : ''}`

  return (
    <div class="colunas-ano" ref={caixa}>
      <Legenda itens={legenda} />
      <svg width="100%" height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={aria}>
        <defs>
          {['n', 'd'].map((t) => (
            <pattern key={t} id={`${id}-${t}`} width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="6" height="6" class="hach-fundo" />
              <line x1="0" y1="0" x2="0" y2="6" class={`hach-traco ${t === 'd' ? 'foco' : ''}`} />
            </pattern>
          ))}
        </defs>
        <line class="base" x1="0" x2={W} y1={B} y2={B} />
        {pontos.map((p, i) => {
          const foco = destaque !== undefined && p.ano === destaque
          const cor = p.atingiu ? 'cumprido' : foco ? 'foco' : ''
          const x0 = cx(i) - largura / 2
          const fundo = p.parcial ? `url(#${id}-${foco ? 'd' : 'n'})` : undefined
          return (
            <g key={p.ano}>
              <rect class={`col ${cor} ${p.parte != null || p.parcial ? 'vazada' : ''}`}
                x={x0} y={y(p.valor)} width={largura} height={B - y(p.valor)} rx="2"
                // por style: o fill do CSS ganha do atributo fill do SVG, e a hachura sumiria
                style={fundo ? { fill: fundo } : undefined} />
              {p.parte != null && (
                <rect class="col-parte" x={x0} y={y(Math.min(p.parte, p.valor))} width={largura}
                  height={B - y(Math.min(p.parte, p.valor))} rx="2" />
              )}
              <text class={`ano ${foco ? 'neg' : ''}`} x={cx(i)} y={B + 16} text-anchor="middle">{p.ano}</text>
              {linhasParcial[i].map((l, k) => (
                <text key={k} class="parcial" x={cx(i)} y={B + 29 + k * 13} text-anchor="middle"
                  style={{ fontSize: `${fonteParcial}px` }}>{l}</text>
              ))}
            </g>
          )
        })}
        {yRef != null && <line class="ref" x1="0" x2={W} y1={yRef} y2={yRef} />}
        {pontos.map((p, i) => (
          <text key={p.ano} class={`val ${destaque !== undefined && p.ano === destaque ? 'neg' : ''}`} x={cx(i)}
            y={yValor(p.valor)} text-anchor="middle" style={{ fontSize: `${fonteValor}px` }}>{formato(p.valor)}</text>
        ))}
      </svg>
    </div>
  )
}

/** Capa do bloco (teste de 17/12/2026): a resposta em tamanho de cartaz, como nos cards do Instagram.
    A manchete é o começo da frase, o número é o dado e a nota fecha a frase. O gráfico continua embaixo. */
export interface Capa {
  manchete: string
  numero: string
  /** "R$": sai menor e em cinza, antes do número */
  prefixo?: string | null
  /** "mi", "%", "empresas": sai menor e em cinza, depois do número */
  unidade?: string | null
  nota?: ComponentChildren
}

/** Monta a capa a partir das partes da frase do padrão (`partesPadrao`). */
export function capaPadrao(p: PartesPadrao | null): Capa | undefined {
  if (!p) return undefined
  const { prefixo, numero, unidade } = separarUnidade(p.valor)
  const nota = p.depois || p.outros ? (
    <>
      {p.depois && `${p.depois}. `}
      {p.outros && <>Nos outros anos completos, entre <strong>{p.outros.min}</strong> e <strong>{p.outros.max}</strong>.</>}
    </>
  ) : undefined
  return { manchete: p.manchete, prefixo, numero, unidade, nota }
}

export function BlocoPadrao(props: {
  pergunta: string
  mudou: string
  children: ComponentChildren
  metodo: ComponentChildren
  /** Seletor ou filtro que muda só este bloco; fica logo abaixo da pergunta. */
  controles?: ComponentChildren
  href?: string
  rotuloLink?: string
  /** Com capa, a manchete ocupa o lugar da pergunta e o número grande o lugar da frase. */
  capa?: Capa
}) {
  const c = props.capa
  if (c) {
    // o número ocupa a largura do cartão sem quebrar: o tamanho sai do número de letras (prefixo e unidade contam menos)
    const menor = (t?: string | null) => (t ? 0.5 + t.length * 0.45 : 0)
    const letras = c.numero.length + menor(c.prefixo) + menor(c.unidade)
    return (
      <Cartao titulo={c.manchete} controles={props.controles} classe="padrao capa" href={props.href} rotuloLink={props.rotuloLink}>
        <p class="capa-numero" style={{ '--letras': String(letras) }}>
          {c.prefixo && <><span class="capa-unidade">{c.prefixo}</span> </>}
          {c.numero}{c.unidade && <> <span class="capa-unidade">{c.unidade}</span></>}
        </p>
        {c.nota && <p class="capa-nota">{c.nota}</p>}
        <div class="capa-prova">{props.children}</div>
        <Detalhe resumo="Como foi calculado">{props.metodo}</Detalhe>
      </Cartao>
    )
  }
  return (
    <Cartao titulo={props.pergunta} controles={props.controles} classe="padrao" href={props.href} rotuloLink={props.rotuloLink}>
      <p class="mudou">{props.mudou}</p>
      {props.children}
      <Detalhe resumo="Como foi calculado">{props.metodo}</Detalhe>
    </Cartao>
  )
}
