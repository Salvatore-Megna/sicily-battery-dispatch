# Previsione dei prezzi e ottimizzazione dell’accumulo nel mercato elettrico siciliano

[![Impianto di accumulo ai piedi dell’Etna](assets/sicily-battery-dispatch.jpg)](https://salvatore-megna.github.io/Salvatore-Megna/Energia/it/index.html)

Sul Mercato del Giorno Prima gli orari di carica e scarica si decidono prima di conoscere i prezzi. Ho confrontato cinque strategie per misurare quanto vale una previsione più precisa quando si traduce in acquisti e vendite di energia.

| Lingua | Dashboard | Rapporto | Sintesi |
| --- | --- | --- | --- |
| **Italiano** | [Apri](https://salvatore-megna.github.io/Salvatore-Megna/Energia/it/index.html) | [PDF · 32 pagine](reports/sicily-battery-dispatch-report-it.pdf) | [PDF · 1 pagina](reports/sicily-battery-dispatch-brief-it.pdf) |
| [English](README.md) | [Open](https://salvatore-megna.github.io/Salvatore-Megna/Energia/en/index.html) | [PDF · 32 pages](reports/sicily-battery-dispatch-report-en.pdf) | [PDF · 1 page](reports/sicily-battery-dispatch-brief-en.pdf) |

## Risultati

Per una batteria da 10 MWh e 5 MW, **Ridge ha ottenuto il margine simulato più alto**. In 148 giorni ha reso **24.493 € in più** rispetto a D−1, la strategia che usa i prezzi del giorno precedente.

[![Margine simulato cumulato di Ridge meno D−1. Lo scarto raggiunge 24.493 € nelle 148 giornate valide da luglio a novembre 2026.](assets/preview-it.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Energia/it/index.html)

<sub>Prezzi zonali MGP Sicilia a 15 minuti tramite Energy-Charts di Fraunhofer ISE. Elaborazione indipendente di Salvatore Megna, con assistenza di intelligenza artificiale per analisi e redazione. Risultati e interpretazioni non costituiscono comunicazioni ufficiali del Gestore dei Mercati Energetici S.p.A. (GME).</sub>

### Stesso volume venduto, orari diversi

Tra luglio e novembre 2026, nelle 148 giornate valide su 153, Ridge e D−1 hanno venduto entrambi **1.406 MWh**. L’usura è costata quindi lo stesso. Il 67,5% del vantaggio di Ridge deriva dai minori costi di ricarica.

| Configurazione base | Ridge | D−1 | Effetto sul margine |
| --- | ---: | ---: | ---: |
| Ricavi | 402.697 € | 394.741 € | +7.956 € |
| Costo di ricarica | 208.883 € | 225.420 € | +16.537 € |
| Usura | 5.624 € | 5.624 € | 0 € |
| **Margine simulato** | **188.190 €** | **163.697 €** | **+24.493 €** |

A programmi fissi, il [bootstrap appaiato a blocchi](src/evidence/results.py) stima per il vantaggio complessivo un intervallo di confidenza al 95% da 16.908 a 32.665 €. Per stabilire quanto varrebbe Ridge per un’impresa servono i programmi effettivi del gestore e i costi di adozione.

## Metodo

Ho usato le quotazioni siciliane a intervalli di 15 minuti. Per ogni previsione ho calcolato con la [programmazione dinamica](src/sicily/dispatch.py) gli orari di carica e scarica compatibili con i vincoli della batteria. Ai prezzi osservati ho poi calcolato i ricavi delle vendite e sottratto i costi di ricarica e di usura.

Ho riservato allo sviluppo i **91 giorni da aprile a giugno 2026**. Nella selezione iniziale, Ridge con λ = 0,01 ha commesso l’errore medio assoluto più basso fra le due penalizzazioni provate. Ho poi esaminato criteri di selezione, previsioni e funzioni di perdita alternativi in [14 confronti esplorativi](technical/reproduce.md), escludendo le 148 giornate storiche dalle decisioni di sviluppo.

[![Ridge ha l’errore medio assoluto più basso e il margine più alto. Il Gradient Boosting ha un errore inferiore a D−7 e un margine più basso.](assets/study-it.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Energia/it/index.html)

Una previsione più precisa può però suggerire scambi meno redditizi. Rispetto ai prezzi di sette giorni prima (D−7), il Gradient Boosting ha ridotto l’errore assoluto medio del **12,2%** e il margine di **14.456 €**.

### Scelta del modello e limiti

Il confronto si basa sui margini prima dell’arrotondamento. La simulazione ricostruisce le decisioni con dati storici. Restano incertezze su quali informazioni fossero effettivamente disponibili al momento di ciascuna asta.

Ho confrontato Ridge anche con LightGBM, N-HiTS e combinazioni di previsioni. Un correttore neurale ha ridotto l’errore medio assoluto del 5,11%. In 19 delle 61 giornate in cui la previsione è migliorata, il margine è diminuito.

Il vantaggio stimato del correttore è di **417 €**, con intervallo nominale al 95% da −198 a +1.013 €. La soglia di ricerca di 910 € era un requisito necessario insieme alla stabilità statistica ed economica. Per proporre un’alternativa a Ridge occorre una verifica su dati nuovi.

<details>
<summary>Selezione temporale e funzione di perdita della rete Spread</summary>

- **Cambiare il criterio di scelta.** Massimizzando il margine degli 84 giorni precedenti, la selezione del solo λ ha reso 97 € più di Ridge iniziale. La selezione congiunta di λ, finestra di stima e frequenza di ristima ha reso 88 € in più rispetto allo stesso riferimento. Entrambe le stime restano incerte.
- **Dare più peso agli errori che cambiano il valore degli scambi.** Per la [rete Spread](src/neural.py) ho costruito una funzione di perdita che considera 132 coppie di finestre di acquisto e vendita. Spread ha reso 5.937 € in meno di Ridge. Il confronto con la stessa rete senza penalità aggiuntiva lascia incerto l’effetto specifico della penalità.

</details>

## Esplora la dashboard

Nel [calendario della dashboard](https://salvatore-megna.github.io/Salvatore-Megna/Energia/it/index.html) seleziona il **26 novembre** e porta la capacità da 10 a 20 MWh. Con 10 MWh le perdite sono minori usando D−1, con 20 MWh sono minori usando Ridge.

## Verifica dei risultati

Per lavorare offline, [scarica il progetto](https://github.com/Salvatore-Megna/sicily-battery-dispatch/archive/refs/heads/main.zip), estrai lo ZIP e apri `docs/it/index.html` nel browser. Esegui i comandi dalla cartella principale.

Con Python 3.12 puoi ricostruire il vantaggio di **24.492,99 €** e gli intervalli usando gli aggregati incorporati negli HTML.

```sh
python -m pip install -r requirements.txt
python -m src.evidence
python -B tools/study_figure.py --check
python -B -m unittest discover -s tests -v
```

Per [ristimare le cinque strategie](technical/dispatch.md) serve una copia autorizzata dei prezzi storici. Per i 14 confronti esplorativi puoi verificare i risultati aggregati e ispezionare il codice di selezione e della rete Spread. La [guida tecnica](technical/reproduce.md) specifica quali esperimenti richiedono dati o procedure aggiuntive.

[Previsioni e ottimizzazione](src/sicily/) · [Analisi statistica](src/evidence/) · [Selezione](src/selection.py) · [Rete Spread](src/neural.py) · [Test](tests/)

---

**Salvatore Megna** · [Indice dei rapporti](reports/) · [Fonti e crediti](technical/sources.md) · [Portfolio](https://salvatore-megna.github.io/Salvatore-Megna/)
