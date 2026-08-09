/* ==========================================================
   PrevDengue — dashboard logic
   Connects to the Flask API, reads HONEST model metrics, and
   renders real data. Bilingual (PT / EN). No fabricated values.
   ========================================================== */

"use strict";

const CONFIG = {
    /* API base URL. Priority:
       1) window.PREVDENGUE_API override,
       2) same origin when the page is served over http(s) (Flask/Docker deploy),
       3) http://127.0.0.1:5000 fallback when opened directly as a file://. */
    api: (typeof window !== "undefined" && window.PREVDENGUE_API)
        || (typeof location !== "undefined" && location.protocol.startsWith("http")
            ? location.origin
            : "http://127.0.0.1:5000"),

    /* Medidor scale is derived from the model's critical threshold at runtime. */
    escalaMedidor: 1000,

    /* Realistic input ranges (client-side validation). */
    limites: {
        chuva:       { min: 0,  max: 350, nome: "chuva" },
        umidade:     { min: 40, max: 100, nome: "umidade" },
        temperatura: { min: 15, max: 38,  nome: "temperatura" },
        semana:      { min: 1,  max: 53,  nome: "semana" }
    }
};

/* ========== Internationalisation ========== */

const I18N = {
    pt: {
        "app.subtitle": "Central de Monitoramento Epidemiológico",
        "status.operational": "Sistema operacional",
        "clock.label": "Última sincronização",
        "params.title": "Parâmetros climáticos da semana",
        "sim.label": "Simulador rápido:",
        "scenario.normal": "Normal",
        "scenario.attention": "Atenção",
        "scenario.critical": "Surto crítico",
        "field.rain": "Volume de chuva",
        "field.humidity": "Umidade relativa",
        "field.temp": "Temperatura média",
        "field.week": "Semana epidemiológica",
        "button.calculate": "Calcular previsão",
        "result.title": "Resultado da análise de regressão",
        "result.unit": "casos estimados",
        "result.interval": "faixa provável (80%):",
        "result.awaiting": "aguardando entrada",
        "result.prompt": "Informe os parâmetros climáticos para gerar a projeção.",
        "pdf.button": "Baixar parecer PDF",
        "level.normal.name": "Nível normal",
        "level.normal.desc": "Baixo risco de proliferação. Manter rotina de vigilância.",
        "level.attention.name": "Nível atenção",
        "level.attention.desc": "Condições favoráveis ao vetor. Intensificar remoção de criadouros.",
        "level.critical.name": "Alerta crítico",
        "level.critical.desc": "Surto projetado. Mobilizar agentes de endemias.",
        "series.title": "Série histórica: precipitação e casos notificados",
        "footer.note": "Protótipo acadêmico · Não representa informação epidemiológica oficial",
        "selo.normal": "sob controle",
        "selo.attention": "nível de atenção",
        "selo.critical": "risco crítico",
        "selo.processing": "consultando IA...",
        "selo.error": "entrada inválida / erro",
        "parecer.normal": "Situação sob controle. Baixo risco de proliferação do vetor.",
        "parecer.attention": "Risco moderado. Condições climáticas favoráveis ao vetor; intensificar a remoção de criadouros.",
        "parecer.critical": "Surto projetado. Mobilizar agentes de endemias e ações de controle vetorial.",
        "error.fill": "Preencha os parâmetros climáticos para gerar a projeção.",
        "error.range": "O valor de {campo} está fora da faixa permitida.",
        "error.api": "Falha na conexão com a API. Verifique se o servidor está em execução.",
        "badge.offline": "API offline",
        "badge.demo": "demonstração (dados sintéticos)",
        "series.offline": "Inicie a API (make api) para visualizar a série real.",
        "series.synthetic": "amostra sintética",
        "series.real": "dados reais",
        "chart.rain": "Chuva (mm)",
        "chart.cases": "Casos notificados"
    },
    en: {
        "app.subtitle": "Epidemiological Monitoring Center",
        "status.operational": "System operational",
        "clock.label": "Last sync",
        "params.title": "Weekly climate parameters",
        "sim.label": "Quick simulator:",
        "scenario.normal": "Normal",
        "scenario.attention": "Attention",
        "scenario.critical": "Critical outbreak",
        "field.rain": "Rainfall",
        "field.humidity": "Relative humidity",
        "field.temp": "Mean temperature",
        "field.week": "Epidemiological week",
        "button.calculate": "Calculate forecast",
        "result.title": "Regression analysis result",
        "result.unit": "estimated cases",
        "result.interval": "likely range (80%):",
        "result.awaiting": "awaiting input",
        "result.prompt": "Enter the climate parameters to generate the projection.",
        "pdf.button": "Download PDF report",
        "level.normal.name": "Normal level",
        "level.normal.desc": "Low proliferation risk. Maintain routine surveillance.",
        "level.attention.name": "Attention level",
        "level.attention.desc": "Conditions favor the vector. Intensify breeding-site removal.",
        "level.critical.name": "Critical alert",
        "level.critical.desc": "Outbreak projected. Mobilize endemic-control agents.",
        "series.title": "Historical series: rainfall and reported cases",
        "footer.note": "Academic prototype · Not official epidemiological information",
        "selo.normal": "under control",
        "selo.attention": "attention level",
        "selo.critical": "critical risk",
        "selo.processing": "querying model...",
        "selo.error": "invalid input / error",
        "parecer.normal": "Situation under control. Low vector-proliferation risk.",
        "parecer.attention": "Moderate risk. Climate favors the vector; intensify breeding-site removal.",
        "parecer.critical": "Outbreak projected. Mobilize endemic-control agents and vector-control actions.",
        "error.fill": "Fill in the climate parameters to generate the projection.",
        "error.range": "The {campo} value is outside the allowed range.",
        "error.api": "Could not reach the API. Make sure the server is running.",
        "badge.offline": "API offline",
        "badge.demo": "demo (synthetic data)",
        "series.offline": "Start the API (make api) to view the real series.",
        "series.synthetic": "synthetic sample",
        "series.real": "real data",
        "chart.rain": "Rainfall (mm)",
        "chart.cases": "Reported cases"
    }
};

