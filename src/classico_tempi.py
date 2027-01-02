"""Misura il tempo di CP-SAT: 5 prove per ognuna delle 20 istanze.

    python src/classico_tempi.py
"""
import csv
import statistics

from load import load_instances
from classic import solve_exact

PROVE = 5

if __name__ == "__main__":
    istanze = load_instances("data/p05.json")
    solve_exact(istanze[0])    # riscaldamento: questa prova non conta
    righe = []

    for I in istanze:
        prove = [solve_exact(I) for _ in range(PROVE)]
        tempi = [tempo for scelti, valore, ottimo, tempo in prove]
        riga = {
            "id": I.id, "blocco": I.blocco, "ottimo": int(prove[0][1]),
            "garantito": all(p[2] for p in prove),
            "tempo_medio_s": round(statistics.mean(tempi), 4),
            "tempo_std_s": round(statistics.stdev(tempi), 4),
        }
        righe.append(riga)
        print(f"{I.id}: ottimo {riga['ottimo']}, garantito {riga['garantito']}, "
              f"{riga['tempo_medio_s']} s (+/- {riga['tempo_std_s']})")

    with open("results/classico_tempi.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=righe[0].keys())
        writer.writeheader()
        writer.writerows(righe)
    print("Salvato in results/classico_tempi.csv")