# Reproducing the results

[README](../README.md) · [Italiano](reproduce.md) · [Forecasts and dispatch](dispatch.md#from-price-forecasts-to-dispatch) · [English report](../reports/sicily-battery-dispatch-report-en.pdf)

| Task | Input | What you can check |
| --- | --- | --- |
| [Reconcile the results](../src/evidence/results.py) | Bundled HTML files | Cash flows, calendar, bootstrap intervals, change in MAE and economic threshold |
| [Rebuild the figure](../src/evidence/figure.py) | HTML or Italian CSV export | All 148 points and both SVG files |
| [Refit the five strategies](dispatch.md#from-price-forecasts-to-dispatch) | Authorised historical prices | Initial model selection, forecasts, dispatch and settlement |
| [Repeat nested selection](../src/selection.py) | Historical out-of-sample scores by configuration | Four decisions at each of four forecast origins |
| [Inspect the Spread loss](../src/neural.py) | PyTorch and synthetic tests | The value of 132 two-window schedules, model fitting and temporal isolation |

## Clean environment

Start in the extracted project root with Python 3.12. Installation requires access to the packages or a local wheel directory. The calculations run offline.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.evidence
python -m unittest discover -s tests -v
python -m src.evidence.figure --out figures
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`. The base suite explicitly skips the optional PyTorch tests. Synthetic cases check algorithm behaviour. Regression tests of reported results use the study aggregates.

## Historical accounts

The [reconciliation code](../src/evidence/results.py) reads the JSON blocks from the two offline dashboards without executing JavaScript. Their contents must match. In `baseData.s.base.pairs` each row contains the date and the accounts for Ridge and D−1. Each account lists revenue, charging cost, degradation and margin in that order. The code sums the daily differences and cross-checks the five strategy totals in `baseData.h` and `studyData.ledger`.

**€7,955.81** in extra revenue plus **€16,537.18** in charging savings and no change in degradation give **€24,492.99**. Percentage changes use unrounded values. Both the MAE reduction and the margin shortfall for Gradient Boosting use D−7 as the benchmark on the same dates. A level error can leave the best trading hours unchanged. A smaller error that alters a price spread can change the dispatch decision. Try the [two-interval example](dispatch.md).

To rebuild the figures from CSV, open the [Italian dashboard](../docs/it/index.html) locally, reset the base case and select the historical evaluation. Below the daily accounts, download all 148 days. Place the CSV in the project root and use a new output directory.

```sh
python -m src.evidence.figure --csv Energia_giorni_storico_base_148_IT.csv --out figures_csv
```

The results should match the [Italian](../assets/preview-it.svg) and [English](../assets/preview-en.svg) figures. The horizontal axis uses calendar dates. The line joins valid observations. No margins are assigned to excluded dates. The day the clocks went back, 25 October, has 100 intervals.

## Inference and model selection

The paired bootstrap resamples daily differences in circular seven-day blocks with 20,000 draws. In the historical evaluation, seed 20261217, the five excluded dates stay in their positions on the 153-day calendar. Each resampled mean over valid pairs is multiplied by 148. The 95% interval uses the 2.5th and 97.5th percentiles. Dispatch schedules are held fixed. This interval does not capture uncertainty from refitting or future market changes.

Development covers 91 days, 1 April to 30 June 2026. [Nested selection](../src/selection.py) looks back 84 days from 1 April, 29 April, 27 May and 24 June. Each decision applies to the next 28, 28, 28 or 7 days respectively. These outcomes play no role in that decision. The selection window is separate from the training window used to estimate coefficients.

- One search maximises margin over λ alone. A second search also varies the training window (365 or 84 days) and refit interval (28 or 7 days). Two more joint searches minimise pooled MAE or RMSE. The initial grid for λ = 10^k runs from k = −6 to 2. If the winner is on a boundary, the search expands once on that side only, to −8 or 4.
- With access to the original score panel, run `python -m src.selection oof.csv`. Columns are `date,slots,key,net,mae,mse` for all 52 configurations including reserves, from 7 January through 23 June. The key is `R_window_refit_exponent`. This panel is separate from the dashboard aggregates.
- For the neural corrector, `baseData.d` contains the daily pairs. The bootstrap uses seed 441907. The simultaneous interval uses a Bonferroni adjustment for a family of 10 comparisons. Spread belongs to a separate protocol with 20 comparisons per metric. The economic hurdle is the larger of €10 per common day and 1% of the absolute Ridge margin. Positive lower bounds and stability across periods and scenarios were also required. The 14 experiments shown in the dashboard span several protocols.
- With the dense network configuration held fixed, Spread earned €2,229 less than the same network without the extra penalty. The simultaneous interval from −€4,862 to +€632 includes zero. The dashboard contains precomputed Spread summaries. Re-estimating its intervals requires the daily accounts for both networks.

## The Spread loss

The [training code](../src/neural.py) includes the dense network, Spread and compact N-HiTS. Each forecast uses seven previous profiles of 96 prices. The caller must restrict training inputs and targets to past observations. The network receives arrays without dates. The caller handles clock changes and selects training targets with 96 intervals. The networks learn corrections to the weighted average 0.6 D−1 + 0.4 D−7. The function `pair_weights` scores 132 ordered pairs of distinct two-hour windows using only D−1 prices. The function `spread_penalty` measures the normalised error in the net spread. The training objective adds half the weighted penalty to the mean squared price error. These 132 schedules serve only to train the network. The dynamic programme chooses the operating schedule separately at 15-minute resolution.

To run the [neural tests](../tests/test_neural.py) on Linux x86-64, add CPU PyTorch to the base environment. The first command downloads only the PyTorch wheel.

```sh
python -m pip download --no-deps --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.13.0+cpu -d wheels
python -m pip install --find-links wheels -r technical/neural-cpu.txt
python -m unittest discover -s tests -p test_neural.py -v
```

The study used seeds 19, 44 and 109. The architecture selected for the dense network was held fixed for Spread. Synthetic tests check repeatability and reconstruct individual trades. The repository excludes the full training pipeline for all 14 experiments, weather inputs and raw prices. Building the dashboards from their editorial sources is a separate process.

See [Data and software](sources.md) for attribution and limits on reuse.
