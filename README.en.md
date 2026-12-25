# Do more accurate price forecasts increase battery margins?

[Italiano](README.md) · [Dashboard EN](https://salvatore-megna.github.io/Salvatore-Megna/Energia/en/index.html) · [Dashboard IT](https://salvatore-megna.github.io/Salvatore-Megna/Energia/it/index.html) · [Report (PDF, Italian)](reports/Energia_Megna_IT.pdf) · [Code and replication](technical/reproduce.en.md)

In the 10 MWh, 5 MW base case for Sicily’s day-ahead market, **Ridge earned the highest simulated margin of the five strategies**. Over 148 days it earned **€24,493 more** than D−1, a benchmark that uses the previous day’s prices.

A more accurate forecast can still lead to less profitable trades. Compared with using prices from a week earlier (D−7), Gradient Boosting cut mean absolute error by **12.2%** but earned **€14,456 less**.

[![Cumulative simulated margin difference between Ridge and D−1. The gain reached €24,493 over 148 valid days from July to November 2026.](assets/preview-en.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Energia/en/index.html)

<sub>Quarter-hourly prices for the Sicily bidding zone in the Italian day-ahead market (MGP) via Energy-Charts, Fraunhofer ISE. Independent analysis by Salvatore Megna, with AI assistance in analysis and writing. Results and interpretations are not official statements by Gestore dei Mercati Energetici S.p.A. (GME).</sub>

## Same volume sold, different timing

The day before delivery, the battery operator decides when to charge and when to sell electricity. I used [dynamic programming](src/sicily/dispatch.py) to turn each forecast into a feasible dispatch schedule for a 10 MWh, 5 MW battery. I then valued each schedule at observed day-ahead prices.

Across the 148 valid days out of 153 from July to November 2026, Ridge and D−1 each sold **1,406 MWh** and incurred the same degradation cost. Lower charging costs accounted for 67.5% of the gain.

| Base case | Ridge | D−1 | Impact on margin |
| --- | ---: | ---: | ---: |
| Revenue | €402,697 | €394,741 | +€7,956 |
| Charging cost | €208,883 | €225,420 | +€16,537 |
| Degradation | €5,624 | €5,624 | €0 |
| **Simulated margin** | **€188,190** | **€163,697** | **+€24,493** |

With dispatch schedules held fixed, the [paired block bootstrap](src/evidence/results.py) gives a 95% confidence interval of €16,908 to €32,665 for the total gain. Estimating the benefit to an operator would require its actual schedules and the cost of adopting Ridge.

## Why I kept Ridge

I used the **91 days from April to June 2026** for model development. Of the two Ridge penalties tested initially, λ = 0.01 gave the lowest mean absolute error. I then explored three questions in [14 comparisons](technical/reproduce.en.md). The 148 historical evaluation days played no part in model selection.

- **Would a different selection criterion help?** Maximising margin over the previous 84 days yielded gains of €97 for tuning λ alone and €88 for jointly tuning λ, the training window and the refitting frequency. Both estimates are relative to baseline Ridge and both remain uncertain.
- **Would a better price profile lead to better trades?** I tested LightGBM, N-HiTS and combinations of forecasts. A neural correction reduced Ridge’s mean absolute error by 5.11%. On 19 of the 61 days when the correction improved accuracy, it also reduced the margin.
- **What if the loss function gave more weight to the value of trades?** For the [Spread network](src/neural.py), I designed a loss function around 132 pairs of charging and discharging windows. Spread earned €5,937 less than Ridge. A comparison with the same network trained without the extra penalty leaves the effect of the penalty itself uncertain.

The neural corrector’s estimated gain of **€417** had a nominal 95% confidence interval of −€198 to +€1,013. A gain above €910 was required, alongside evidence of statistical and economic stability. Replacing Ridge would require confirmation on new data.

## Verify the results

To use the dashboard offline, extract the project and open `docs/en/index.html` or `docs/it/index.html` in your browser. Select 26 November in the calendar and switch from 10 to 20 MWh. D−1 loses less in the first case, Ridge in the second.

From the project root, run these commands with Python 3.12 to reconstruct the **€24,492.99** gain and the confidence intervals from the aggregates embedded in the HTML files.

```sh
python -m pip install -r requirements.txt
python -m src.evidence
python -m unittest discover -s tests -v
```

[Refitting the five strategies](technical/dispatch.md#from-price-forecasts-to-dispatch) requires an authorised copy of the historical prices. For the 14 exploratory comparisons, the repository provides aggregate results and code for model selection and the Spread network. The [technical guide](technical/reproduce.en.md) explains which experiments require further data or code. The [full report in Italian](reports/Energia_Megna_IT.pdf) discusses the limits of reconstructing what was available before each auction.
