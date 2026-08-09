# PrevDengue

**Previsão de dengue informada pelo clima para Manaus (Amazonas, Brasil).**

[![CI](https://github.com/salomaog2t/prevdengue/actions/workflows/ci.yml/badge.svg)](https://github.com/salomaog2t/prevdengue/actions/workflows/ci.yml)
[![Licença: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](pyproject.toml)

[English](README.md) · 🌐 **Português**

O PrevDengue é um protótipo de apoio à decisão que estima as notificações
semanais de dengue a partir de condições meteorológicas, ajudando equipes de
saúde pública e defesa civil a antecipar a pressão epidêmica. Nasceu como MVP no
programa **Rocket de Férias** da **FPFtech Escola Tecnológica** e foi reconstruído
em torno de **dados públicos reais** e **métricas honestas e reprodutíveis**.

<p align="center">
  <img src="docs/dashboard.png" width="900" alt="Painel do PrevDengue">
</p>

> ⚠️ **Protótipo acadêmico.** As previsões são ilustrativas e **não** constituem
> informação epidemiológica oficial. Prever dengue apenas pelo clima é
> genuinamente difícil — veja [Métricas honestas](#métricas-honestas).

## Por que este projeto é diferente

Muitas demonstrações estudantis de dengue inventam os dados climáticos. Esta não:

- **Dados reais, duas fontes oficiais.** Os casos vêm do **InfoDengue** (sistema
  baseado no SINAN); chuva, temperatura e umidade vêm do **NASA POWER**. São
  unidos pela semana epidemiológica. Sem dados fabricados.
- **Sem vazamento do alvo.** Toda variável é meteorológica ou de calendário —
  nunca derivada do número de casos que se quer prever.
- **Avaliação honesta.** Validação cronológica (treina no passado, testa no
  futuro), validação cruzada temporal e comparação explícita com uma **linha de
  base sazonal-ingênua** — um modelo só se justifica se a superar.
- **Incerteza, não falsa precisão.** Cada previsão traz uma faixa de 80% a partir
  da dispersão entre as árvores da floresta (no painel e no PDF).
- **Reprodutível e 100% offline.** Um comando baixa dados reais; uma amostra
  sintética rotulada e bibliotecas JS embutidas (sem CDN) permitem rodar tudo —
  pipeline, API e painel — sem nenhuma internet.

## Início rápido

### Opção A — Docker (um comando)

```bash
docker compose up          # constrói, treina na amostra sintética e sobe tudo
# depois abra http://localhost:5000/
```

### Opção B — local (Python)

Sem internet e sem chaves de API — usa a amostra sintética rotulada.

```bash
git clone https://github.com/salomaog2t/prevdengue.git
cd prevdengue
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
make setup            # instala o pacote + ferramentas de dev
make sample           # gera o conjunto sintético offline
make train            # treina o modelo e grava artifacts/metrics.json
make api              # sobe API + painel em http://127.0.0.1:5000
```

Abra **http://127.0.0.1:5000/** — o Flask serve o painel na mesma origem da API.
(Também é possível abrir `frontend/index.html` diretamente; ele recorre à API em
`localhost:5000`.)

## Usando dados reais

```bash
make data             # baixa dados reais InfoDengue + NASA POWER (precisa de internet)
make train            # retreina com o conjunto real
make chart            # opcional: gera o gráfico de chuva x casos
```

`make data` grava `backend/data/processed/dengue_climate_manaus.csv`; em seguida,
`make train` treina automaticamente e registra as métricas honestas.

## Métricas honestas

O selo do painel mostra a métrica **ao vivo** de `metrics.json` e rotula a fonte
de dados. Dois números bem diferentes, mantidos separados de propósito:

- **Na amostra sintética**, o pipeline recupera o sinal injetado (R² alto). Isso é
  um *teste de sanidade do código*, não uma afirmação sobre o mundo — o selo marca
  `demonstração (dados sintéticos)`.
- **Em dados reais**, a dengue semanal é só parcialmente explicada pelo clima.
  Espere uma **linha de base modesta e honesta** (experimentos iniciais ficaram em
  torno de **R² ≈ 0,27**); sazonalidade e uma **defasagem** climática de ~4 semanas
  é que fazem diferença (rode `make lag`). Reproduza o valor exato com `make data
  && make train` — ele é gravado em `artifacts/metrics.json`, não fixado aqui.

Essa honestidade é o ponto central: um R² inflado é fácil de forjar e fácil de um
avaliador perceber.

## Como funciona

As três variáveis climáticas governam a biologia do vetor:

| Variável | Unidade | Papel biológico |
|----------|---------|-----------------|
| Chuva | mm | Cria criadouros de água parada para o *Aedes aegypti*. |
| Umidade relativa | % | Aumenta a sobrevivência e a dispersão do mosquito adulto. |
| Temperatura média | °C | Acelera o desenvolvimento do vetor e a replicação viral. |

Some **sazonalidade** (semana do ano) e uma **defasagem** opcional, alimente um
`RandomForestRegressor`, anexe uma **faixa de incerteza de 80%** e classifique o
resultado num semáforo orientado por dados (normal / atenção / crítico).

A floresta aleatória não é assumida como a melhor — ela é **comparada** com uma
linha de base sazonal-ingênua, regressão ridge e gradient boosting no mesmo
protocolo honesto (`python backend/scripts/evaluate_models.py`):

<p align="center">
  <img src="docs/model-comparison.png" width="620" alt="Comparação de modelos (amostra sintética)">
</p>

- Arquitetura e referência da API → [`docs/architecture.md`](docs/architecture.md)
- Fontes de dados e licenciamento → [`docs/data-sources.md`](docs/data-sources.md)
- Cartão do modelo (uso, limitações, ética) → [`docs/model-card.md`](docs/model-card.md)

<p align="center">
  <img src="docs/sample-series.png" width="760" alt="Chuva x casos (amostra sintética)">
</p>

## Estrutura do projeto

```
prevdengue/
├── backend/
│   ├── prevdengue/     config · data · features · model · baselines · evaluation · sample · api
│   ├── scripts/        wrappers de CLI (fetch, train, tune_lag, evaluate_models, chart, api …)
│   ├── data/           raw · processed · sample (sintética, versionada)
│   └── tests/          testes pytest
├── frontend/           painel bilíngue + JS embutido (sem CDN)
├── docs/               arquitetura, fontes de dados, cartão do modelo, imagens
├── Dockerfile · docker-compose.yml       execução com um comando
├── pyproject.toml · requirements*.txt · Makefile · .pre-commit-config.yaml
├── .github/            workflow de CI, modelos de issue/PR
└── README.md · README.pt-BR.md · CONTRIBUTING.md · CHANGELOG.md · CITATION.cff · LICENSE
```

## Tecnologias

Python · Flask · scikit-learn · pandas · NumPy · joblib · Matplotlib · gunicorn ·
Docker · ruff · pytest · HTML5/CSS3/JS (ES6+) · Chart.js · jsPDF · GitHub Actions.

## Roadmap

- Alinhamento exato da semana epidemiológica brasileira (hoje aproximada por
  semana ISO).
- Integrar o pulso de cheia do Rio Negro (ANA/HidroWeb) como variável extra.
- Servir o modelo com defasagem usando contexto histórico contínuo.
- Adicionar mais municípios via geocódigo IBGE.
- Explorar modelos de contagem (Poisson / binomial negativa) e intervalos conformais.

## Agradecimentos

Construído durante o **Rocket de Férias** da **FPFtech Escola Tecnológica**. Dados
do **InfoDengue** (Fiocruz & FGV) e do **NASA POWER** (NASA LaRC).

## Licença

[MIT](LICENSE). As saídas do modelo são um protótipo acadêmico, não informação
epidemiológica oficial.
