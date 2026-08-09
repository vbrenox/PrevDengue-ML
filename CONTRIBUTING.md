# Contributing to PrevDengue

Thanks for your interest! This document is bilingual: **English** first, then
**Português**.

## English

### Development setup

```bash
git clone https://github.com/salomaog2t/prevdengue.git
cd prevdengue
python -m venv .venv && source .venv/bin/activate
make setup            # pip install -e ".[dev]"
make sample           # offline synthetic data so things run without internet
make test             # run the test suite
```

### Ground rules

1. **No fabricated data presented as real.** Any generated/synthetic data must
   be clearly labelled as such (see `backend/prevdengue/sample.py`).
2. **No target leakage.** Explanatory features must never be derived from the
   target (`casos_dengue`). Add a test if you touch feature engineering.
3. **Honest metrics.** Report held-out / cross-validated scores, never training
   scores. The pipeline already does this — keep it that way.
4. Keep the code documented and covered by tests. Run `make test` and
   `make lint` before opening a pull request.

### Pull requests

- Branch from `main`, keep changes focused, describe the *why*.
- Make sure CI is green (tests + pipeline smoke test on Python 3.9/3.11/3.12).

## Português

### Ambiente de desenvolvimento

```bash
git clone https://github.com/salomaog2t/prevdengue.git
cd prevdengue
python -m venv .venv && source .venv/bin/activate
make setup            # instala o pacote + dependências de dev
make sample           # dados sintéticos offline (roda sem internet)
make test             # executa os testes
```

### Regras fundamentais

1. **Nenhum dado fabricado apresentado como real.** Dados gerados/sintéticos
   devem ser claramente rotulados (ver `backend/prevdengue/sample.py`).
2. **Sem vazamento do alvo.** As variáveis explicativas nunca podem ser
   derivadas do alvo (`casos_dengue`). Adicione um teste ao mexer nas features.
3. **Métricas honestas.** Reporte desempenho em teste/validação cruzada, nunca
   no treino.
4. Mantenha o código documentado e coberto por testes. Rode `make test` e
   `make lint` antes de abrir um pull request.