const App = {
    lang: "pt",
    metrics: null,
    thresholds: null,
    lastResult: null,    // { casos, level }
    chart: null
};

function t(key) {
    return (I18N[App.lang] && I18N[App.lang][key]) || key;
}

function fmt(n) {
    const locale = App.lang === "pt" ? "pt-BR" : "en-US";
    return new Intl.NumberFormat(locale).format(Math.round(n));
}

/* ========== Selectors ========== */

const el = {
    entradas:   document.querySelectorAll("[data-parametro]"),
    botao:      document.querySelector("[data-acao='calcular']"),
    numero:     document.querySelector("[data-numero]"),
    selo:       document.querySelector("[data-selo]"),
    medidor:    document.querySelector("[data-medidor]"),
    parecer:    document.querySelector("[data-parecer]"),
    niveis:     document.querySelectorAll("[data-nivel]"),
    relogio:    document.querySelector("[data-relogio]"),
    badge:      document.querySelector("[data-badge]"),
    intervalo:  document.querySelector("[data-intervalo]"),
    marcaAtencao: document.querySelector('.medidor__marca[data-posicao="atencao"]'),
    marcaCritico: document.querySelector('.medidor__marca[data-posicao="critico"]')
};

const LEVEL_TO_UI = {
    normal:   { id: "normal",  corVar: "--cor-normal",  seloKey: "selo.normal",    parecerKey: "parecer.normal" },
    attention:{ id: "atencao", corVar: "--cor-atencao", seloKey: "selo.attention", parecerKey: "parecer.attention" },
    critical: { id: "critico", corVar: "--cor-critico", seloKey: "selo.critical",  parecerKey: "parecer.critical" }
};

/* ========== Model (API client) ========== */

