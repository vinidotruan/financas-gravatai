import { createContext, type ComponentChildren } from 'preact'
import { useContext, useId, useState } from 'preact/hooks'

/* A anatomia de todo bloco do painel (D50), na mesma ordem em qualquer tela:
   título, resposta (frase ou número), gráfico ou lista, nota, método e link.
   O título fica sempre dentro do cartão. Tela com muitos cartões junta por assunto em grupos. */

/** Dentro de um grupo o título do cartão desce um nível (h3), para a ordem dos títulos fazer sentido. */
const NivelTitulo = createContext<2 | 3>(2)

export function Cartao(props: {
  titulo?: ComponentChildren
  /** Seletor ou filtro que muda só este cartão; fica logo abaixo do título. */
  controles?: ComponentChildren
  children?: ComponentChildren
  href?: string
  rotuloLink?: string
  /** Fundo cinza, para o aviso que explica ("Pode ser normal se"). */
  suave?: boolean
  classe?: string
}) {
  const Titulo = useContext(NivelTitulo) === 3 ? 'h3' : 'h2'
  return (
    <section class={`cartao ${props.suave ? 'suave' : ''} ${props.classe ?? ''}`}>
      {props.titulo && <Titulo class="titulo-cartao">{props.titulo}</Titulo>}
      {props.controles && <div class="controles">{props.controles}</div>}
      {props.children}
      {props.href && <a class="ver" href={props.href}>{props.rotuloLink ?? 'Ver mais'}</a>}
    </section>
  )
}

/** Cartões do mesmo assunto, com um título acima. Sem título, só separa do grupo anterior. */
export function Grupo(props: { titulo?: string; children: ComponentChildren }) {
  return (
    <section class="grupo">
      {props.titulo && <h2 class="titulo-grupo">{props.titulo}</h2>}
      <NivelTitulo.Provider value={props.titulo ? 3 : 2}>{props.children}</NivelTitulo.Provider>
    </section>
  )
}

/** Cartão do Início (D44): o título é a pergunta. */
export function CartaoPergunta(props: {
  pergunta: string; children: ComponentChildren; href?: string; rotuloLink?: string
}) {
  return <Cartao titulo={props.pergunta} href={props.href} rotuloLink={props.rotuloLink}>{props.children}</Cartao>
}

/** Dois ou três números lado a lado, cada um com o nome em cima e, se tiver, uma nota embaixo. */
export interface Numero { rotulo: string; valor: ComponentChildren; notas?: ComponentChildren[] }
export function Numeros({ itens }: { itens: Numero[] }) {
  return (
    <dl class={`numeros ${itens.length === 3 ? 'tres' : ''}`}>
      {itens.map((n) => (
        <div key={n.rotulo}>
          <dt class="rotulo">{n.rotulo}</dt>
          <dd class="valor">{n.valor}</dd>
          {n.notas?.filter(Boolean).map((nota, i) => <dd key={i} class="apagado pequeno">{nota}</dd>)}
        </div>
      ))}
    </dl>
  )
}

/** A barra horizontal do painel. Cinza compara; verde ("cumprido") diz que chegou (D50). */
export function Barra({ fracao, cumprido }: { fracao: number; cumprido?: boolean }) {
  const f = Number.isFinite(fracao) ? Math.min(1, Math.max(0, fracao)) : 0
  return <span class={`barra ${cumprido ? 'cumprido' : ''}`} aria-hidden="true"><i style={{ transform: `scaleX(${f})` }} /></span>
}

/** Uma linha das barras: o nome, o valor formatado e, se tiver, o link. */
export interface LinhaValor { chave: string; nome: string; valor: number; href?: string }

/** Barras horizontais proporcionais ao maior valor, com o valor à direita. */
export function BarrasValor({ linhas, formato }: { linhas: LinhaValor[]; formato: (n: number) => string }) {
  if (!linhas.length) return null
  const maior = Math.max(...linhas.map((l) => l.valor))
  return (
    <ul class="barras-valor">
      {linhas.map((l) => {
        const conteudo = (
          <>
            <span class="linha-topo"><span class="nome">{l.nome}</span><span class="num">{formato(l.valor)}</span></span>
            <Barra fracao={maior > 0 ? l.valor / maior : 0} />
          </>
        )
        return <li key={l.chave}>{l.href ? <a href={l.href}>{conteudo}</a> : <span class="item-barra">{conteudo}</span>}</li>
      })}
    </ul>
  )
}

/** Quanto de um todo já chegou (transferido sobre indicado). Verde: é o "chegou" da regra de cores. */
export function BarraProgresso({ parte, todo, rotulo }: { parte: number; todo: number; rotulo: string }) {
  const fracao = todo > 0 ? Math.min(1, Math.max(0, parte / todo)) : 0
  return (
    <div class="barra progresso cumprido" role="img" aria-label={rotulo}><i style={{ transform: `scaleX(${fracao})` }} /></div>
  )
}

/** Texto que abre e fecha ("Como foi calculado"). A altura anima pela grade, sem medir nada. */
export function Detalhe({ resumo, children }: { resumo: ComponentChildren; children: ComponentChildren }) {
  const [aberto, setAberto] = useState(false)
  const id = useId()
  return (
    <div class="detalhe" data-aberto={aberto ? '' : undefined}>
      <button type="button" class="detalhe-botao" aria-expanded={aberto} aria-controls={id} onClick={() => setAberto(!aberto)}>
        <span>{resumo}</span>
        <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 6l4 4 4-4" /></svg>
      </button>
      <div class="detalhe-painel" id={id} inert={!aberto}>
        <div class="detalhe-dentro">{children}</div>
      </div>
    </div>
  )
}
