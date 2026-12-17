/* Legenda curta dos gráficos (D50): todo gráfico com mais de uma cor diz o que cada uma é, e todo
   limite tem nome, valor e traço próprio. A cor nunca vai sozinha. */

export type Marca =
  | 'contexto'        // cinza: comparação
  | 'foco'            // azul: o dado de que a frase fala
  | 'cumprido'        // verde: chegou ou foi cumprido
  | 'vazada'          // contorno: o todo que ainda não chegou
  | 'vazada-foco'     // contorno azul: o ano escolhido, em gráfico de coluna vazada
  | 'referencia'      // traço tracejado na cor do texto: mediana, mínimo, média
  | 'lim-alerta'      // âmbar pontilhado
  | 'lim-prudencial'  // âmbar tracejado
  | 'lim-maximo'      // vermelho contínuo

export interface ItemLegenda { marca: Marca; texto: string }

export function Legenda({ itens }: { itens: ItemLegenda[] }) {
  if (!itens.length) return null
  return (
    <ul class="legenda-grafico">
      {itens.map((i) => (
        <li key={`${i.marca}-${i.texto}`}><i class={`marca ${i.marca}`} aria-hidden="true" />{i.texto}</li>
      ))}
    </ul>
  )
}