const Modelo = {
    async preverNaAPI(p) {
        const resposta = await fetch(`${CONFIG.api}/api/predict`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                chuva: p.chuva, umidade: p.umidade, temp: p.temperatura, semana: p.semana
            })
        });
        if (!resposta.ok) {
            const detalhe = await resposta.json().catch(() => ({}));
            throw new Error(detalhe.error || "API error");
        }
        const dados = await resposta.json();
        if (dados.success === false) throw new Error(dados.error || "API error");
        return dados;
    },

    validarCampo(nome, valor) {
        if (Number.isNaN(valor)) return "vazio";
        const limite = CONFIG.limites[nome];
        if (!limite) return null;
        if (valor < limite.min || valor > limite.max) {
            return t("error.range").replace("{campo}", limite.nome);
        }
        return null;
    }
};

/* ========== Interface (rendering only) ========== */

const Interface = {
    corDe(nomeVar) {
        return getComputedStyle(document.documentElement).getPropertyValue(nomeVar).trim();
    },

    animarNumero(destino, duracao = 900) {
        const inicio = parseInt(String(el.numero.textContent).replace(/\D/g, ""), 10) || 0;
        const t0 = performance.now();
        const passo = (agora) => {
            const prog = Math.min((agora - t0) / duracao, 1);
            const suave = 1 - Math.pow(1 - prog, 3);
            el.numero.textContent = fmt(inicio + (destino - inicio) * suave);
            if (prog < 1) requestAnimationFrame(passo);
        };
        requestAnimationFrame(passo);
    },

    destacarNivel(idNivel) {
        el.niveis.forEach(card => card.toggleAttribute("data-ativo", card.dataset.nivel === idNivel));
    },

    marcarCampo(entrada, invalido) {
        entrada.closest(".campo__caixa").toggleAttribute("data-invalido", invalido);
    },

    limparMarcacoes() {
        el.entradas.forEach(entrada => this.marcarCampo(entrada, false));
    },

    renderizarResultado(res) {
        App.lastResult = { casos: res.cases, level: res.level, interval: res.interval };
        const ui = LEVEL_TO_UI[res.level] || LEVEL_TO_UI.normal;
        const cor = this.corDe(ui.corVar);
        document.documentElement.style.setProperty("--cor-ativa", cor);

        this.animarNumero(res.cases);
        this.mostrarIntervalo(res.interval);
        const proporcao = Math.min((res.cases / CONFIG.escalaMedidor) * 100, 100);
        el.medidor.style.width = proporcao + "%";
        el.selo.textContent = t(ui.seloKey);
        el.parecer.textContent = t(ui.parecerKey);
        this.destacarNivel(ui.id);
    },

    mostrarIntervalo(interval) {
        el.intervalo.textContent = interval
            ? `${t("result.interval")} ${fmt(interval.low)}–${fmt(interval.high)}`
            : "";
    },

    renderizarErro(mensagem) {
        App.lastResult = null;
        document.documentElement.style.setProperty("--cor-ativa", this.corDe("--cor-borda-forte"));
        el.numero.textContent = "--";
        el.intervalo.textContent = "";
        el.medidor.style.width = "0";
        el.selo.textContent = t("selo.error");
        el.parecer.textContent = mensagem;
        this.destacarNivel(null);
    },

    definirProcessando(ativo) {
        if (ativo) {
            el.botao.setAttribute("data-estado", "processando");
            el.selo.textContent = t("selo.processing");
        } else {
            el.botao.removeAttribute("data-estado");
        }
    }
};

/* ========== Controller ========== */

