import { useState } from 'preact/hooks'
import { type Capa, Cartao, CartaoCapa } from '../componentes/cartoes'
import { useCarregar } from '../componentes/carregar'
import { BlocoPadrao, ColunasAno, type PontoAno } from '../componentes/padrao'
import { Carregado, ChipCargo, Fontes, Foto, Rodape, Topo } from '../componentes/pecas'
import { type Linha, Ranking } from '../componentes/ranking'
import { dados } from '../dados'
import { data, num } from '../formato'
import { link } from '../rotas'
import type { Pedido, Pedidos } from '../tipos'

type Ano = number | 'todos'
const TODOS = 'Todos os temas'

function somar<T extends { ano: number; tema: string; pedidos: number }>(
  linhas: T[], ano: Ano, tema: string | undefined, chave: (l: T) => string, rotulo: (l: T) => Omit<Linha, 'n' | 'chave'>,
): Linha[] {
  const acc = new Map<string, Linha>()
  for (const l of linhas) {
    if (ano !== 'todos' && l.ano !== ano) continue
    if (tema && l.tema !== tema) continue
    const k = chave(l)
    const atual = acc.get(k) ?? { chave: k, ...rotulo(l), n: 0 }
    atual.n += l.pedidos
    acc.set(k, atual)
  }
  return [...acc.values()].sort((a, b) => b.n - a.n || a.nome.localeCompare(b.nome))
}

function BlocoPedidosAno({ p, tema, ano }: { p: Pedidos; tema?: string; ano: Ano }) {
  const pontos: PontoAno[] = p.cobertura.map((c) => ({
    ano: c.ano,
    valor: p.por_tema.filter((l) => l.ano === c.ano && (!tema || l.tema === tema)).reduce((s, l) => s + l.pedidos, 0),
    parcial: c.parcial === 'corrente' ? `até ${data(c.ate).slice(0, 5)}` : null,
  }))
  if (!pontos.some((x) => x.valor > 0)) return null
  const completos = pontos.filter((x) => !x.parcial)
  let frase = 'Ainda não há dois anos completos para comparar.'
  // a capa (D51) só existe quando há um ano com mais pedidos; nos outros casos fica a pergunta com a frase
  let capa: Capa | undefined
  if (completos.length >= 2) {
    const mais = completos.reduce((a, b) => (b.valor > a.valor ? b : a))
    const menos = completos.reduce((a, b) => (b.valor < a.valor ? b : a))
    frase = mais.valor === menos.valor
      ? `Os anos completos tiveram o mesmo número de pedidos: ${num(mais.valor)} por ano.`
      : `Entre os anos completos, ${mais.ano} teve mais pedidos (${num(mais.valor)}) e ${menos.ano} teve menos (${num(menos.valor)}).`
    if (mais.valor !== menos.valor) {
      capa = {
        manchete: `O ano completo com mais pedidos${tema ? ` de ${tema}` : ''} foi ${mais.ano}, com`,
        valor: num(mais.valor), unidade: mais.valor === 1 ? 'pedido' : 'pedidos',
        nota: <>{menos.ano} teve menos: <strong>{num(menos.valor)}</strong>.</>,
      }
    }
  }
  return (
    <BlocoPadrao pergunta={tema ? `Os pedidos de ${tema} aumentaram?` : 'Os pedidos aumentaram?'} mudou={frase} capa={capa}
      metodo={<>
        <p>Contam os pedidos de providência e as indicações, pelo ano da proposição na Câmara.</p>
        <p>A numeração dos pedidos continua de um ano para o outro dentro da mesma legislatura, então um número alto no começo do ano não é falta de dado.</p>
        <p>O ano hachurado ainda não fechou e por isso não entra na frase.</p>
        <p>Um pedido feito não diz se a prefeitura atendeu.</p>
      </>}>
      <ColunasAno pontos={pontos} formato={num} rotuloValor="Pedidos" destaque={ano === 'todos' ? undefined : ano}
        rotuloDestaque="o ano escolhido no filtro" />
    </BlocoPadrao>
  )
}

