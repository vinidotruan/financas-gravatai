import { urlArquivoDiagnostico } from '../dados'
import { dataHora, FONTE, num, tamanho } from '../formato'
import type { ArquivoDiagnostico, EventoDiagnostico, ExecucaoDiagnostico } from '../tipos'
import { Cartao } from './cartoes'

export const ETAPA: Record<string, string> = {
  coleta: 'Coleta', processar: 'Processar', conferir: 'Conferir', publicar: 'Publicar',
}

// verde: a etapa foi cumprida. Âmbar: pede atenção. Falha não usa vermelho, que é só do limite da lei
// (D50): vai no selo forte, pelo peso e pelo texto.
const SITUACAO: Record<ExecucaoDiagnostico['situacao'], { texto: string; chip: string }> = {
  ok: { texto: 'ok', chip: 'ok' },
  com_problemas: { texto: 'com problemas', chip: 'atencao' },
  falhou: { texto: 'falhou', chip: 'forte' },
}

const CLASSE_EVENTO: Record<string, string> = { erro: 'forte', aviso: 'atencao' }

const TIPO_ARQUIVO: Record<ArquivoDiagnostico['tipo'], string> = {
  eventos: 'Eventos', log: 'Log', dump: 'Dump', resposta: 'Resposta',
}

export function ListaEventos(props: { eventos: EventoDiagnostico[] }) {
  if (!props.eventos.length) return <p class="apagado pequeno">Nenhum evento registrado.</p>
  return (
    <ul class="eventos">
      {props.eventos.map((e, i) => (
        <li key={`${e.quando}-${e.codigo}-${i}`}>
          <div class="chips">
            <span class={`chip ${CLASSE_EVENTO[e.tipo] ?? ''}`}>{e.tipo}</span>
            {e.fonte && <span class="chip fonte">{FONTE[e.fonte] ?? e.fonte}</span>}
            {e.passo && <span class="chip fonte">{e.passo}</span>}
            {e.quantidade != null && <span class="chip fonte">{num(e.quantidade)}</span>}
          </div>
          <span class="evento-mensagem">{e.mensagem}</span>
          <span class="apagado pequeno mono evento-mensagem">{dataHora(e.quando)} · {e.codigo}{e.arquivo ? ` · ${e.arquivo}` : ''}</span>
        </li>
      ))}
    </ul>
  )
}

export function ListaArquivos(props: { execucao: string; arquivos: ArquivoDiagnostico[] }) {
  if (!props.arquivos.length) return <p class="apagado pequeno">Nenhum arquivo guardado.</p>
  return (
    <ul class="arquivos">
      {props.arquivos.map((a) => (
        <li key={a.nome}>
          <a class="arquivo-nome" href={urlArquivoDiagnostico(props.execucao, a.nome)} download={a.nome}>{a.nome}</a>
          <span class="apagado pequeno mono">{tamanho(a.bytes)}</span>
          <span class="apagado pequeno">{TIPO_ARQUIVO[a.tipo] ?? a.tipo}{a.descricao ? `: ${a.descricao}` : ''}</span>
        </li>
      ))}
    </ul>
  )
}

export function CartaoExecucao(props: { execucao: ExecucaoDiagnostico }) {
  const x = props.execucao
  const s = SITUACAO[x.situacao]
  return (
    <Cartao classe="execucao"
      titulo={<span class="linha-topo"><span>{ETAPA[x.etapa] ?? x.etapa}</span><span class={`chip ${s.chip}`}>{s.texto}</span></span>}>
      <span class="apagado pequeno">
        {dataHora(x.inicio)}{x.commit ? ` · commit ${x.commit}` : ' · execução local'}
      </span>
      {x.url_actions && <a class="pequeno" href={x.url_actions} target="_blank" rel="noopener">Ver o run no GitHub ↗</a>}
      <div class="bloco">
        <span class="rotulo">Eventos ({x.contagem.erro} {x.contagem.erro === 1 ? 'erro' : 'erros'}, {x.contagem.aviso} {x.contagem.aviso === 1 ? 'aviso' : 'avisos'})</span>
        <ListaEventos eventos={x.eventos} />
      </div>
      <div class="bloco">
        <span class="rotulo">Arquivos para baixar</span>
        <ListaArquivos execucao={x.id} arquivos={x.arquivos} />
      </div>
    </Cartao>
  )
}
