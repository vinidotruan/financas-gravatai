import { useState } from 'preact/hooks'
import { useCarregar } from '../componentes/carregar'
import { CartaoExecucao, ETAPA } from '../componentes/diagnostico'
import { Carregado, Topo } from '../componentes/pecas'
import { dados } from '../dados'
import { link } from '../rotas'

export function TelaDiagnostico() {
  const indice = useCarregar(() => dados.diagnostico(), [])
  const [etapa, setEtapa] = useState('todas')

  return (
    <>
      <Topo
        titulo="Diagnóstico das execuções"
        sub="O que deu errado em cada etapa, nos últimos 30 dias, com os arquivos para baixar"
        volta={link.fontes()}
      />
      <main class="conteudo">
        <div class="filtros" role="group" aria-label="Etapa">
          {['todas', ...Object.keys(ETAPA)].map((e) => (
            <button key={e} type="button" class="filtro" aria-pressed={etapa === e} onClick={() => setEtapa(e)}>
              {e === 'todas' ? 'Todas' : ETAPA[e]}
            </button>
          ))}
        </div>
        <Carregado estado={indice} oque="o diagnóstico">
          {(i) => {
            const lista = [...i.execucoes]
              .filter((x) => etapa === 'todas' || x.etapa === etapa)
              .sort((a, b) => b.inicio.localeCompare(a.inicio))
            return lista.length === 0
              ? <p class="vazio">Nenhuma execução registrada ainda.</p>
              : <div class="secao">{lista.map((x) => <CartaoExecucao key={x.id} execucao={x} />)}</div>
          }}
        </Carregado>
      </main>
    </>
  )
}
