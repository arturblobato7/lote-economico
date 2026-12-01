"""
Modelo matemático do Lote Econômico de Compra (LEC), feito com SymPy.

Problema: uma padaria compra farinha várias vezes por ano.
- Se compra pouco por pedido, faz muitos pedidos e paga muito frete.
- Se compra muito por pedido, gasta para guardar o estoque.
Queremos a quantidade por pedido (Q) que deixa o custo total do ano no mínimo.

Função objetivo (custo total anual que depende de Q):
    CT(Q) = (D / Q) * S + (Q / 2) * H

    D = demanda anual (sacos por ano)
    S = custo de fazer um pedido (frete + tempo), em R$
    H = custo de manter um saco em estoque por um ano, em R$  (H = taxa * preço)
    Q = quantidade comprada em cada pedido (variável de decisão)

Domínio: 0 < Q <= capacidade do depósito.
"""

import math

import sympy


DIAS_FUNCIONAMENTO_PADRAO = 312


class ErroDeEntrada(ValueError):
    """Erro de validação dos dados digitados pelo usuário."""


def montar_modelo_simbolico():
    """Monta a função custo e as derivadas com letras (sem números)."""
    quantidade, demanda, custo_pedido, custo_manter = sympy.symbols("Q D S H", positive=True)

    custo_total = (demanda / quantidade) * custo_pedido + (quantidade / 2) * custo_manter
    primeira_derivada = sympy.diff(custo_total, quantidade)
    segunda_derivada = sympy.diff(custo_total, quantidade, 2)

    pontos_criticos = sympy.solve(sympy.Eq(primeira_derivada, 0), quantidade)

    if len(pontos_criticos) == 0:
        raise RuntimeError("A derivada não tem raiz positiva; verifique o modelo.")

    ponto_critico = sympy.simplify(pontos_criticos[0])

    return {
        "simbolos": (quantidade, demanda, custo_pedido, custo_manter),
        "custo_total": custo_total,
        "primeira_derivada": sympy.simplify(primeira_derivada),
        "segunda_derivada": sympy.simplify(segunda_derivada),
        "ponto_critico": ponto_critico,
    }


def validar_entrada(demanda_anual, custo_pedido, preco_unitario, taxa_manutencao, capacidade_estoque, lote_atual):
    if demanda_anual <= 0:
        raise ErroDeEntrada("A demanda anual precisa ser maior que zero.")
    if custo_pedido <= 0:
        raise ErroDeEntrada("O custo por pedido precisa ser maior que zero.")
    if preco_unitario <= 0:
        raise ErroDeEntrada("O preço unitário precisa ser maior que zero.")
    if taxa_manutencao <= 0 or taxa_manutencao >= 1:
        raise ErroDeEntrada("A taxa de manutenção deve estar entre 0 e 1 (ex.: 0.20 para 20% ao ano).")
    if capacidade_estoque is not None and capacidade_estoque < 1:
        raise ErroDeEntrada("A capacidade do depósito precisa ser de pelo menos 1 unidade.")
    if lote_atual is not None and lote_atual <= 0:
        raise ErroDeEntrada("O lote atual precisa ser maior que zero.")


def custo_total_numerico(quantidade, demanda_anual, custo_pedido, custo_manter):
    custo_dos_pedidos = (demanda_anual / quantidade) * custo_pedido
    custo_do_estoque = (quantidade / 2) * custo_manter
    return custo_dos_pedidos + custo_do_estoque


