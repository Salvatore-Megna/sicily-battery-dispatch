# Prevedere meglio i prezzi aumenta il margine della batteria?

[English](README.en.md) · [Dashboard IT](https://salvatore-megna.github.io/Salvatore-Megna/Energia/it/index.html) · [Dashboard EN](https://salvatore-megna.github.io/Salvatore-Megna/Energia/en/index.html) · [Rapporto PDF](reports/Energia_Megna_IT.pdf) · [Codice e replica](technical/reproduce.md)

In Sicilia, nella configurazione base da 10 MWh e 5 MW, **Ridge ha ottenuto il margine simulato più alto fra cinque strategie**. In 148 giorni ha reso **24.493 € in più** rispetto a D−1, che usa i prezzi del giorno precedente.

Una previsione più precisa può però suggerire scambi meno redditizi. Rispetto ai prezzi di sette giorni prima (D−7), il Gradient Boosting ha ridotto l’errore assoluto medio del **12,2%** e il margine di **14.456 €**.

[![Margine simulato cumulato di Ridge meno D−1. Lo scarto raggiunge 24.493 € nelle 148 giornate valide da luglio a novembre 2026.](assets/preview-it.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Energia/it/index.html)

<sub>Prezzi zonali MGP Sicilia a 15 minuti tramite Energy-Charts di Fraunhofer ISE. Elaborazione indipendente di Salvatore Megna, con assistenza di intelligenza artificiale per analisi e redazione. Risultati e interpretazioni non costituiscono comunicazioni ufficiali del Gestore dei Mercati Energetici S.p.A. (GME).</sub>

## Stesso volume venduto, orari diversi

Il giorno prima della consegna, chi gestisce la batteria deve scegliere quando caricarla e quando vendere energia. Per ciascuna previsione ho calcolato il programma di scambio con la [programmazione dinamica](src/sicily/dispatch.py), rispettando i vincoli di una batteria da 10 MWh e 5 MW. Ho poi valutato ogni programma ai prezzi osservati sul Mercato del Giorno Prima.

Tra luglio e novembre 2026, nelle 148 giornate valide su 153, Ridge e D−1 hanno venduto entrambi **1.406 MWh**. L’usura è costata quindi lo stesso. Il 67,5% del vantaggio di Ridge deriva dai minori costi di ricarica.

| Configurazione base | Ridge | D−1 | Effetto sul margine |
| --- | ---: | ---: | ---: |
| Ricavi | 402.697 € | 394.741 € | +7.956 € |
| Costo di ricarica | 208.883 € | 225.420 € | +16.537 € |
| Usura | 5.624 € | 5.624 € | 0 € |
| **Margine simulato** | **188.190 €** | **163.697 €** | **+24.493 €** |

A programmi fissi, il [bootstrap appaiato a blocchi](src/evidence/results.py) stima per il vantaggio complessivo un intervallo di confidenza al 95% da 16.908 a 32.665 €. Per stabilire quanto varrebbe Ridge per un’impresa servono i programmi effettivi del gestore e i costi di adozione.

## Perché ho mantenuto Ridge

Ho riservato allo sviluppo i **91 giorni da aprile a giugno 2026**. Nella selezione iniziale, Ridge con λ = 0,01 ha commesso l’errore medio assoluto più basso fra le due penalizzazioni provate. Ho poi approfondito tre ipotesi in [14 confronti esplorativi](technical/reproduce.md), escludendo le 148 giornate storiche dalle decisioni di sviluppo.

- **Cambiare il criterio di scelta.** Massimizzando il margine degli 84 giorni precedenti, la selezione del solo λ ha reso 97 € più di Ridge iniziale. La selezione congiunta di λ, finestra di stima e frequenza di ristima ha reso 88 € in più rispetto allo stesso riferimento. Entrambe le stime restano incerte.
- **Prevedere meglio la curva dei prezzi.** Ho confrontato anche LightGBM, N-HiTS e combinazioni di previsioni. Il correttore neurale ha ridotto l’errore medio assoluto di Ridge del 5,11%. In 19 delle 61 giornate in cui è stato più preciso, il margine è diminuito.
- **Dare più peso agli errori che cambiano il valore degli scambi.** Per la [rete Spread](src/neural.py) ho costruito una funzione di perdita che considera 132 coppie di finestre di acquisto e vendita. Spread ha reso 5.937 € in meno di Ridge. Il confronto con la stessa rete senza penalità aggiuntiva lascia incerto l’effetto specifico della penalità.

Il vantaggio stimato del correttore è di **417 €**, con intervallo nominale al 95% da −198 a +1.013 €. La soglia di ricerca di 910 € era un requisito necessario insieme alla stabilità statistica ed economica. Per proporre un’alternativa a Ridge occorre una verifica su dati nuovi.

## Verificare il risultato

Per consultare la dashboard offline, estrai il progetto e apri `docs/it/index.html` o `docs/en/index.html` nel browser. Nel calendario seleziona il 26 novembre e passa da 10 a 20 MWh. D−1 perde meno nella prima configurazione, Ridge nella seconda.

Con Python 3.12, dalla radice del progetto, puoi ricostruire il vantaggio di **24.492,99 €** e gli intervalli usando gli aggregati incorporati negli HTML.

```sh
python -m pip install -r requirements.txt
python -m src.evidence
python -m unittest discover -s tests -v
```

Per [ristimare le cinque strategie](technical/dispatch.md) serve una copia autorizzata dei prezzi storici. Per i 14 confronti esplorativi puoi verificare i risultati aggregati e ispezionare il codice di selezione e della rete Spread. La [guida tecnica](technical/reproduce.md) specifica quali esperimenti richiedono dati o procedure aggiuntive. Il [rapporto completo in italiano](reports/Energia_Megna_IT.pdf) documenta anche i limiti sulla disponibilità dei dati prima dell’asta.
