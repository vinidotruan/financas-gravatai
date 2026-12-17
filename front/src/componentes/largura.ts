import type { RefObject } from 'preact'
import { useLayoutEffect, useRef, useState } from 'preact/hooks'

/** Largura real da caixa, em px. O gráfico desenha nessa largura, e assim 1 unidade do SVG é 1 px na
 *  tela: o texto do gráfico segue a escala de tokens.css em qualquer tamanho de tela (D50). */
export function useLargura(padrao = 328): [RefObject<HTMLDivElement>, number] {
  const ref = useRef<HTMLDivElement>(null)
  const [largura, setLargura] = useState(padrao)
  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    const medir = () => {
      const n = Math.round(el.clientWidth)
      if (n > 0) setLargura(n)
    }
    medir()
    if (typeof ResizeObserver === 'undefined') return
    const observador = new ResizeObserver(medir)
    observador.observe(el)
    return () => observador.disconnect()
  }, [])
  return [ref, largura]
}
