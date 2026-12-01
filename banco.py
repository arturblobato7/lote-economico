"""Persistência dos cálculos em SQLite, com exportação e importação em CSV."""

import csv
import io
import os
import sqlite3
from datetime import datetime


PASTA_DADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")
CAMINHO_BANCO = os.path.join(PASTA_DADOS, "calculos.db")

COLUNAS = [
    "data_hora",
    "nome_cliente",
    "demanda_anual",
    "custo_pedido",
    "preco_unitario",
    "taxa_manutencao",
    "capacidade_estoque",
    "lote_atual",
    "lote_otimo_continuo",
    "lote_recomendado",
    "custo_total_recomendado",
    "economia_anual",
]


def conectar():
    os.makedirs(PASTA_DADOS, exist_ok=True)
    conexao = sqlite3.connect(CAMINHO_BANCO)
    conexao.row_factory = sqlite3.Row
    return conexao


def criar_tabela():
    with conectar() as conexao:
        conexao.execute(
            """
            CREATE TABLE IF NOT EXISTS calculos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data_hora TEXT NOT NULL,
                nome_cliente TEXT,
                demanda_anual REAL NOT NULL,
                custo_pedido REAL NOT NULL,
                preco_unitario REAL NOT NULL,
                taxa_manutencao REAL NOT NULL,
                capacidade_estoque REAL,
                lote_atual REAL,
                lote_otimo_continuo REAL NOT NULL,
                lote_recomendado INTEGER NOT NULL,
                custo_total_recomendado REAL NOT NULL,
                economia_anual REAL
            )
            """
        )


def salvar_calculo(entrada, resultado):
    registro = {
        "data_hora": datetime.now().isoformat(timespec="seconds"),
        "nome_cliente": entrada.get("nome_cliente"),
        "demanda_anual": entrada["demanda_anual"],
        "custo_pedido": entrada["custo_pedido"],
        "preco_unitario": entrada["preco_unitario"],
        "taxa_manutencao": entrada["taxa_manutencao"],
        "capacidade_estoque": entrada.get("capacidade_estoque"),
        "lote_atual": entrada.get("lote_atual"),
        "lote_otimo_continuo": resultado["lote_otimo_continuo"],
        "lote_recomendado": resultado["lote_recomendado"],
        "custo_total_recomendado": resultado["custo_total_recomendado"],
        "economia_anual": resultado["economia_anual"],
    }
    inserir_registro(registro)


def inserir_registro(registro):
    nomes_colunas = ", ".join(COLUNAS)
    marcadores = ", ".join("?" for _ in COLUNAS)
    valores = [registro.get(coluna) for coluna in COLUNAS]
    with conectar() as conexao:
        conexao.execute("INSERT INTO calculos (" + nomes_colunas + ") VALUES (" + marcadores + ")", valores)


def listar_calculos(limite=50):
    with conectar() as conexao:
        linhas = conexao.execute("SELECT * FROM calculos ORDER BY id DESC LIMIT ?", (limite,)).fetchall()
    return [dict(linha) for linha in linhas]


def exportar_csv():
    with conectar() as conexao:
        linhas = conexao.execute("SELECT * FROM calculos ORDER BY id").fetchall()
    saida = io.StringIO()
    escritor = csv.writer(saida)
    escritor.writerow(["id"] + COLUNAS)
    for linha in linhas:
        escritor.writerow([linha["id"]] + [linha[coluna] for coluna in COLUNAS])
    return saida.getvalue()


def importar_csv(texto_csv):
    leitor = csv.DictReader(io.StringIO(texto_csv))
    quantidade_importada = 0
    for linha in leitor:
        registro = {}
        for coluna in COLUNAS:
            valor = linha.get(coluna)
            registro[coluna] = None if valor in (None, "") else valor
        if registro["demanda_anual"] is None or registro["lote_recomendado"] is None:
            continue
        inserir_registro(registro)
        quantidade_importada += 1
    return quantidade_importada
