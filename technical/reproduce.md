# Come verificare lo studio

[Analisi in italiano](../README.it.md) · [English](reproduce.en.md) · [Dal prezzo al programma di scambio](dispatch.md) · [Rapporto](../reports/sicily-battery-dispatch-report-it.pdf)

| Obiettivo | Ingresso | Che cosa si verifica |
| --- | --- | --- |
| [Ricalcolare il confronto](../src/evidence/results.py) | HTML inclusi | Contabilità, calendario, bootstrap, variazione del MAE e soglia |
| [Ricostruire la figura](../src/evidence/figure.py) | HTML oppure esportazione italiana | Tutti i 148 punti e i due SVG |
| [Ristimare le cinque strategie](dispatch.md) | Serie storica autorizzata | Selezione iniziale, previsioni, decisioni di scambio e margini |
| [Ripetere la selezione annidata](../src/selection.py) | Punteggi storici fuori campione per configurazione | Le quattro scelte a ciascuna delle quattro origini temporali |
| [Esaminare la perdita di Spread](../src/neural.py) | PyTorch e test sintetici | Valore dei 132 programmi, addestramento e isolamento temporale |

## Un ambiente pulito

Dalla radice estratta, con Python 3.12, crea un ambiente dedicato. L’installazione richiede i pacchetti o una loro copia locale. I calcoli successivi non effettuano richieste di rete.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.evidence
python -m unittest discover -s tests -v
python -m src.evidence.figure --out figure
```

In PowerShell attiva l’ambiente con `.venv\Scripts\Activate.ps1`. La suite base indica esplicitamente come saltate le prove che richiedono PyTorch. Gli esempi sintetici verificano il comportamento degli algoritmi. Le verifiche sui risultati usano gli aggregati dello studio.

## Il conto storico

Nel [calcolo](../src/evidence/results.py) leggo i blocchi JSON dei due HTML senza eseguire JavaScript. Le due copie devono coincidere. In `baseData.s.base.pairs` ogni riga contiene la data e i conti di Ridge e D−1, nell’ordine ricavi, costo di ricarica, usura e margine. Sommo gli scarti giornalieri e verifico anche i totali delle cinque strategie in `baseData.h` e `studyData.ledger`.

**7.955,81 €** di ricavi aggiuntivi più **16.537,18 €** di ricarica risparmiata e nessuna differenza di usura danno **24.492,99 €**. Le percentuali sono calcolate prima dell’arrotondamento. Il calo del MAE del boosting è relativo a D−7. Il calo del margine usa la stessa coppia e le stesse date. Per esempio, un errore sul livello del prezzo può lasciare convenienti le stesse ore di scambio. Un errore più piccolo che cambia il differenziale tra le ore può modificare il programma. La [prova su due intervalli](dispatch.md) rende visibile il meccanismo.

Per prendere come ingresso il CSV, apri la [dashboard italiana](../docs/it/index.html) dopo l’estrazione. Ripristina la configurazione base, seleziona la valutazione storica e scarica tutti i 148 giorni sotto il conto. Dalla radice esegui il comando seguente con il CSV nella cartella corrente e una destinazione nuova.

```sh
python -m src.evidence.figure --csv Energia_giorni_storico_base_148_IT.csv --out figure_csv
```

I file devono coincidere con [la figura italiana](../assets/preview-it.svg) e [quella inglese](../assets/preview-en.svg). L’asse orizzontale usa le date effettive. La linea congiunge i punti validi. Le date escluse non producono margini. Il 25 ottobre contiene 100 intervalli.

## Incertezza e scelte di sviluppo

Il bootstrap ricampiona differenze giornaliere appaiate, con blocchi circolari di sette giorni e 20.000 repliche. Nello storico, seme 20261217, le cinque esclusioni restano nelle 153 posizioni originarie. Per ogni replica moltiplico la media delle differenze valide per 148. L’intervallo al 95% usa i percentili 2,5 e 97,5. I programmi restano fissi. L’intervallo non quantifica l’incertezza dovuta alla ristima o a futuri cambiamenti del mercato.

I 91 giorni di sviluppo coprono il periodo 1° aprile–30 giugno 2026. La [selezione annidata](../src/selection.py) usa gli 84 giorni precedenti il 1° e 29 aprile, il 27 maggio e il 24 giugno. I periodi di applicazione durano 28, 28, 28 e 7 giorni. La scelta interna non usa i risultati del periodo successivo. La finestra interna è distinta dalla storia con cui si stimano i coefficienti.

- La prima ricerca massimizza il margine variando solo λ. La seconda varia anche la finestra di stima (365 o 84 giorni) e la ristima (ogni 28 o 7 giorni). Due ricerche congiunte minimizzano rispettivamente MAE e RMSE sui singoli intervalli. Per λ = 10^k, gli esponenti iniziali vanno da −6 a 2. Un vincitore all’estremo apre solo quel lato della griglia, fino a −8 o 4.
- Con i punteggi originali si può eseguire `python -m src.selection oof.csv`. Occorrono `date,slots,key,net,mae,mse` per ciascuna delle 52 configurazioni, comprese le riserve, dal 7 gennaio al 23 giugno. La chiave è `R_finestra_frequenza_esponente`. Il file è separato dagli aggregati disponibili nelle dashboard.
- Per il correttore il confronto giornaliero è in `baseData.d`. Il bootstrap usa il seme 441907. L’intervallo simultaneo applica la correzione di Bonferroni alla famiglia di 10 confronti. Spread appartiene a un altro protocollo, con 20 confronti per metrica. Il vantaggio richiesto supera il maggiore fra 10 € per giorno comune e l’1% del margine assoluto di Ridge. Si richiedono anche limiti inferiori positivi e stabilità fra periodi e scenari. Le 14 prove mostrate sono una selezione di esperimenti con protocolli distinti.
- A configurazione della rete densa invariata, Spread ha reso 2.229 € in meno della stessa rete senza penalità. L’intervallo simultaneo da −4.862 a +632 € include zero. I riepiloghi di Spread sono già calcolati. Per stimare di nuovo i suoi intervalli occorrono i saldi giornalieri di entrambe le reti.

## La perdita economica di Spread

[Il codice di addestramento](../src/neural.py) comprende la rete densa, Spread e N-HiTS compatto. Ogni giorno la rete usa sette profili passati di 96 prezzi. Chi chiama la funzione deve limitare i dati di stima ai profili e ai prezzi obiettivo già osservati prima della previsione. Il modulo riceve matrici prive di date. Il chiamante gestisce i cambi d’ora e seleziona giornate bersaglio di 96 intervalli. Le reti stimano correzioni alla media pesata 0,6 D−1 + 0,4 D−7. La funzione `pair_weights` valuta le 132 coppie ordinate di finestre distinte di due ore usando i soli prezzi di D−1. `spread_penalty` misura l’errore sul differenziale netto normalizzato. Al termine quadratico sui prezzi aggiungo metà della penalità pesata. I 132 programmi servono all’addestramento. Il programma operativo è scelto separatamente dalla programmazione dinamica a 15 minuti.

Per i [test delle reti](../tests/test_neural.py) su Linux x86-64, aggiungi il pacchetto CPU di PyTorch all’ambiente iniziale. Il primo comando recupera solo la ruota di PyTorch.

```sh
python -m pip download --no-deps --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.13.0+cpu -d wheels
python -m pip install --find-links wheels -r technical/neural-cpu.txt
python -m unittest discover -s tests -p test_neural.py -v
```

Lo studio usa i semi 19, 44 e 109. L’architettura selezionata per la rete densa resta fissa nel confronto con Spread. I test sintetici controllano la ripetibilità e ricostruiscono i singoli programmi. Il repository non comprende la pipeline completa dei 14 esperimenti, gli input meteo o le serie di prezzo. La ricostruzione delle dashboard dai sorgenti editoriali è separata dai calcoli presentati qui.

Per i dati, le condizioni d’uso e i contributi si veda [Fonti e software](sources.md).