const Painel = {
    lerEntradas() {
        const valores = {};
        let erro = null;
        el.entradas.forEach(entrada => {
            const nome = entrada.dataset.parametro;
            const valor = parseFloat(entrada.value);
            valores[nome] = valor;
            // 'semana' is optional (the server defaults it from the calendar).
            const falha = nome === "semana" && Number.isNaN(valor)
                ? null
                : Modelo.validarCampo(nome, valor);
            Interface.marcarCampo(entrada, Boolean(falha));
            if (falha && !erro) {
                erro = falha === "vazio" ? t("error.fill") : falha;
            }
        });
        return { valores, erro };
    },

    async calcular() {
        const { valores, erro } = this.lerEntradas();
        if (erro) { Interface.renderizarErro(erro); return; }

        Interface.definirProcessando(true);
        try {
            const res = await Modelo.preverNaAPI(valores);
            Interface.definirProcessando(false);
            Interface.renderizarResultado(res);
        } catch (e) {
            Interface.definirProcessando(false);
            Interface.renderizarErro(t("error.api"));
            console.error(e);
        }
    }
};

/* ========== Metrics & thresholds (from the honest model) ========== */

async function carregarMetricas() {
    try {
        const resp = await fetch(`${CONFIG.api}/api/metrics`);
        if (!resp.ok) throw new Error("no metrics");
        App.metrics = await resp.json();
        App.thresholds = App.metrics.risk_thresholds;
        aplicarThresholds();
        atualizarBadge();
    } catch (e) {
        el.badge.textContent = t("badge.offline");
        el.badge.classList.add("badge-ia--demo");
    }
}

function aplicarThresholds() {
    if (!App.thresholds) return;
    const atencao = App.thresholds.attention;
    const critico = App.thresholds.critical;
    CONFIG.escalaMedidor = Math.max(critico / 0.6, critico + 1);

    // Position the medidor marks to match the real thresholds.
    if (el.marcaAtencao) el.marcaAtencao.style.left = (atencao / CONFIG.escalaMedidor * 100) + "%";
    if (el.marcaCritico) el.marcaCritico.style.left = "60%";

    document.querySelector('[data-escala="atencao"]').textContent = fmt(atencao);
    document.querySelector('[data-escala="critico"]').textContent = fmt(critico);
    document.querySelector('[data-escala="max"]').textContent = fmt(CONFIG.escalaMedidor);

    document.querySelector('[data-faixa="normal"]').textContent = `< ${fmt(atencao)}`;
    document.querySelector('[data-faixa="atencao"]').textContent = `${fmt(atencao)} – ${fmt(critico)}`;
    document.querySelector('[data-faixa="critico"]').textContent = `≥ ${fmt(critico)}`;
}

function atualizarBadge() {
    if (!App.metrics) return;
    const r2 = App.metrics.holdout ? App.metrics.holdout.r2 : null;
    const sintetico = String(App.metrics.data_source || "").includes("synthetic");
    let texto = "Random Forest";
    if (r2 !== null && r2 !== undefined) texto += ` · R² ${r2.toFixed(2)}`;
    el.badge.textContent = texto;
    el.badge.title = `data_source: ${App.metrics.data_source} · features: ${(App.metrics.features || []).join(", ")}`;
    el.badge.classList.toggle("badge-ia--demo", sintetico);
    if (sintetico) el.badge.textContent += ` · ${t("badge.demo")}`;
}

/* ========== Real historical series (from /api/series) ========== */

async function carregarSerie() {
    const canvas = document.getElementById("graficoDengue");
    const aviso = document.querySelector("[data-serie-aviso]");
    const fonte = document.querySelector("[data-serie-fonte]");
    try {
        const resp = await fetch(`${CONFIG.api}/api/series`);
        if (!resp.ok) throw new Error("no series");
        const s = await resp.json();
        fonte.textContent = String(s.data_source).includes("synthetic") ? t("series.synthetic") : t("series.real");
        fonte.classList.toggle("badge-ia--demo", String(s.data_source).includes("synthetic"));
        desenharGrafico(canvas, s);
    } catch (e) {
        canvas.hidden = true;
        aviso.hidden = false;
        aviso.textContent = t("series.offline");
        if (fonte) fonte.textContent = t("badge.offline");
    }
}

