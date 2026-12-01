# Lote Econômico da Padaria

Sistema full stack que calcula **quantos sacos de farinha uma padaria deve comprar por pedido** para gastar o mínimo possível no ano, usando derivadas (critérios de 1ª e 2ª derivada) com **SymPy**.

Projeto do 2º bimestre da disciplina **Resolução Diferencial de Problemas** (CESUPA, Prof. Pedro Girotto).
Autor: Artur Lobato.

---

## 1. O problema

A padaria da persona (Dona Raimunda, Belém-PA) compra farinha de trigo em sacos de 50 kg.

- Se ela compra **pouco** por pedido, faz **muitos** pedidos e paga muito frete.
- Se ela compra **muito** por pedido, paga para **guardar** o estoque (dinheiro parado, espaço, risco de perda).

Existe uma quantidade por pedido que equilibra os dois custos. Esse é o **Lote Econômico de Compra (LEC / EOQ)**, modelo proposto por Harris (1913).

## 2. Modelo matemático

Variável de decisão: `Q` = sacos comprados em cada pedido.

Função objetivo (custo anual de pedir + estocar):

```
CT(Q) = (D / Q) · S + (Q / 2) · H
```

| Símbolo | Significado | Valor no caso base |
|---|---|---|
| D | demanda anual (sacos/ano) | 374 |
| S | custo de cada pedido (frete + tempo), R$ | 80 |
| c | preço do saco, R$ | 170 |
| i | taxa anual de manutenção do estoque | 20% |
| H = i · c | custo de manter 1 saco por 1 ano, R$ | 34 |

Domínio: `0 < Q ≤ capacidade do depósito` (30 sacos no caso base), `Q` inteiro.

Derivadas:

```
CT'(Q)  = −D·S / Q² + H / 2
CT'(Q) = 0   →   Q* = √(2·D·S / H)
CT''(Q) = 2·D·S / Q³  > 0   para todo Q > 0   →   Q* é mínimo
```

## 3. Requisitos

- Python 3.10 ou superior
- Bibliotecas em `requirements.txt` (Flask, SymPy, Matplotlib, Pytest)

## 4. Instalação e execução

```bash
git clone https://github.com/arturblobato7/lote-economico.git
cd lote-economico
python -m venv venv
```

Ativar o ambiente virtual:

```bash
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate
```

Instalar e rodar:

```bash
pip install -r requirements.txt
python app.py
```

Abrir no navegador: http://127.0.0.1:5000

## 5. Exemplo de uso

1. Abra o sistema. O formulário já vem com os dados da persona.
2. Clique em **Calcular**.
3. O sistema mostra:
   - a recomendação (ex.: *Compre 30 sacos por pedido, cerca de 12,5 pedidos por ano*);
   - o custo anual, o custo atual e a economia;
   - o gráfico da curva de custo;
   - a seção **Como a solução foi escolhida** (derivada, ponto crítico, 2ª derivada, restrição do depósito, arredondamento);
   - a sensibilidade (o que muda se cada dado subir 20%).
4. Cada cálculo fica salvo no histórico.

Resultado do caso base: Q* = 41,95 sacos, mas o depósito só cabe 30. Recomendação: **30 sacos por pedido**, custo anual de pedir + estocar de **R$ 1.507,33**, contra **R$ 3.876,00** comprando 8 sacos por vez (economia de **R$ 2.368,67 por ano**).

## 6. Reproduzir os experimentos com SymPy

```bash
python experimentos/reproduzir_experimentos.py
```

O script lê `dados/cenarios.csv`, calcula o lote ótimo com SymPy, compara com a fórmula de Harris e com uma busca numérica, e gera:

- `experimentos/resultados.csv`
- `experimentos/curva_custo.png`

Testes automáticos:

```bash
pytest testes
```

## 7. Importar e exportar dados

- **Exportar:** botão *Exportar CSV* na tela, ou `GET /api/exportar`.
- **Importar:** escolha um CSV no histórico e clique em *Importar CSV*, ou `POST /api/importar` com o arquivo no campo `arquivo`. O CSV precisa ter as mesmas colunas do arquivo exportado.

## 8. Estrutura do projeto

```
lote-economico/
├── app.py                 # back end Flask (API e páginas)
├── modelo.py              # modelo matemático com SymPy
├── banco.py               # persistência em SQLite + CSV
├── templates/index.html   # front end
├── static/                # CSS e JavaScript
├── dados/cenarios.csv     # dados dos experimentos
├── dados/calculos.db      # banco SQLite (criado ao rodar)
├── experimentos/          # script, resultados e gráfico
├── testes/                # testes com pytest
└── logs/app.log           # log de uso e de erros (criado ao rodar)
```

### Banco de dados (tabela `calculos`)

| Coluna | Tipo | Descrição |
|---|---|---|
| id | INTEGER | identificador |
| data_hora | TEXT | quando o cálculo foi feito |
| nome_cliente | TEXT | nome da padaria |
| demanda_anual, custo_pedido, preco_unitario, taxa_manutencao | REAL | dados de entrada |
| capacidade_estoque, lote_atual | REAL | dados opcionais |
| lote_otimo_continuo | REAL | Q* pela derivada |
| lote_recomendado | INTEGER | lote final (com restrição e inteiro) |
| custo_total_recomendado, economia_anual | REAL | resultados |

### API

| Método | Rota | O que faz |
|---|---|---|
| POST | `/api/calcular` | recebe os dados em JSON e devolve a recomendação |
| GET | `/api/historico` | lista os últimos cálculos |
| GET | `/api/exportar` | baixa o histórico em CSV |
| POST | `/api/importar` | importa um CSV para o histórico |

Erros de entrada devolvem código 400 com a mensagem; erros inesperados devolvem 500 e ficam registrados em `logs/app.log`.

## 9. Referências

- HARRIS, F. W. How many parts to make at once. *Factory, The Magazine of Management*, v. 10, n. 2, p. 135-136, 1913. Reimpresso em *Operations Research*, v. 38, n. 6, p. 947-950, 1990. DOI: 10.1287/opre.38.6.947
- ERLENKOTTER, D. Ford Whitman Harris and the Economic Order Quantity Model. *Operations Research*, v. 38, n. 6, p. 937-946, 1990.
- PEREIRA, E. A.; OLIVEIRA, M. T. T. Aplicação do modelo lote econômico de compras: estudo de caso em uma empresa de pequeno porte do setor de comunicação visual em Uberlândia, MG. Universidade Federal de Uberlândia, 2018.
- CEPEA/ESALQ-USP. Preços médios de derivados de trigo: farinha para panificação, julho de 2026.

## 10. Uso de IA

Ferramentas de IA foram usadas como apoio na escrita do código e da documentação. O modelo, as hipóteses e os resultados foram revisados e são explicados pelo autor.

## Licença

MIT. Veja o arquivo `LICENSE`.
