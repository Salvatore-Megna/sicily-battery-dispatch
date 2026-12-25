# Dalla previsione al programma di scambio

[Italiano](../README.it.md) · [English](../README.md) · [English technical notes](#from-price-forecasts-to-dispatch)

Questo modulo riproduce la procedura delle cinque strategie storiche descritta nelle sezioni 2–4 del [rapporto](../reports/sicily-battery-dispatch-report-it.pdf). La selezione iniziale su aprile–giugno precede la valutazione di luglio–novembre. Le 14 prove esplorative successive hanno protocolli propri e restano fuori da questa procedura.

## Una prova senza dati di mercato

Un esempio sintetico di due quarti d’ora mostra perché il MAE può diminuire mentre il margine scende. I prezzi osservati nell’esempio sono 60 e 80 €/MWh. La prima previsione sovrastima entrambi, ma individua un differenziale che giustifica lo scambio. La seconda è più accurata e induce la batteria a restare ferma. Il margine di ciascun piano viene calcolato agli stessi prezzi osservati.

Dalla radice del progetto, con Python 3.12 e le [dipendenze](../requirements.txt) installate, eseguire il codice seguente in Python.

```python
import numpy as np
from src.sicily.dispatch import optimise, settle
from src.sicily.forecast import scores

observed = np.array([60.0, 80.0])
for forecast in ([100, 140], [71, 69]):
    moves = optimise(forecast)
    mae = scores(observed, forecast)["mae"]
    margin = settle(observed, moves).margin
    print(f"MAE {mae:.0f} EUR/MWh | {moves.tolist()} | {margin:.2f} EUR")
```

```text
MAE 50 EUR/MWh | [4, -4] | 9.04 EUR
MAE 11 EUR/MWh | [0, 0] | 0.00 EUR
```

Ogni passo corrisponde a 0,25 MWh interni. Per accumulare 1 MWh occorre acquistarne 1/0,95. La successiva scarica rende vendibili 0,95 MWh. Il primo programma genera quindi (80 − 4) × 0,95 − 60/0,95 = 9,04 € dopo l’usura. Il [test](../tests/test_dispatch.py) confronta anche l’ottimo dinamico con l’enumerazione esaustiva per una batteria più piccola.

```sh
python -m unittest discover -s tests -p test_dispatch.py -v
python -m src.sicily --help
```

## Replica storica condizionata ai dati

Il programma [src/sicily](../src/sicily/__main__.py) legge **solo una copia locale autorizzata** del JSON dei prezzi zonali di Energy-Charts, zona `IT-Sicily`, dal 1° ottobre 2025 al 30 novembre 2026 inclusi. La serie grezza e i diritti di utilizzo restano separati dal codice. Chi dispone dell’archivio può eseguire il comando seguente indicando il percorso del file.

```sh
python -m src.sicily --confirm-authorised snapshot.json
```

[prices.py](../src/sicily/prices.py) richiede `unix_seconds` e `price`, due vettori paralleli di 40.900 elementi, `unit` uguale a `EUR / MWh`, `deprecated` falso e le condizioni originali in `license_info`. Ogni riga canonica contiene i secondi UTC, una virgola, i centesimi o `NA` e un avanzamento di riga LF. L’impronta SHA-256 garantisce che una serie rivista non venga scambiata per il campione studiato. La copertura temporale e il nome della zona da soli non bastano.

Si conservano le 92 o 100 osservazioni dei cambi d’ora. Si interpola soltanto il ritardo quando manca l’ora primaverile nel profilo passato. I prezzi mancanti del 7 agosto escludono anche l’8, il 9, il 10 e il 14 agosto. Le versioni effettivamente ricevute prima delle 11 di D−1 non sono documentate. La simulazione è retrospettiva.

[forecast.py](../src/sicily/forecast.py) seleziona per MAE entro ciascuna famiglia. Ridge sceglie fra λ = 0,01 e 0,1. Il boosting sceglie fra 50 e 100 alberi a un taglio. Le variabili si aggiornano ogni giorno. La ristima avviene **ogni 28 giorni di calendario sui 365 giorni precedenti al massimo**. L’ultima, il 18 novembre 2026, usa 360 giornate valide dal 18 novembre 2025 al 17 novembre 2026. Si aggiornano i coefficienti sui dati passati senza riaprire la selezione degli iperparametri.

[dispatch.py](../src/sicily/dispatch.py) risolve il programma con due variabili di stato, la carica e il budget residuo di scarica. [Il comando](../src/sicily/__main__.py) restituisce in JSON errori, scelte, giorni esclusi, conti delle cinque strategie e limite teorico a prezzi noti. I riferimenti per il controllo sono 148 giornate, 14.212 intervalli e un vantaggio simulato di Ridge su D−1 di 24.492,99 €.

## From price forecasts to dispatch

Run the Python example and the two checks above from the project root using Python 3.12 and the packages in [requirements.txt](../requirements.txt). The two synthetic forecasts illustrate the decision at stake. The first captures a profitable spread despite a large error in price levels. The second cuts MAE from €50 to €11 per MWh but leaves the battery idle. The €9.04 difference is an illustrative calculation. The market results are reported separately in [the study](../reports/sicily-battery-dispatch-report-en.pdf), sections 2–4.

**Re-estimation requires the authorised historical Energy-Charts JSON.** The command above reads a local file only. It validates the original terms, units and UTC grid of 40,900 quarter hours for the Sicily bidding zone from 1 October 2025 through 30 November 2026. The sample hash covers Unix seconds and integer cents or missing values. A fresh export may differ. The study assumes previous auction outcomes were available at 11:00 Italian time on the day before delivery. The exact versions received at each forecast origin are unknown.

The model uses four lagged prices, each lagged day’s mean, minimum and maximum, two daily harmonics, seven weekday indicators and a national holiday indicator. Delivery times follow Europe/Rome. The spring gap is interpolated only in a past profile. Each repeated autumn quarter retains its own observed price. The missing day on 7 August and the four dates requiring it as a lag are excluded.

The first fit uses 175 days. The April–June validation period selects the lowest MAE within each model family. Ridge uses training-only standardisation and an unpenalised intercept, with `n × λ` on the diagonal of the normal equations. Gradient Boosting fits one split per stage at a training decile, with at least 30 observations per leaf and a learning rate of 0.12. July–November observations can enter later fits as past data. They cannot change the chosen hyperparameters. Refits are 28 calendar days apart and use up to 365 previous days. The calendar benchmark applies D−7 from Saturday through Monday and D−1 otherwise.

For a 10 MWh, 5 MW battery, 40 grid steps and 95% efficiency each way permit four steps of charging and five of discharging per interval. Backward induction maximises revenue less charging costs and €4 per MWh sold. The battery starts and ends half full and can discharge at most one equivalent full cycle. Idle wins ties, followed by the lowest next state of charge. Settlement holds the chosen schedule fixed. The perfect-foresight bound uses the same grid and constraints.

This extract follows the original historical study code. The dispatch recursion is vectorised in NumPy. Neither fitting nor optimisation requires a random seed. Synthetic tests cover the delivery calendar, time separation, accounting and optimality. Full re-estimation on the study prices requires the restricted source file. The 14 later development experiments are outside this command.

---

Prezzi zonali MGP Sicilia a 15 minuti tramite Energy-Charts di Fraunhofer ISE. Elaborazione indipendente di Salvatore Megna, con assistenza di intelligenza artificiale per analisi e redazione. Risultati e interpretazioni non costituiscono comunicazioni ufficiali del Gestore dei Mercati Energetici S.p.A. (GME).

Quarter-hourly prices for the Sicily bidding zone in the Italian day-ahead market (MGP) via Energy-Charts, Fraunhofer ISE. Independent analysis by Salvatore Megna, with AI assistance in analysis and writing. Results and interpretations are not official statements by Gestore dei Mercati Energetici S.p.A. (GME).
