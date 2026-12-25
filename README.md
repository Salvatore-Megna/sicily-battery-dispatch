# Electricity price forecasting and battery dispatch in Sicily

[![Battery storage in the foothills of Mount Etna](assets/sicily-battery-dispatch.jpg)](https://salvatore-megna.github.io/Salvatore-Megna/Energia/en/index.html)

In Sicily’s day-ahead market, battery operators have to schedule trades before prices are known. I compared five strategies to measure how much a better price forecast is worth once it determines when the battery buys and sells electricity.

| Language | Dashboard | Full report | Brief |
| --- | --- | --- | --- |
| **English** | [Open](https://salvatore-megna.github.io/Salvatore-Megna/Energia/en/index.html) | [PDF · 32 pages](reports/sicily-battery-dispatch-report-en.pdf) | [PDF · 1 page](reports/sicily-battery-dispatch-brief-en.pdf) |
| [Italiano](README.it.md) | [Apri](https://salvatore-megna.github.io/Salvatore-Megna/Energia/it/index.html) | [PDF · 32 pagine](reports/sicily-battery-dispatch-report-it.pdf) | [PDF · 1 pagina](reports/sicily-battery-dispatch-brief-it.pdf) |

## Findings

For a 10 MWh, 5 MW battery, **Ridge had the highest simulated margin**. Over 148 days it earned **€24,493 more** than D−1, a strategy that uses the previous day’s prices.

[![Cumulative simulated margin difference between Ridge and D−1. The gain reached €24,493 over 148 valid days from July to November 2026.](assets/preview-en.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Energia/en/index.html)

<sub>Quarter-hourly prices for the Sicily bidding zone in the Italian day-ahead market (MGP) via Energy-Charts, Fraunhofer ISE. Independent analysis by Salvatore Megna, with AI assistance in analysis and writing. Results and interpretations are not official statements by Gestore dei Mercati Energetici S.p.A. (GME).</sub>

### Same volume sold, different timing

Across the 148 valid days out of 153 from July to November 2026, Ridge and D−1 each sold **1,406 MWh** and incurred the same degradation cost. Lower charging costs accounted for 67.5% of the gain.

| Base case | Ridge | D−1 | Impact on margin |
| --- | ---: | ---: | ---: |
| Revenue | €402,697 | €394,741 | +€7,956 |
| Charging cost | €208,883 | €225,420 | +€16,537 |
| Degradation | €5,624 | €5,624 | €0 |
| **Simulated margin** | **€188,190** | **€163,697** | **+€24,493** |

With dispatch schedules held fixed, the [paired block bootstrap](src/evidence/results.py) gives a 95% confidence interval of €16,908 to €32,665 for the total gain. Estimating the benefit to an operator would require its actual schedules and the cost of adopting Ridge.

## Method

I used quarter-hourly prices for the Sicily bidding zone. For each price forecast, I used [dynamic programming](src/sicily/dispatch.py) to schedule charging and discharging within the battery’s operating limits. At observed prices, I calculated sales revenue less charging and degradation costs.

I used the **91 days from April to June 2026** for model development. Of the two Ridge penalties tested initially, λ = 0.01 gave the lowest mean absolute error. I then assessed alternative selection criteria, forecasts and training objectives in [14 exploratory comparisons](technical/reproduce.en.md). The 148 historical evaluation days played no part in model selection.

[![Ridge leads on both measures. Gradient Boosting has lower mean absolute error than D−7 but earns less.](assets/study-en.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Energia/en/index.html)

A more accurate forecast can still lead to less profitable trades. Compared with using prices from a week earlier (D−7), Gradient Boosting cut mean absolute error by **12.2%** but earned **€14,456 less**.

### Model selection and limitations

Margin differences use unrounded amounts. The simulation reconstructs decisions from historical records. There is some uncertainty about which information was available before each auction.

I also compared Ridge with LightGBM, N-HiTS and combinations of forecasts. A neural correction reduced mean absolute error by 5.11%. On 19 of the 61 days when the correction improved forecast accuracy, the margin fell.

The neural corrector’s estimated gain of **€417** had a nominal 95% confidence interval of −€198 to +€1,013. A gain above €910 was required, alongside evidence of statistical and economic stability. Replacing Ridge would require confirmation on new data.

<details>
<summary>Time-based selection and the Spread loss function</summary>

- **Selection criterion.** Maximising margin over the previous 84 days yielded gains of €97 for tuning λ alone and €88 for jointly tuning λ, the training window and the refitting frequency. Both estimates are relative to baseline Ridge and both remain uncertain.
- **Training objective.** For the [Spread network](src/neural.py), I designed a loss function around 132 pairs of charging and discharging windows. Spread earned €5,937 less than Ridge. A comparison with the same network trained without the extra penalty leaves the effect of the penalty itself uncertain.

</details>

## Explore the dashboard

Select **26 November** in the [dashboard calendar](https://salvatore-megna.github.io/Salvatore-Megna/Energia/en/index.html) and change capacity from 10 to 20 MWh. D−1 loses less at 10 MWh. Ridge loses less at 20 MWh.

## Reproduce the results

To work offline, [download the project](https://github.com/Salvatore-Megna/sicily-battery-dispatch/archive/refs/heads/main.zip), extract the ZIP and open `docs/en/index.html` in a browser. Run the commands from the project root.

Use Python 3.12 to reconstruct the **€24,492.99** gain and the confidence intervals from the aggregates embedded in the HTML files.

```sh
python -m pip install -r requirements.txt
python -m src.evidence
python -B tools/study_figure.py --check
python -B -m unittest discover -s tests -v
```

[Refitting the five strategies](technical/dispatch.md#from-price-forecasts-to-dispatch) requires an authorised copy of the historical prices. For the 14 exploratory comparisons, the repository provides aggregate results and code for model selection and the Spread network. The [technical guide](technical/reproduce.en.md) explains which experiments require further data or code.

[Forecasting and dispatch](src/sicily/) · [Statistical checks](src/evidence/) · [Model selection](src/selection.py) · [Spread network](src/neural.py) · [Tests](tests/)

---

**Salvatore Megna** · [Report contents](reports/) · [Sources and credits](technical/sources.md) · [Portfolio](https://salvatore-megna.github.io/Salvatore-Megna/en.html)
