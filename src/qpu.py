import csv
import json
import os
from datetime import datetime

import dwave.inspector  # va importato prima di usare la QPU, per il Problem Inspector
from dwave.system import DWaveSampler, FixedEmbeddingComposite

from model import build_bqm
from embedding import carica_embedding

LIMITE_S = 240  # non superare 240 s di QPU (su 300): 60 s di riserva
LOG = "results/qpu_log.csv"
CARTELLA = "results/qpu"

_qpu = None  # collegamento alla QPU, creato alla prima esecuzione


def prendi_qpu():
    """Si collega alla QPU la prima volta, poi riusa lo stesso collegamento."""
    global _qpu
    if _qpu is None:
        _qpu = DWaveSampler(solver="Advantage_system6")
    return _qpu


def tempo_usato():
    """Somma il tempo di QPU già consumato, leggendo il registro (in secondi)."""
    if not os.path.exists(LOG):
        return 0.0
    with open(LOG) as f:
        return sum(float(r["qpu_access_s"]) for r in csv.DictReader(f))


def stima_tempo(num_reads, annealing_time=20):
    """Stima prudente del tempo di QPU di un'esecuzione (in secondi)."""
    return 0.02 + num_reads * (annealing_time + 200) * 1e-6


def esegui(I, P_smoke, P_cov, P_dur, num_reads=1000, chain_strength=None, annealing_time=20, cs_fattore=None):
    """Manda il BQM dell'istanza I alla QPU, con il controllo del tempo."""
    # 1) controllo del contatore
    usato = tempo_usato()
    stima = stima_tempo(num_reads, annealing_time)
    if usato + stima > LIMITE_S:
        raise RuntimeError(f"STOP: già usati {usato:.2f} s, questa esecuzione supererebbe il limite di {LIMITE_S} s")

    # 2) BQM ed embedding salvato
    bqm = build_bqm(I, P_smoke, P_cov, P_dur)
    # se c'è cs_fattore, la chain strength è un multiplo del collegamento più forte del BQM
    if cs_fattore is not None:
        max_J = max(abs(v) for v in bqm.quadratic.values())
        chain_strength = round(float(cs_fattore * max_J), 1)
    sampler = FixedEmbeddingComposite(prendi_qpu(), carica_embedding(I.id))

    # 3) esecuzione sulla QPU
    nome = f"{I.id}_P{P_smoke}-{P_cov}-{P_dur}_cs{chain_strength}_at{annealing_time}_{datetime.now():%m%d-%H%M%S}"
    sampleset = sampler.sample(
        bqm,
        num_reads=num_reads,
        chain_strength=chain_strength,
        annealing_time=annealing_time,  # microsecondi per lettura
        return_embedding=True,          # per leggere la chain_strength e per l'Inspector
        label=nome,
    )
    sampleset.resolve()

    # tempi, chain strength usata e catene rotte
    qpu_s = sampleset.info["timing"]["qpu_access_time"] / 1e6  # da microsecondi a secondi
    cs = sampleset.info["embedding_context"]["chain_strength"]
    catene_rotte = float(sampleset.record.chain_break_fraction.mean())

    # 4) registro del tempo consumato
    nuovo = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if nuovo:
            w.writerow(["quando", "nome", "id", "P_smoke", "P_cov", "P_dur",
                        "num_reads", "annealing_time", "chain_strength", "catene_rotte", "qpu_access_s"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), nome, I.id, P_smoke, P_cov, P_dur,
                    num_reads, annealing_time, round(cs, 3), round(catene_rotte, 4), qpu_s])

    # 5) salvataggio di tutte le risposte
    os.makedirs(CARTELLA, exist_ok=True)
    with open(f"{CARTELLA}/{nome}.json", "w") as f:
        json.dump(sampleset.to_serializable(), f, default=str)

    print(f"{nome}\n  qpu_access = {qpu_s * 1000:.1f} ms, chain_strength = {cs:.2f}, "
          f"catene rotte = {catene_rotte:.1%}, totale usato = {usato + qpu_s:.2f} s su {LIMITE_S} s")
    return sampleset