function FiltroAno({ anos, ano, mudar }: { anos: number[]; ano: Ano; mudar: (a: Ano) => void }) {
  return (
    <div class="filtros" role="group" aria-label="Filtrar por ano">
      <button type="button" class="filtro" aria-pressed={ano === 'todos'} onClick={() => mudar('todos')}>Todos</button>
      {anos.map((a) => (
        <button key={a} type="button" class="filtro mono" aria-pressed={ano === a} onClick={() => mudar(a)}>{a}</button>
      ))}
    </div>
  )
}

function FiltroTema({ temas, tema, mudar }: { temas: string[]; tema?: string; mudar: (t?: string) => void }) {
  return (
    <>
      <label class="sr" for="tema">Tema</label>
      <select id="tema" class="seletor" value={tema ?? TODOS}
        onChange={(e) => { const v = (e.target as HTMLSelectElement).value; mudar(v === TODOS ? undefined : v) }}>
        <option>{TODOS}</option>
        {temas.map((t) => <option key={t}>{t}</option>)}
      </select>
    </>
  )
}

export function TelaPedidos({ tema }: { tema?: string }) {
  const pedidos = useCarregar(() => dados.pedidos(), [])
  const [ano, setAno] = useState<Ano>('todos')

  return (
    <>
      <Topo titulo="Pedidos à prefeitura" sub="O que os vereadores pediram: obras, placas, limpeza, iluminação" />
      <main class="conteudo">
        <Carregado estado={pedidos} oque="os pedidos">
          {(p: Pedidos) => {
            if (!p.total) return <p class="vazio">Ainda não há pedidos coletados da Câmara.</p>
            const filtro = (l: { ano: number; tema: string }) => (ano === 'todos' || l.ano === ano) && (!tema || l.tema === tema)
            const total = p.por_tema.filter(filtro).reduce((s, l) => s + l.pedidos, 0)
            const semBairro = p.sem_bairro.filter(filtro).reduce((s, l) => s + l.pedidos, 0)
            const vereadores = somar(p.por_vereador, ano, tema, (l) => String(l.id),
              (l) => ({ nome: l.nome, cargo: l.cargo, detalhe: l.partido ?? undefined, href: link.vereador(l.id), foto: l.foto }))
            const temas = somar(p.por_tema, ano, undefined, (l) => l.tema,
              (l) => ({ nome: l.tema, href: link.pedidos(l.tema) }))
            const bairros = somar(p.por_bairro, ano, tema, (l) => String(l.id), (l) => ({ nome: l.nome }))
            return (
              <>
                <FiltroAno anos={p.anos} ano={ano} mudar={setAno} />
                <FiltroTema temas={p.temas} tema={tema} mudar={(t) => { location.hash = link.pedidos(t) }} />
                <CartaoCapa capa={{
                  manchete: `${tema ?? 'Todos os temas'}, ${ano === 'todos' ? 'em todos os anos' : `em ${ano}`}`,
                  valor: num(total), unidade: total === 1 ? 'pedido' : 'pedidos',
                  nota: 'de providência e indicações.',
                }} />

                <BlocoPedidosAno p={p} tema={tema} ano={ano} />

                <Cartao titulo="Quem mais pediu">
                  <Ranking linhas={vereadores} vazio="Nenhum pedido com esse filtro." />
                  <p class="apagado pequeno">Pedido assinado por mais de um vereador conta para cada um, então a soma pode passar do total.</p>
                </Cartao>

                {!tema && (
                  <Cartao titulo="Por tema">
                    <Ranking linhas={temas} vazio="Nenhum pedido nesse ano." />
                  </Cartao>
                )}

                <Cartao titulo="Por bairro">
                  <Ranking linhas={bairros} vazio="Nenhum pedido com bairro identificado." />
                  {semBairro > 0 && <p class="apagado pequeno">{num(semBairro)} pedidos sem bairro identificado pela Câmara.</p>}
                </Cartao>

                <p class="aviso pequeno">
                  O tema vem de palavras da ementa (arquivo <code>slf/temas.yaml</code>) e pode errar. Um pedido feito não diz se a
                  prefeitura atendeu: a Câmara não publica essa resposta junto.
                </p>
                <Fontes fontes={p.fontes} />
              </>
            )
          }}
        </Carregado>
        <Rodape />
      </main>
    </>
  )
}