function desenharGrafico(canvas, s) {
    const ctx = canvas.getContext("2d");
    if (App.chart) App.chart.destroy();
    App.chart = new Chart(ctx, {
        type: "bar",
        data: {
            labels: s.weeks.map(String),
            datasets: [
                {
                    label: t("chart.cases"), data: s.cases, type: "line",
                    borderColor: "#ff4d4d", backgroundColor: "rgba(255,77,77,0.1)",
                    borderWidth: 2.5, pointRadius: 1, pointHoverRadius: 6, yAxisID: "eixoCasos", tension: 0.3
                },
                {
                    label: t("chart.rain"), data: s.rainfall_mm, type: "bar",
                    backgroundColor: "#00b4d8", borderRadius: 3, yAxisID: "eixoChuva"
                }
            ]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            plugins: { legend: { labels: { color: "#9299a8" } } },
            scales: {
                x: { grid: { color: "rgba(255,255,255,0.05)" }, ticks: { color: "#646b7a", maxTicksLimit: 14 } },
                eixoChuva: { type: "linear", position: "left", title: { display: true, text: t("chart.rain"), color: "#00b4d8" }, ticks: { color: "#00b4d8" }, grid: { color: "rgba(255,255,255,0.05)" } },
                eixoCasos: { type: "linear", position: "right", title: { display: true, text: t("chart.cases"), color: "#ff4d4d" }, ticks: { color: "#ff4d4d" }, grid: { drawOnChartArea: false } }
            }
        }
    });
}

/* ========== Scenario shortcuts ========== */

function sincronizarSlider(id, valor) {
    const input = document.getElementById(id);
    if (input) { input.value = valor; Interface.marcarCampo(input, false); }
}

function carregarCenario(chuva, umidade, temperatura, semana) {
    const setar = (id, valor) => {
        const input = document.getElementById(id);
        if (!input) return;
        input.value = valor;
        const slider = input.closest(".campo")?.querySelector(".campo__slider");
        if (slider) slider.value = valor;
    };
    setar("chuva", chuva);
    setar("umidade", umidade);
    setar("temperatura", temperatura);
    if (semana !== undefined) setar("semana", semana);
    Interface.limparMarcacoes();
    Painel.calcular();
}

/* ========== PDF report ========== */

function exportarRelatorioPDF() {
    const { jsPDF } = window.jspdf;
    const doc = new jsPDF();
    const pt = App.lang === "pt";

    const casos = el.numero.textContent;
    const selo = el.selo.textContent;
    const parecer = el.parecer.textContent;
    const chuva = document.getElementById("chuva").value || "0";
    const umidade = document.getElementById("umidade").value || "0";
    const temp = document.getElementById("temperatura").value || "0";
    const semana = document.getElementById("semana").value || "—";
    const dataHora = new Date().toLocaleString(pt ? "pt-BR" : "en-US");
    const fonte = App.metrics ? App.metrics.data_source : "unknown";

    doc.setFillColor(28, 30, 37);
    doc.rect(0, 0, 210, 40, "F");
    doc.setTextColor(255, 255, 255);
    doc.setFont("helvetica", "bold");
    doc.setFontSize(15);
    doc.text(pt ? "PREVDENGUE — PARECER TECNICO" : "PREVDENGUE — TECHNICAL REPORT", 14, 24);

    doc.setTextColor(40, 40, 40);
    doc.setFontSize(11);
    doc.text(`${pt ? "Emissao" : "Issued"}: ${dataHora}`, 14, 52);
    doc.text(`${pt ? "Fonte de dados do modelo" : "Model data source"}: ${fonte}`, 14, 60);
    doc.line(14, 66, 196, 66);

    doc.setFont("helvetica", "bold");
    doc.text(pt ? "1. Parametros climaticos" : "1. Climate parameters", 14, 78);
    doc.setFont("helvetica", "normal");
    doc.text(`${pt ? "Chuva" : "Rainfall"}: ${chuva} mm`, 20, 88);
    doc.text(`${pt ? "Umidade" : "Humidity"}: ${umidade} %`, 20, 96);
    doc.text(`${pt ? "Temperatura" : "Temperature"}: ${temp} C`, 20, 104);
    doc.text(`${pt ? "Semana epidemiologica" : "Epidemiological week"}: ${semana}`, 20, 112);

    doc.setFont("helvetica", "bold");
    doc.text(pt ? "2. Projecao do modelo" : "2. Model projection", 14, 126);
    doc.setFont("helvetica", "normal");
    doc.text(`${pt ? "Casos estimados" : "Estimated cases"}: ${casos}`, 20, 136);
    if (App.lastResult && App.lastResult.interval) {
        const iv = App.lastResult.interval;
        doc.text(`${pt ? "Faixa provavel (80%)" : "Likely range (80%)"}: ${fmt(iv.low)} - ${fmt(iv.high)}`, 20, 144);
    }
    doc.text(`${pt ? "Classificacao" : "Classification"}: ${selo.toUpperCase()}`, 20, 152);

    doc.setFont("helvetica", "bold");
    doc.text(pt ? "3. Diretriz operacional" : "3. Operational guidance", 14, 158);
    doc.setFont("helvetica", "normal");
    doc.text(doc.splitTextToSize(parecer, 175), 20, 168);

    doc.setFontSize(9);
    doc.setTextColor(150, 150, 150);
    doc.text(pt
        ? "Protótipo academico. Nao representa informacao epidemiologica oficial."
        : "Academic prototype. Not official epidemiological information.", 14, 285);

    doc.save(`PrevDengue_${new Date().toISOString().slice(0, 10)}.pdf`);
}

