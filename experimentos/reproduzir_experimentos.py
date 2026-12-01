"""
Reproduz os experimentos do relatório.

Para cada cenário de dados/cenarios.csv:
1. calcula o lote ótimo com SymPy (derivada = 0 e segunda derivada);
2. compara com a fórmula clássica de Harris, Q* = raiz(2DS/H);
3. compara com uma busca numérica (testa Q de 0,01 em 0,01);
4. salva tudo em experimentos/resultados.csv e desenha experimentos/curva_custo.png.

Como rodar (na pasta do projeto):
    python experimentos/reproduzir_experimentos.py
"""

import csv
import math
import os
import sys

PASTA_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PASTA_PROJETO)

from modelo import calcular_lote_economico, custo_total_numerico  # noqa: E402


def ler_numero_opcional(texto):
    if texto is None or texto.strip() == "":
        return None
    return float(texto)


def busca_numerica(demanda_anual, custo_pedido, custo_manter, limite_superior):
    melhor_quantidade = None
    melhor_custo = None
    quantidade = 0.01
    while quantidade <= limite_superior:
        custo = custo_total_numerico(quantidade, demanda_anual, custo_pedido, custo_manter)
        if melhor_custo is None or custo < melhor_custo:
            melhor_custo = custo
            melhor_quantidade = quantidade
        quantidade += 0.01
    return melhor_quantidade


def main():
    caminho_cenarios = os.path.join(PASTA_PROJETO, "dados", "cenarios.csv")
    caminho_resultados = os.path.join(PASTA_PROJETO, "experimentos", "resultados.csv")

    linhas_resultado = []
    with open(caminho_cenarios, encoding="utf-8") as arquivo:
        for cenario in csv.DictReader(arquivo):
            demanda_anual = float(cenario["demanda_anual"])
            custo_pedido = float(cenario["custo_pedido"])
            preco_unitario = float(cenario["preco_unitario"])
            taxa_manutencao = float(cenario["taxa_manutencao"])
            capacidade_estoque = ler_numero_opcional(cenario["capacidade_estoque"])
            lote_atual = ler_numero_opcional(cenario["lote_atual"])

            resultado = calcular_lote_economico(
                demanda_anual=demanda_anual,
                custo_pedido=custo_pedido,
                preco_unitario=preco_unitario,
                taxa_manutencao=taxa_manutencao,
                capacidade_estoque=capacidade_estoque,
                lote_atual=lote_atual,
            )

            custo_manter = taxa_manutencao * preco_unitario
            formula_harris = math.sqrt(2 * demanda_anual * custo_pedido / custo_manter)
            busca = busca_numerica(demanda_anual, custo_pedido, custo_manter, formula_harris * 3)

            linhas_resultado.append({
                "cenario": cenario["nome"],
                "q_sympy": resultado["lote_otimo_continuo"],
                "q_harris": round(formula_harris, 2),
                "q_busca_numerica": round(busca, 2),
                "segunda_derivada": resultado["valor_segunda_derivada"],
                "restricao_ativa": resultado["restricao_ativa"],
                "lote_recomendado": resultado["lote_recomendado"],
                "custo_recomendado": resultado["custo_total_recomendado"],
                "custo_atual": resultado["custo_atual"],
                "economia_anual": resultado["economia_anual"],
            })

    with open(caminho_resultados, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas_resultado[0].keys()))
        escritor.writeheader()
        escritor.writerows(linhas_resultado)

    for linha in linhas_resultado:
        print(linha)
    print("Resultados salvos em", caminho_resultados)

    desenhar_curva()


def desenhar_curva():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as pyplot
    except ImportError:
        print("matplotlib não instalado: gráfico não gerado.")
        return

    demanda_anual = 374
    custo_pedido = 80
    custo_manter = 0.20 * 170
    quantidades = [quantidade / 10 for quantidade in range(20, 1201)]
    custos = [custo_total_numerico(quantidade, demanda_anual, custo_pedido, custo_manter) for quantidade in quantidades]
    custo_pedidos = [(demanda_anual / quantidade) * custo_pedido for quantidade in quantidades]
    custo_estoque = [(quantidade / 2) * custo_manter for quantidade in quantidades]
    lote_otimo = math.sqrt(2 * demanda_anual * custo_pedido / custo_manter)

    pyplot.figure(figsize=(8, 4.5))
    pyplot.plot(quantidades, custos, label="Custo total CT(Q)", linewidth=2.5)
    pyplot.plot(quantidades, custo_pedidos, "--", label="Custo de pedir (D/Q)·S")
    pyplot.plot(quantidades, custo_estoque, "--", label="Custo de estocar (Q/2)·H")
    pyplot.axvline(lote_otimo, color="gray", linestyle=":", label="Q* = " + format(lote_otimo, ".1f"))
    pyplot.axvline(30, color="orange", linestyle=":", label="Capacidade do depósito = 30")
    pyplot.ylim(0, 4500)
    pyplot.xlabel("Q (sacos por pedido)")
    pyplot.ylabel("R$ por ano")
    pyplot.title("Custo anual da padaria em função do tamanho do pedido")
    pyplot.legend()
    pyplot.tight_layout()
    caminho_figura = os.path.join(PASTA_PROJETO, "experimentos", "curva_custo.png")
    pyplot.savefig(caminho_figura, dpi=150)
    print("Gráfico salvo em", caminho_figura)


if __name__ == "__main__":
    main()
