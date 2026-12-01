const formulario = document.getElementById("formulario");
const mensagemErro = document.getElementById("mensagem_erro");
const secaoResultado = document.getElementById("resultado");

function formatarDinheiro(valor) {
    return valor.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function lerFormulario() {
    const dados = {};
    const campos = new FormData(formulario);
    for (const [nome, valor] of campos.entries()) {
        dados[nome] = valor;
    }
    return dados;
}

async function calcular(evento) {
    evento.preventDefault();
    mensagemErro.textContent = "";
    const dados = lerFormulario();

    const resposta = await fetch("/api/calcular", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(dados),
    });
    const resultado = await resposta.json();

    if (!resposta.ok) {
        mensagemErro.textContent = resultado.erro;
        secaoResultado.classList.add("escondido");
        return;
    }

    mostrarResultado(dados, resultado);
    carregarHistorico();
}

function mostrarResultado(dados, resultado) {
    secaoResultado.classList.remove("escondido");

    document.getElementById("texto_recomendacao").textContent =
        "Compre " + resultado.lote_recomendado + " sacos por pedido, cerca de " +
        resultado.pedidos_por_ano + " pedidos por ano (um a cada " + resultado.intervalo_dias + " dias de funcionamento).";

    const numeros = [
        ["Lote ótimo pela derivada (Q*)", resultado.lote_otimo_continuo + " sacos"],
        ["Lote recomendado", resultado.lote_recomendado + " sacos"],
        ["Custo anual de pedir + estocar", formatarDinheiro(resultado.custo_total_recomendado)],
        ["Custo anual hoje", resultado.custo_atual === null ? "não informado" : formatarDinheiro(resultado.custo_atual)],
        ["Economia por ano", resultado.economia_anual === null ? "não informado" : formatarDinheiro(resultado.economia_anual)],
        ["Restrição do depósito", resultado.restricao_ativa ? "ativa (limitou o lote)" : "não ativa"],
    ];
    const grade = document.getElementById("numeros");
    grade.innerHTML = "";
    for (const [titulo, valor] of numeros) {
        const caixa = document.createElement("div");
        caixa.innerHTML = titulo + "<strong>" + valor + "</strong>";
        grade.appendChild(caixa);
    }

    const listaJustificativa = document.getElementById("justificativa");
    listaJustificativa.innerHTML = "";
    for (const passo of resultado.justificativa) {
        const item = document.createElement("li");
        item.textContent = passo.replace(/^\d+\.\s*/, "");
        listaJustificativa.appendChild(item);
    }

    const listaSensibilidade = document.getElementById("sensibilidade");
    listaSensibilidade.innerHTML = "";
    for (const linha of resultado.sensibilidade) {
        const item = document.createElement("li");
        item.textContent = "Se a " + linha.parametro + " subir 20%, Q* vai para " +
            linha.novo_lote_continuo + " (" + (linha.variacao_percentual > 0 ? "+" : "") + linha.variacao_percentual + "%).";
        listaSensibilidade.appendChild(item);
    }

    desenharGrafico(dados, resultado);
}

function custoTotal(quantidade, demanda, custoPedido, custoManter) {
    return (demanda / quantidade) * custoPedido + (quantidade / 2) * custoManter;
}

function desenharGrafico(dados, resultado) {
    const tela = document.getElementById("grafico");
    const pincel = tela.getContext("2d");
    const largura = tela.width;
    const altura = tela.height;
    const margem = 40;

    const demanda = parseFloat(dados.demanda_anual);
    const custoPedido = parseFloat(dados.custo_pedido);
    const custoManter = resultado.custo_manter_unitario;
    const quantidadeMaxima = Math.max(resultado.lote_otimo_continuo * 2.5, 10);

    const pontos = [];
    for (let quantidade = 2; quantidade <= quantidadeMaxima; quantidade += quantidadeMaxima / 200) {
        pontos.push([quantidade, custoTotal(quantidade, demanda, custoPedido, custoManter)]);
    }
    const custoMaximo = Math.max(...pontos.map((ponto) => ponto[1]));
    const custoMinimo = Math.min(...pontos.map((ponto) => ponto[1]));

    function posicaoX(quantidade) {
        return margem + (quantidade / quantidadeMaxima) * (largura - 2 * margem);
    }

    function posicaoY(custo) {
        return altura - margem - ((custo - custoMinimo * 0.8) / (custoMaximo - custoMinimo * 0.8)) * (altura - 2 * margem);
    }

    pincel.clearRect(0, 0, largura, altura);
    pincel.strokeStyle = "#999";
    pincel.beginPath();
    pincel.moveTo(margem, margem);
    pincel.lineTo(margem, altura - margem);
    pincel.lineTo(largura - margem, altura - margem);
    pincel.stroke();

    pincel.fillStyle = "#555";
    pincel.font = "12px sans-serif";
    pincel.fillText("Q (sacos por pedido)", largura - 160, altura - 12);
    pincel.fillText("Custo anual", 4, 20);

    pincel.strokeStyle = "#8a5a2b";
    pincel.lineWidth = 2;
    pincel.beginPath();
    pontos.forEach((ponto, indice) => {
        const x = posicaoX(ponto[0]);
        const y = posicaoY(ponto[1]);
        if (indice === 0) {
            pincel.moveTo(x, y);
        } else {
            pincel.lineTo(x, y);
        }
    });
    pincel.stroke();

    desenharPonto(pincel, posicaoX(resultado.lote_otimo_continuo),
        posicaoY(custoTotal(resultado.lote_otimo_continuo, demanda, custoPedido, custoManter)), "#1f6fb2");
    desenharPonto(pincel, posicaoX(resultado.lote_recomendado),
        posicaoY(resultado.custo_total_recomendado), "#e07b1a");
}

function desenharPonto(pincel, x, y, cor) {
    pincel.fillStyle = cor;
    pincel.beginPath();
    pincel.arc(x, y, 6, 0, Math.PI * 2);
    pincel.fill();
}

async function carregarHistorico() {
    const resposta = await fetch("/api/historico");
    const linhas = await resposta.json();
    const corpo = document.getElementById("tabela_historico");
    corpo.innerHTML = "";
    for (const linha of linhas) {
        const tr = document.createElement("tr");
        const valores = [
            linha.data_hora,
            linha.nome_cliente,
            linha.demanda_anual,
            linha.lote_recomendado,
            Number(linha.custo_total_recomendado).toFixed(2),
            linha.economia_anual === null ? "-" : Number(linha.economia_anual).toFixed(2),
        ];
        for (const valor of valores) {
            const td = document.createElement("td");
            td.textContent = valor;
            tr.appendChild(td);
        }
        corpo.appendChild(tr);
    }
}

async function importar(evento) {
    evento.preventDefault();
    const dados = new FormData(evento.target);
    const resposta = await fetch("/api/importar", { method: "POST", body: dados });
    const resultado = await resposta.json();
    if (resposta.ok) {
        alert(resultado.importados + " registros importados.");
        carregarHistorico();
    } else {
        alert(resultado.erro);
    }
}

formulario.addEventListener("submit", calcular);
document.getElementById("formulario_importar").addEventListener("submit", importar);
carregarHistorico();
