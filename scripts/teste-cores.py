"""Teste das cores dos dados do painel (D50). Só biblioteca padrão: `python3 scripts/teste-cores.py`.

Para cada tema, mostra o contraste de cada cor com o cartão (WCAG) e a distância entre cada par de
cores em OKLab (x100), na visão normal e nas três simulações de daltonismo de Machado, Oliveira e
Fernandes (2009), severidade 1,0. Rode de novo se mudar algum valor em `front/src/tokens.css`.
"""

import itertools

# Matrizes de simulação de Machado, Oliveira e Fernandes (2009), severidade 1,0, em RGB linear.
VISOES = {
    "normal": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
    "protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "tritan": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}

# Os mesmos valores de `front/src/tokens.css`: fundo do cartão e as cinco cores de dado e limite.
TEMAS = (
    (
        "claro",
        "#ffffff",
        {"contexto": "#8c939a", "foco": "#2a78d6", "chegou": "#0a7a52", "atencao": "#b54708", "alto": "#b42318"},
    ),
    (
        "escuro",
        "#1c1e21",
        {"contexto": "#6b7178", "foco": "#5b9df0", "chegou": "#3dd68c", "atencao": "#f2b37a", "alto": "#f59a8f"},
    ),
)


def linear(canal: float) -> float:
    return canal / 12.92 if canal <= 0.04045 else ((canal + 0.055) / 1.055) ** 2.4


def rgb(cor: str) -> list[float]:
    return [linear(int(cor[i : i + 2], 16) / 255) for i in (1, 3, 5)]


def luminancia(cor: str) -> float:
    r, g, b = rgb(cor)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: str, b: str) -> float:
    """Razão de contraste da WCAG entre duas cores."""
    maior, menor = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (maior + 0.05) / (menor + 0.05)


def oklab(canais: list[float]) -> tuple[float, float, float]:
    r, g, b = (min(1, max(0, v)) for v in canais)
    longo = (0.4122214708 * r + 0.5363325363 * g + 0.0514459945 * b) ** (1 / 3)
    medio = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    curto = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (
        0.2104542553 * longo + 0.793617785 * medio - 0.0040720468 * curto,
        1.9779984951 * longo - 2.428592205 * medio + 0.4505937099 * curto,
        0.0259040371 * longo + 0.7821152718 * medio - 0.8086757660 * curto,
    )


def como_visto(cor: str, visao: str) -> tuple[float, float, float]:
    canais = rgb(cor)
    return oklab([sum(VISOES[visao][i][j] * canais[j] for j in range(3)) for i in range(3)])


def distancia(a: str, b: str, visao: str) -> float:
    """Distância entre duas cores em OKLab (x100), como vistas por quem tem a visão dada."""
    pares = zip(como_visto(a, visao), como_visto(b, visao), strict=True)
    return 100 * sum((x - y) ** 2 for x, y in pares) ** 0.5


def main() -> None:
    for nome, fundo, cores in TEMAS:
        print(nome, {k: round(contraste(v, fundo), 1) for k, v in cores.items()})
        for a, b in itertools.combinations(cores, 2):
            print("  ", a, b, {v: round(distancia(cores[a], cores[b], v)) for v in VISOES})


if __name__ == "__main__":
    main()