def calcular_lote_economico(
    demanda_anual,
    custo_pedido,
    preco_unitario,
    taxa_manutencao,
    capacidade_estoque=None,
    lote_atual=None,
    dias_funcionamento=DIAS_FUNCIONAMENTO_PADRAO,
):
    """Calcula a quantidade ótima por pedido e explica a escolha passo a passo."""
    validar_entrada(demanda_anual, custo_pedido, preco_unitario, taxa_manutencao, capacidade_estoque, lote_atual)

    modelo = montar_modelo_simbolico()
    quantidade, demanda, custo, custo_manter = modelo["simbolos"]

    custo_manter_unitario = taxa_manutencao * preco_unitario
    valores = {
        demanda: demanda_anual,
        custo: custo_pedido,
        custo_manter: custo_manter_unitario,
    }

    # Passo 1: ponto crítico (onde a primeira derivada é zero)
    lote_otimo_continuo = float(modelo["ponto_critico"].subs(valores))

    # Passo 2: sinal da segunda derivada no ponto crítico
    valores_com_quantidade = dict(valores)
    valores_com_quantidade[quantidade] = lote_otimo_continuo
    valor_segunda_derivada = float(modelo["segunda_derivada"].subs(valores_com_quantidade))
    eh_minimo = valor_segunda_derivada > 0

    # Passo 3: respeitar o domínio (capacidade do depósito)
    restricao_ativa = False
    lote_escolhido_continuo = lote_otimo_continuo
    if capacidade_estoque is not None and lote_otimo_continuo > capacidade_estoque:
        restricao_ativa = True
        lote_escolhido_continuo = float(capacidade_estoque)

    # Passo 4: só dá para comprar sacos inteiros -> testa o inteiro de baixo e o de cima
    candidatos = set()
    candidatos.add(max(1, math.floor(lote_escolhido_continuo)))
    candidatos.add(max(1, math.ceil(lote_escolhido_continuo)))
    if capacidade_estoque is not None:
        candidatos = {candidato for candidato in candidatos if candidato <= capacidade_estoque}

    custo_por_candidato = {}
    for candidato in sorted(candidatos):
        custo_por_candidato[candidato] = custo_total_numerico(candidato, demanda_anual, custo_pedido, custo_manter_unitario)

    lote_recomendado = min(custo_por_candidato, key=custo_por_candidato.get)
    custo_recomendado = custo_por_candidato[lote_recomendado]

    pedidos_por_ano = demanda_anual / lote_recomendado
    intervalo_dias = dias_funcionamento / pedidos_por_ano
    custo_compra_anual = demanda_anual * preco_unitario

    # Comparação com o jeito que o cliente compra hoje
    custo_atual = None
    economia_anual = None
    if lote_atual is not None:
        custo_atual = custo_total_numerico(lote_atual, demanda_anual, custo_pedido, custo_manter_unitario)
        economia_anual = custo_atual - custo_recomendado

    # Sensibilidade: o que acontece com o lote se cada dado subir 20%
    sensibilidade = []
    for nome, simbolo in (("demanda anual", demanda), ("custo por pedido", custo), ("custo de manter", custo_manter)):
        valores_alterados = dict(valores)
        valores_alterados[simbolo] = valores[simbolo] * 1.2
        novo_lote = float(modelo["ponto_critico"].subs(valores_alterados))
        variacao_percentual = (novo_lote / lote_otimo_continuo - 1) * 100
        sensibilidade.append({
            "parametro": nome,
            "novo_lote_continuo": round(novo_lote, 2),
            "variacao_percentual": round(variacao_percentual, 1),
        })

    justificativa = montar_justificativa(
        modelo,
        lote_otimo_continuo,
        valor_segunda_derivada,
        eh_minimo,
        restricao_ativa,
        capacidade_estoque,
        custo_por_candidato,
        lote_recomendado,
    )

    return {
        "custo_manter_unitario": round(custo_manter_unitario, 2),
        "funcao_custo": str(modelo["custo_total"]),
        "primeira_derivada": str(modelo["primeira_derivada"]),
        "segunda_derivada": str(modelo["segunda_derivada"]),
        "formula_ponto_critico": str(modelo["ponto_critico"]),
        "lote_otimo_continuo": round(lote_otimo_continuo, 2),
        "valor_segunda_derivada": round(valor_segunda_derivada, 4),
        "eh_minimo": eh_minimo,
        "restricao_ativa": restricao_ativa,
        "lote_recomendado": lote_recomendado,
        "custo_total_recomendado": round(custo_recomendado, 2),
        "pedidos_por_ano": round(pedidos_por_ano, 1),
        "intervalo_dias": round(intervalo_dias, 1),
        "custo_compra_anual": round(custo_compra_anual, 2),
        "custo_atual": None if custo_atual is None else round(custo_atual, 2),
        "economia_anual": None if economia_anual is None else round(economia_anual, 2),
        "sensibilidade": sensibilidade,
        "justificativa": justificativa,
    }


def montar_justificativa(modelo, lote_otimo_continuo, valor_segunda_derivada, eh_minimo, restricao_ativa,
                         capacidade_estoque, custo_por_candidato, lote_recomendado):
    """Texto da seção 'Como a solução foi escolhida'."""
    passos = []
    passos.append("1. Função custo anual: CT(Q) = " + str(modelo["custo_total"]))
    passos.append("2. Primeira derivada: CT'(Q) = " + str(modelo["primeira_derivada"]))
    passos.append("3. Igualando a zero: Q* = " + str(modelo["ponto_critico"]) + " = " + format(lote_otimo_continuo, ".2f"))
    passos.append("4. Segunda derivada: CT''(Q) = " + str(modelo["segunda_derivada"])
                  + " -> no ponto vale " + format(valor_segunda_derivada, ".4f"))
    if eh_minimo:
        passos.append("5. Como a segunda derivada é positiva, o ponto é um MÍNIMO (curva em formato de U).")
    else:
        passos.append("5. A segunda derivada não é positiva: o ponto não é mínimo; revise os dados.")
    if restricao_ativa:
        passos.append("6. O depósito só cabe " + format(capacidade_estoque, "g") + " unidades, menos que Q*. Antes de Q* a derivada é "
                      "negativa (o custo está caindo), então o melhor ponto permitido é o limite do depósito.")
    else:
        passos.append("6. Q* cabe no depósito, então não há restrição ativa.")
    comparacao = ", ".join("Q=" + str(quantidade) + ": R$ " + format(valor, ".2f") for quantidade, valor in custo_por_candidato.items())
    passos.append("7. Só existem sacos inteiros. Custos testados: " + comparacao + ". Recomendado: " + str(lote_recomendado) + ".")
    return passos
