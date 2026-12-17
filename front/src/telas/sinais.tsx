import { useState } from 'preact/hooks'
import { Cartao } from '../componentes/cartoes'
import { useCarregar } from '../componentes/carregar'
import { Carregado, ChipSeveridade, ChipsFonte, Fontes, ListaSinais, Rodape, Topo, useModoPublico } from '../componentes/pecas'
import { dados } from '../dados'
import { AREA, frase, num } from '../formato'
import { link } from '../rotas'
import type { Regra, Sinal } from '../tipos'

/** Uma regra com casos, como linha da lista. A gravidade vai em texto, no selo da regra (D46, D50). */
function LinhaRegra({ r }: { r: Regra }) {
  const publico = useModoPublico()
  return (
    <li>
      <a href={link.regra(r.id)}>
        <ChipSeveridade severidade={r.severidade} area={r.area} />
        <span class="titulo">{r.nome}</span>
        <span>
          <strong class="num">{num(r.ativos)}</strong> {r.ativos === 1 ? 'caso' : 'casos'}{publico ? (r.ativos === 1 ? ' revisado' : ' revisados') : ''}
          {r.novos > 0 && r.novos !== r.ativos && <span class="apagado"> · {num(r.novos)} sem revisão</span>}
          {r.novos > 0 && r.novos === r.ativos && <span class="apagado"> · nenhum revisado ainda</span>}
        </span>
        <span class="apagado pequeno limiar">{frase(r.limiar)}</span>
        <ChipsFonte fontes={r.fontes} />
      </a>
    </li>
  )
}

/** A frase do vazio só fala em "área" quando há uma área escolhida no filtro. */
function vazio(publico: boolean, area: string): string {
  if (area === 'todas') return publico ? 'Nenhum sinal revisado ainda.' : 'Nenhum sinal por enquanto.'
  return publico ? 'Nenhum sinal revisado nesta área ainda.' : 'Nenhum sinal nesta área por enquanto.'
}

export function TelaSinais() {
  const regras = useCarregar(() => dados.regras(), [])
  const fontes = useCarregar(() => dados.fontes(), [])
  const [area, setArea] = useState('todas')
  const publico = fontes.dados?.modo === 'publico'
  // site público sem nenhum sinal revisado: em vez de filtros que não filtram nada, a tela explica o método
  const nenhum = publico && !!regras.dados && regras.dados.every((r) => r.ativos === 0)

  return (
    <>
      <Topo titulo="Sinais pra olhar" sub={`Pontos de atenção nos dados públicos de ${fontes.dados?.ente.nome ?? "da cidade"}`} />
      <main class="conteudo">
        {publico && !nenhum && (
          <p class="aviso">
            Aparecem aqui só os sinais que já foram revisados e confirmados. Cada um traz o que pode explicá-lo
            sem irregularidade.
          </p>
        )}
        <Carregado estado={regras} oque="os sinais">
          {(lista) => {
            const areas = [...new Set(lista.map((r) => r.area))]
            const filtradas = lista.filter((r) => area === 'todas' || r.area === area)
            const com = filtradas.filter((r) => r.ativos > 0)
            const sem = filtradas.filter((r) => r.ativos === 0)
            return (
              <>
                {nenhum ? (
                  <p class="aviso">
                    Ainda não há sinal revisado para mostrar. O painel calcula os sinais a cada coleta, e cada um só
                    aparece aqui depois de uma revisão humana. Abaixo, as {num(lista.length)} regras que ele aplica,
                    com o que cada uma procura e o que pode explicá-la.
                  </p>
                ) : (
                  <>
                    <div class="filtros" role="group" aria-label="Filtrar por área">
                      {['todas', ...areas].map((a) => (
                        <button key={a} type="button" class="filtro" aria-pressed={area === a} onClick={() => setArea(a)}>
                          {a === 'todas' ? 'Todos' : AREA[a] ?? a}
                        </button>
                      ))}
                    </div>
                    <Cartao titulo={publico ? 'Regras com casos revisados' : 'Regras com casos'}>
                      {com.length ? <ul class="lista">{com.map((r) => <LinhaRegra key={r.id} r={r} />)}</ul>
                        : <p class="vazio">{vazio(publico, area)}</p>}
                    </Cartao>
                  </>
                )}
                {sem.length > 0 && (
                  <Cartao titulo={nenhum ? 'O que o painel olha' : publico ? 'Regras sem sinal revisado' : 'Sem casos hoje'}>
                    <ul class="lista">
                      {sem.map((r) => (
                        <li key={r.id}>
                          <a href={link.regra(r.id)}>
                            <span class="titulo">{r.nome}</span>
                            <span class="apagado pequeno limiar">{frase(r.limiar)}</span>
                          </a>
                        </li>
                      ))}
                    </ul>
                  </Cartao>
                )}
              </>
            )
          }}
        </Carregado>
        <Rodape />
      </main>
    </>
  )
}

