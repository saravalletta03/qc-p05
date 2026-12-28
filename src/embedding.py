import csv
import json
import os
import time

import minorminer
from dwave.system import DWaveSampler

from load import load_instances
from model import build_bqm

P_SMOKE, P_COV, P_DUR = 3, 3, 0.5 # P scelte con il simulated annealing
TENTATIVI = 3
CARTELLA = "results/embeddings"

def trova_embedding(bqm, edgelist, tentativi=TENTATIVI):
    """Cerca l'embedding più volte e tiene il migliore."""
    migliore = None
    tempi = []
    for _ in range(tentativi):
        t0 = time.perf_counter()
        emb = minorminer.find_embedding(list(bqm.quadratic), edgelist)
        tempi.append(time.perf_counter() - t0)

        if not emb:
            continue

        lunghezze = [len(c) for c in emb.values()]
        punteggio = (max(lunghezze), sum(lunghezze))
        if migliore is None or punteggio < migliore[0]:
            migliore = (punteggio, emb)

    return (migliore[1] if migliore else None), tempi

def salva_embedding(emb, id_istanza):
    """Salva l'embedding in results/embeddings/<id>.json"""
    os.makedirs(CARTELLA, exist_ok=True)
    with open(f"{CARTELLA}/{id_istanza}.json", "w") as f:
        json.dump([[v, catena] for v, catena in emb.items()], f)


def carica_embedding(id_istanza):
    """Ricarica un embedding salvato."""
    with open(f"{CARTELLA}/{id_istanza}.json") as f:
        return {v: catena for v, catena in json.load(f)}

if __name__ == "__main__":
    qpu = DWaveSampler() # scarica la mappa del chip
    print("QPU:", qpu.solver.name)
    righe = []

    for I in load_instances("data/p05.json"):
        bqm = build_bqm(I, P_SMOKE, P_COV, P_DUR)
        emb, tempi = trova_embedding(bqm, qpu.edgelist)
        if emb is None:
            print(f"{I.id}: embedding NON trovato")
            continue

        salva_embedding(emb, I.id)
        lunghezze = [len(c) for c in emb.values()]
        riga = {
            "id": I.id,
            "blocco": I.blocco,
            "var_test": I.n,
            "var_slack": bqm.num_variables - I.n,
            "var_logiche": bqm.num_variables,
            "interazioni": bqm.num_interactions,
            "qubit_fisici": sum(lunghezze),
            "catena_max": max(lunghezze),
            "catena_media": round(sum(lunghezze) / len(lunghezze), 2),
            "tempo_medio_s": round(sum(tempi) / len(tempi), 3),
            "tempo_totale_s": round(sum(tempi), 3),
        }
        righe.append(riga)
        print(f"{I.id}: {riga['var_logiche']} variabili -> {riga['qubit_fisici']} qubit, "
              f"catena max {riga['catena_max']}, {riga['tempo_medio_s']} s per tentativo")

    with open("results/embedding.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=righe[0].keys())
        writer.writeheader()
        writer.writerows(righe)
    print("Salvato in results/embedding.csv")