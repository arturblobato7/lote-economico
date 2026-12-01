"""Servidor web (back end) do sistema Lote Econômico da Padaria."""

import logging
import os

from flask import Flask, Response, jsonify, render_template, request

import banco
from modelo import ErroDeEntrada, calcular_lote_economico


PASTA_LOGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(PASTA_LOGS, exist_ok=True)

logging.basicConfig(
    filename=os.path.join(PASTA_LOGS, "app.log"),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
registro_log = logging.getLogger("lote_economico")

aplicacao = Flask(__name__)
banco.criar_tabela()


def ler_numero(dados, campo, obrigatorio=True):
    valor = dados.get(campo)
    if valor in (None, ""):
        if obrigatorio:
            raise ErroDeEntrada("O campo '" + campo + "' é obrigatório.")
        return None
    try:
        return float(str(valor).replace(",", "."))
    except ValueError:
        raise ErroDeEntrada("O campo '" + campo + "' precisa ser um número.")


@aplicacao.route("/")
def pagina_inicial():
    return render_template("index.html")


@aplicacao.route("/api/calcular", methods=["POST"])
def calcular():
    dados = request.get_json(silent=True) or {}
    try:
        entrada = {
            "nome_cliente": dados.get("nome_cliente") or "Sem nome",
            "demanda_anual": ler_numero(dados, "demanda_anual"),
            "custo_pedido": ler_numero(dados, "custo_pedido"),
            "preco_unitario": ler_numero(dados, "preco_unitario"),
            "taxa_manutencao": ler_numero(dados, "taxa_manutencao"),
            "capacidade_estoque": ler_numero(dados, "capacidade_estoque", obrigatorio=False),
            "lote_atual": ler_numero(dados, "lote_atual", obrigatorio=False),
        }
        resultado = calcular_lote_economico(
            demanda_anual=entrada["demanda_anual"],
            custo_pedido=entrada["custo_pedido"],
            preco_unitario=entrada["preco_unitario"],
            taxa_manutencao=entrada["taxa_manutencao"],
            capacidade_estoque=entrada["capacidade_estoque"],
            lote_atual=entrada["lote_atual"],
        )
        banco.salvar_calculo(entrada, resultado)
        registro_log.info("Cálculo feito para %s: lote recomendado %s", entrada["nome_cliente"], resultado["lote_recomendado"])
        return jsonify(resultado)
    except ErroDeEntrada as erro:
        registro_log.warning("Entrada inválida: %s", erro)
        return jsonify({"erro": str(erro)}), 400
    except Exception:
        registro_log.exception("Erro inesperado no cálculo")
        return jsonify({"erro": "Erro inesperado no servidor. Veja logs/app.log."}), 500


@aplicacao.route("/api/historico")
def historico():
    return jsonify(banco.listar_calculos())


@aplicacao.route("/api/exportar")
def exportar():
    conteudo = banco.exportar_csv()
    return Response(
        conteudo,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=calculos.csv"},
    )


@aplicacao.route("/api/importar", methods=["POST"])
def importar():
    arquivo = request.files.get("arquivo")
    if arquivo is None:
        return jsonify({"erro": "Envie um arquivo CSV no campo 'arquivo'."}), 400
    try:
        texto = arquivo.read().decode("utf-8")
        quantidade = banco.importar_csv(texto)
        registro_log.info("Importados %s registros", quantidade)
        return jsonify({"importados": quantidade})
    except Exception:
        registro_log.exception("Erro ao importar CSV")
        return jsonify({"erro": "Não foi possível importar o arquivo."}), 400


if __name__ == "__main__":
    aplicacao.run(debug=True)
