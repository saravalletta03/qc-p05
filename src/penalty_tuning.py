import csv
import time

from dwave.samplers import SimulatedAnnealingSampler

from load import load_instances
from model import build_bqm
from check import check, test_scelti

# Valori delle P da provare
P_VINCOLI = [1, 2, 3, 4, 5, 6, 7, 8] # per P_smoke e P_cov
P_DURATA = [0.5, 1, 2, 3] # per P_dur
RIPETIZIONI = 3 # ogni combinazione viene provata 3 volte perché il simulated annealing è casuale e serve una media
LETTURE = 100 # letture per ogni prova

def leggi_ottimi(path="results/classico.csv"):
    """Legge gli ottimi trovati da CP-SAT: {id istanza: valore ottimo}."""
    with open(path) as f:
        return {riga["id"]: int(riga["ottimo"]) for riga in csv.DictReader(f)}

def prova(I, sampler, P_smoke, P_cov, P_dur, ottimo, letture=LETTURE):
    """Esegue SA sul BQM e conta: letture valide, voto migliore, letture ottime."""
    bqm = build_bqm(I, P_smoke, P_cov, P_dur)
    ss = sampler.sample(bqm, num_reads=letture)
    ris = [check(I, test_scelti(s, I)) for s in ss.samples()]
    voti_validi = [obj for amm, obj, viol in ris if amm]
    n_validi = len(voti_validi)
    migliore = min(voti_validi) if voti_validi else None
    n_ottimi = sum(1 for v in voti_validi if v == ottimo)
    return n_validi, migliore, n_ottimi

if __name__ == "__main__":
    istanze = load_instances("data/p05.json")
    ottimi = leggi_ottimi()
    sampler = SimulatedAnnealingSampler()
    righe = []
    t0 = time.perf_counter()

    for I in istanze:
        for P_v in P_VINCOLI:
            for P_d in P_DURATA:
                for r in range(RIPETIZIONI):
                    n_validi, migliore, n_ottimi = prova(I, sampler, P_v, P_v, P_d, ottimi[I.id])
                    righe.append({
                        "id": I.id,
                        "blocco": I.blocco,
                        "P_smoke": P_v,
                        "P_cov": P_v,
                        "P_dur": P_d,
                        "ripetizione": r,
                        "letture": LETTURE,
                        "validi": n_validi,
                        "migliore": migliore,
                        "ottimi": n_ottimi,
                    })
        print(f"{I.id} fatto ({time.perf_counter() - t0:.0f} s)")

    with open("results/penalty_tuning_sa.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=righe[0].keys())
        writer.writeheader()
        writer.writerows(righe)
    print("Salvato in results/penalty_tuning_sa.csv")