/* ========== Clock ========== */

function iniciarRelogio() {
    const tique = () => {
        el.relogio.textContent = new Date().toLocaleTimeString(App.lang === "pt" ? "pt-BR" : "en-US");
    };
    tique();
    setInterval(tique, 1000);
}

/* ========== Language ========== */

function aplicarIdioma(lang) {
    App.lang = I18N[lang] ? lang : "pt";
    document.documentElement.setAttribute("lang", App.lang === "pt" ? "pt-br" : "en");
    document.documentElement.setAttribute("data-lang", App.lang);

    document.querySelectorAll("[data-i18n]").forEach(node => {
        const key = node.getAttribute("data-i18n");
        if (I18N[App.lang][key]) node.textContent = I18N[App.lang][key];
    });
    document.querySelectorAll("[data-lang-btn]").forEach(btn => {
        const active = btn.getAttribute("data-lang-btn") === App.lang;
        btn.setAttribute("aria-pressed", String(active));
        btn.classList.toggle("idioma__btn--ativo", active);
    });

    // Re-render language-dependent dynamic bits.
    if (App.metrics) { aplicarThresholds(); atualizarBadge(); }
    if (App.lastResult) {
        const ui = LEVEL_TO_UI[App.lastResult.level] || LEVEL_TO_UI.normal;
        el.selo.textContent = t(ui.seloKey);
        el.parecer.textContent = t(ui.parecerKey);
        Interface.mostrarIntervalo(App.lastResult.interval);
    }
    carregarSerie();
    try { localStorage.setItem("prevdengue.lang", App.lang); } catch (e) { /* ignore */ }
}

/* ========== Init ========== */

function iniciar() {
    const saved = (() => { try { return localStorage.getItem("prevdengue.lang"); } catch (e) { return null; } })();
    aplicarIdioma(saved || "pt");

    el.botao.addEventListener("click", () => Painel.calcular());
    el.entradas.forEach(entrada => {
        entrada.addEventListener("keydown", ev => { if (ev.key === "Enter") Painel.calcular(); });
        entrada.addEventListener("input", () => Interface.marcarCampo(entrada, false));
    });
    document.querySelectorAll("[data-lang-btn]").forEach(btn => {
        btn.addEventListener("click", () => aplicarIdioma(btn.getAttribute("data-lang-btn")));
    });

    iniciarRelogio();
    carregarMetricas();
    carregarSerie();
}

document.addEventListener("DOMContentLoaded", iniciar);
