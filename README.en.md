# Nómina Clara

[Español](README.md) · **English** · [Portfolio page](https://johangb.github.io/en/projects/nomina-clara.html)

![tests](https://github.com/JohanGB/nomina-clara/actions/workflows/pruebas.yml/badge.svg) ![Python](https://img.shields.io/badge/python-3.10%2B-3776AB) ![License](https://img.shields.io/badge/license-MIT-green)

[![The story of the project: what it is, how it works and where it got to](docs/historia.en.png)](https://johangb.github.io/en/projects/nomina-clara.html)

**Nómina Clara** computes Colombian payroll items (night, Sunday and holiday surcharges, overtime,
compensatory rest, the employer's total cost, a worker's fortnight pay and the end-of-contract
settlement) **explaining every peso**: which rule applied, since when it is in force, which law it comes
from and whether it was checked against the official text.

> **This is not legal advice.** It is an educational tool. Every value cites its legal source; read the
> official text or ask a labor lawyer before relying on it.

Version **1.2.0**. **63 of 67** rule versions verified against primary sources.

## Run it

```bash
pip install -e ".[dev]" && python web/servir.py
```

That command builds the browser bundles and opens the page at `http://127.0.0.1:8000`. The engine runs in
the browser (Pyodide), so data never leaves the computer. The only network download is the Pyodide runtime
from jsDelivr. Tests: `python -m pytest -q` (browser tests need `python -m playwright install chromium`
and network access; skip them with `-m "not e2e"`).

## What it does

- **Employer:** upload a shift roster (Excel/CSV, tolerant reader with row and cell errors) to get
  surcharges, legal alerts and total cost per person, each peso with its citation. An integer-programming
  optimizer (PuLP + CBC) builds the cheapest roster that covers demand and meets hours, overtime caps,
  weekly rest and compensatory rest. Every roster it returns is re-checked by the engine. A command-line
  OCR tool (Tesseract) turns a photo of a printed roster with gridlines into a CSV to review by hand, with
  doubtful cells flagged; nothing is computed straight from the photo ([docs/ocr.md](docs/ocr.md)).
- **Worker:** "Was I paid correctly this fortnight?" with a few inputs. It estimates the maximum income-tax
  withholding so that a withheld amount is not reported as underpayment.
- **Settlement:** severance (cesantías), interest, service bonus, vacation pay and dismissal indemnity.
- **Special regimes:** part-time and hourly work, domestic workers, apprentices (Law 2466 of 2025) and
  integral salary.

## Design

Legal values live only in `reglas/parametros.yaml` as versioned data with a validity date and source.
Python code holds no legal constants. The web UI is static, mobile-first and asks one question per screen.
The rules table in the [main README](README.md#tabla-de-reglas) (in Spanish) lists every rule and whether it is `verificado` (checked against the
official text) or `por_verificar` (with the reason). See `docs/` for assumptions, decisions and
hand-validated cases.

Data: test cases are synthetic. Use codes instead of real names in rosters.

---
Personal portfolio project by **Johan Esteban García Bautista** · [MIT License](LICENSE)
