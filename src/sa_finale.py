"""Simulated annealing su tutte le 20 istanze, alla pari con la QPU:
stesse penalità, stesse letture, stesse ripetizioni.

    python src/sa_finale.py
"""
import csv
import time

from dwave.samplers import SimulatedAnnealingSampler

from load import load_instances
from model import build_bqm
from check import riassunto
from penalty_tuning import leggi_ottimi

P = (3, 3, 0.5)      # P_smoke, P_cov, P_dur: le stesse della QPU
LETTURE = 1000       # come la QPU
RIPETIZIONI = 3      # come la QPU

if __name__ == "__main__":
    ottimi = leggi_ottimi()
    sampler = SimulatedAnnealingSampler()
    righe = []

    for I in load_instances("data/p05.json"):
        bqm = build_bqm(I, *P)
        for rip in range(1, RIPETIZIONI + 1):
            # il cronometro misura solo il simulated annealing
            t0 = time.perf_counter()
            ss = sampler.sample(bqm, num_reads=LETTURE)
            tempo = time.perf_counter() - t0

            # controlla le 1000 risposte e le confronta con l'ottimo di CP-SAT
            validi, migliore, n_ottimi = riassunto(I, ss, ottimi[I.id])
            righe.append({
                "id": I.id, "blocco": I.blocco, "ripetizione": rip, "letture": LETTURE,
                "validi": validi, "migliore": migliore,
                "ottimo": ottimi[I.id], "ottimi": n_ottimi,
                "tempo_s": round(tempo, 4),
            })
            print(f"{I.id} ({rip}/{RIPETIZIONI}): valide {validi}/{LETTURE}, "
                  f"migliore {migliore} (ottimo {ottimi[I.id]}), ottime {n_ottimi}, {tempo:.2f} s")

    with open("results/sa_finale.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=righe[0].keys())
        writer.writeheader()
        writer.writerows(righe)
    print("Salvato in results/sa_finale.csv")