type Ordem = 'valor' | 'recente'

function ordenar(sinais: Sinal[], ordem: Ordem): Sinal[] {
  const copia = [...sinais]
  if (ordem === 'valor') copia.sort((a, b) => (b.valor_observado ?? -Infinity) - (a.valor_observado ?? -Infinity))
  else copia.sort((a, b) => (b.quando ?? '').localeCompare(a.quando ?? ''))
  return copia
}

export function TelaRegra({ id }: { id: string }) {
  const regras = useCarregar(() => dados.regras(), [])
  const sinais = useCarregar(() => dados.sinais(), [])
  const [ordem, setOrdem] = useState<Ordem>('valor')
  const publico = useModoPublico()

  return (
    <Carregado estado={regras} oque="a regra">
      {(lista) => {
        const r = lista.find((x) => x.id === id)
        if (!r) {
          return (
            <>
              <Topo titulo="Regra não encontrada" volta={link.sinais()} />
              <main class="conteudo"><p class="vazio">Não existe a regra {id}.</p></main>
            </>
          )
        }
        return (
          <>
            <Topo titulo={r.nome} sub={<ChipSeveridade severidade={r.severidade} area={r.area} />} volta={link.sinais()} />
            <main class="conteudo">
              <Cartao titulo="Quando aparece">
                <p>{frase(r.limiar)}</p>
                <div class="bloco"><span class="rotulo">Base legal</span><p>{r.base_legal}</p></div>
              </Cartao>
              <Cartao suave titulo="Pode ser normal se">
                <p>{r.pode_ser_normal_se}</p>
              </Cartao>
              <Cartao titulo="Como verificar">
                <p>{r.como_verificar}</p>
              </Cartao>

              <Cartao titulo={`${num(r.ativos)} ${r.ativos === 1 ? 'caso' : 'casos'}${publico ? (r.ativos === 1 ? ' revisado' : ' revisados') : ''}`}
                controles={
                  <div class="filtros" role="group" aria-label="Ordenar casos">
                    <button type="button" class="filtro" aria-pressed={ordem === 'valor'} onClick={() => setOrdem('valor')}>Maior valor</button>
                    <button type="button" class="filtro" aria-pressed={ordem === 'recente'} onClick={() => setOrdem('recente')}>Mais recente</button>
                  </div>
                }>
                <Carregado estado={sinais} oque="os casos">
                  {(todos) => (
                    <ListaSinais
                      sinais={ordenar(todos.filter((s) => s.regra_id === r.id), ordem)}
                      formato={r.observado?.formato}
                      rotulo={r.observado?.rotulo}
                      vazio="Nenhum caso nos dados de hoje."
                    />
                  )}
                </Carregado>
              </Cartao>
              <Fontes fontes={r.fontes} />
              <Rodape />
            </main>
          </>
        )
      }}
    </Carregado>
  )
}
