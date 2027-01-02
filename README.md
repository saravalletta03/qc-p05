# Minimizzazione di una test suite su QPU D-Wave

Progetto n. 5 del corso di Quantum Computing, AA 2026/2027, Roma Tre.
Il problema è formulato come BQM e risolto sulla QPU D-Wave (Advantage_system6),
poi confrontato con CP-SAT (esatto) e simulated annealing.

## Installazione
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
Gli script che si collegano a D-Wave richiedono un account: `dwave setup --auth`.

## Esecuzione
Dalla cartella principale, in quest'ordine:

| Comando | Cosa fa | Account D-Wave |
|---|---|---|
| `python src/classic.py` | ottimi con CP-SAT | no |
| `python src/penalty_tuning.py` | taratura delle penalità con SA | no |
| `python src/embedding.py` | embedding delle 20 istanze | sì (non usa tempo di QPU) |
| `python src/esperimenti_qpu.py` | pilota e produzione sulla QPU | sì |
| `python src/sa_finale.py` | SA alla pari con la QPU | no |
| `python src/classico_tempi.py` | tempi medi di CP-SAT | no |
| `python src/analisi.py` | tabelle e grafici | no |

`load.py`, `model.py`, `check.py` e `qpu.py` contengono le funzioni comuni.
I risultati sono in `results/`, i grafici in `figure/`.