const LIMITE = 100

function ItemPedido({ p }: { p: Pedido }) {
  return (
    <li>
      <div class="item">
        <span class="linha-topo apagado pequeno">
          <span>{p.especie} <span class="mono">{p.numero}/{p.ano}</span></span>
        </span>
        <span>{p.ementa}</span>
        <span class="chips">
          <a class="chip" href={link.pedidos(p.tema)}>{p.tema}</a>
          {p.bairros && <span class="chip">{p.bairros}</span>}
        </span>
        {p.situacao && (
          <span class="situacao">Na Câmara: <strong>{p.situacao}</strong>{p.situacao_data && <> em <span class="mono">{data(p.situacao_data)}</span></>}</span>
        )}
        {p.url && <a class="pequeno" href={p.url} target="_blank" rel="noopener">Ver na Câmara ↗</a>}
      </div>
    </li>
  )
}

export function TelaVereador({ id }: { id: string }) {
  const v = useCarregar(() => dados.vereador(id), [id])
  const [ano, setAno] = useState<Ano>('todos')
  const [tema, setTema] = useState<string | undefined>(undefined)

  return (
    <Carregado estado={v} oque="o vereador">
      {(ver) => {
        const anos = [...new Set(ver.pedidos.map((p) => p.ano))].sort((a, b) => b - a)
        const temasPresentes = [...new Set(ver.pedidos.map((p) => p.tema))].sort()
        const filtrados = ver.pedidos.filter((p) => (ano === 'todos' || p.ano === ano) && (!tema || p.tema === tema))
        const porTema = new Map<string, number>()
        for (const p of ver.pedidos.filter((p) => ano === 'todos' || p.ano === ano)) porTema.set(p.tema, (porTema.get(p.tema) ?? 0) + 1)
        const temas: Linha[] = [...porTema.entries()].map(([t, n]) => ({ chave: t, nome: t, n })).sort((a, b) => b.n - a.n)
        const mostrados = filtrados.slice(0, LIMITE)
        return (
          <>
            <Topo titulo={ver.nome} volta={link.pedidos()} avatar={<Foto arquivo={ver.foto} nome={ver.nome} grande />}
              sub={<><ChipCargo cargo={ver.cargo} />{ver.cargo && ver.partido && ' '}{ver.partido}</>} />
            <main class="conteudo">
              <FiltroAno anos={anos} ano={ano} mudar={setAno} />
              <CartaoCapa capa={{
                manchete: `Pedidos ${ano === 'todos' ? 'em todos os anos' : `em ${ano}`}`,
                valor: num(temas.reduce((s, t) => s + t.n, 0)),
              }} />
              <Cartao titulo="Por tema">
                <Ranking linhas={temas} vazio="Nenhum pedido nesse ano." />
              </Cartao>
              <Cartao titulo="Pedidos" controles={<FiltroTema temas={temasPresentes} tema={tema} mudar={setTema} />}>
                <p class="apagado pequeno">
                  {filtrados.length > LIMITE
                    ? `Mostrando os ${LIMITE} mais recentes de ${num(filtrados.length)}. Filtre por ano ou tema para ver os outros.`
                    : `${num(filtrados.length)} ${filtrados.length === 1 ? 'pedido' : 'pedidos'}, do mais recente para o mais antigo.`}
                </p>
                {mostrados.length ? <ul class="lista">{mostrados.map((p) => <ItemPedido key={p.id} p={p} />)}</ul>
                  : <p class="vazio">Nenhum pedido com esse filtro.</p>}
              </Cartao>
              <Fontes fontes={ver.fontes} />
              <Rodape />
            </main>
          </>
        )
      }}
    </Carregado>
  )
}
