# Electricity Price Forecasting and Battery Dispatch in Sicily

**Python · Electricity markets · Time series forecasting · Dynamic programming**

A battery operator must decide when to buy and sell electricity before the next day’s prices are known. A forecast can be accurate for most of the day and still miss the few hours when trading pays. I compared five forecasting strategies in Sicily’s day-ahead market to find out which one produced the highest simulated margin.

## Reports and dashboards

| Resource | English | Italiano |
| --- | --- | --- |
| Dashboard | [Open dashboard](https://salvatore-megna.github.io/Salvatore-Megna/Energia/en/index.html) | [Apri la dashboard](https://salvatore-megna.github.io/Salvatore-Megna/Energia/it/index.html) |
| Analysis | [Read the study](README.en.md) | [Leggi lo studio](README.it.md) |
| PDF | [One-page overview](docs/project-page.pdf) | [Rapporto completo · 31 pagine](reports/Energia_Megna_IT.pdf) |

## At a glance

| Study design | Details |
| --- | --- |
| Market | Sicily bidding zone, Italian day-ahead market (MGP) |
| Battery | 10 MWh of storage capacity and 5 MW of power in the base case |
| Development | April–June 2026, 91 days |
| Evaluation | July–November 2026, 148 of 153 days with usable data |
| Outcome | Sales revenue less charging and degradation costs, calculated at 15-minute intervals |

## Key results

**Ridge produced the highest simulated margin, €188,190.** Using the previous day’s prices (D−1) yielded €163,697. Both strategies sold 1,406 MWh. Buying electricity at lower prices accounted for €16,537 of the €24,493 difference. The remaining €7,956 came from selling at higher prices.

[![Over 148 days, the cumulative simulated margin advantage of Ridge over D−1 reached €24,493.](assets/preview-en.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Energia/en/index.html)

<sub>Quarter-hourly prices for the Sicily bidding zone in the Italian day-ahead market (MGP) via Energy-Charts, Fraunhofer ISE. Independent analysis by Salvatore Megna, with AI assistance in analysis and writing. Results and interpretations are not official statements by Gestore dei Mercati Energetici S.p.A. (GME).</sub>

**Forecast accuracy and trading performance ranked the strategies differently.** Compared with using prices from a week earlier, Gradient Boosting reduced mean absolute error by 12.2% but generated €14,456 less margin.

## Methodology

I compared three benchmarks based on past prices with Ridge and Gradient Boosting. For each forecast, I used [dynamic programming](src/sicily/dispatch.py) to schedule charging and discharging under the same operating constraints. I then valued each schedule at observed prices.

A paired bootstrap in seven-day blocks gave a 95% confidence interval of €16,908 to €32,665 for the gain over D−1, holding the schedules fixed. Estimating what an operator could earn in practice would require its current trading schedule and implementation costs.

## Reproduce the results

With Python 3.12, run the following commands from the repository root to verify the published aggregates and confidence intervals.

```sh
python -m pip install -r requirements.txt
python -m src.evidence
python -m unittest discover -s tests -v
```

Refitting the models requires a separately obtained price series. The [replication guide](technical/reproduce.en.md) describes the inputs and optional dependencies.

## Repository contents

- [Forecasts and dispatch](technical/dispatch.md#from-price-forecasts-to-dispatch) and [data sources](technical/sources.md)
- [Statistical checks and figures](src/evidence/) and [tests](tests/)
- [One-page overview in LaTeX](docs/project-page.tex)

For offline use, extract the repository and open `docs/en/index.html` or `docs/it/index.html`.
