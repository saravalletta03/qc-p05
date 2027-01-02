"""Tutti gli esperimenti sulla QPU, con un solo comando:

    python src/esperimenti_qpu.py

FASE 1 - pilota:     prova 9 impostazioni su 5 istanze (una per blocco)
FASE 2 - scelta:     prende da sola l'impostazione migliore
FASE 3 - produzione: la usa su tutte le 20 istanze, 3 volte ciascuna

Ogni risultato viene salvato subito. Se lo script si interrompe, basta
rilanciarlo: salta quello che è già stato fatto e non spreca tempo di QPU.
"""
import csv
import os

from load import load_instances
from qpu import esegui, tempo_usato
from check import riassunto
from penalty_tuning import leggi_ottimi

# penalità scelte con il simulated annealing: P_smoke, P_cov, P_dur
P = (3, 3, 0.5)
LETTURE = 1000

# pilota: la prima istanza di ogni blocco e i valori da provare
ISTANZE_PILOTA = ["P05-00", "P05-04", "P05-08", "P05-12", "P05-16"]
CS_FATTORI = [1.0, 1.5, 2.0]    # forza delle catene (volte il collegamento più forte)
ANNEALING = [20, 100, 200]      # durata di ogni lettura, in microsecondi

# produzione: quante volte ripetere ogni istanza
RIPETIZIONI = 3

FILE_PILOTA = "results/pilota_qpu.csv"
FILE_PRODUZIONE = "results/produzione_qpu.csv"
COLONNE = ["id", "blocco", "cs_fattore", "annealing_time", "ripetizione", "letture",
           "validi", "migliore", "ottimo", "ottimi", "catene_rotte", "qpu_access_s"]


def leggi_righe(file):
    """Legge i risultati già salvati (lista vuota se il file non c'è)."""
    if not os.path.exists(file):
        return []
    with open(file, newline="") as f:
        return list(csv.DictReader(f))


def aggiungi_riga(file, riga):
    """Aggiunge subito una riga al file, così non si perde niente."""
    nuovo = not os.path.exists(file)
    with open(file, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLONNE)
        if nuovo:
            writer.writeheader()
        writer.writerow(riga)


def esegui_lista(file, lavori, istanze, ottimi):
    """Esegue una lista di lavori (id, cs, annealing, ripetizione), saltando quelli già fatti."""
    fatti = {(r["id"], float(r["cs_fattore"]), float(r["annealing_time"]), int(r["ripetizione"]))
             for r in leggi_righe(file)}

    for numero, (id_, cs, at, rip) in enumerate(lavori, start=1):
        if (id_, float(cs), float(at), rip) in fatti:
            continue

        I = istanze[id_]
        print(f"[{numero}/{len(lavori)}] {id_}  cs_fattore={cs}  annealing={at}  ripetizione={rip}")
        ss = esegui(I, *P, num_reads=LETTURE, annealing_time=at, cs_fattore=cs)
        validi, migliore, n_ottimi = riassunto(I, ss, ottimi[id_])
        aggiungi_riga(file, {
            "id": id_, "blocco": I.blocco, "cs_fattore": cs, "annealing_time": at,
            "ripetizione": rip, "letture": LETTURE,
            "validi": validi, "migliore": migliore, "ottimo": ottimi[id_], "ottimi": n_ottimi,
            "catene_rotte": round(float(ss.record.chain_break_fraction.mean()), 4),
            "qpu_access_s": ss.info["timing"]["qpu_access_time"] / 1e6,
        })
        print(f"   -> valide {validi}/{LETTURE}, migliore {migliore} (ottimo {ottimi[id_]}), ottime {n_ottimi}")


def scegli_migliore(righe):
    """Sceglie l'impostazione che trova soluzioni valide su più istanze.
    A parità, quella con più letture valide in totale.
    A parità ancora, quella con l'annealing più corto (costa meno).
    """
    punteggi = {}
    for r in righe:
        chiave = (float(r["cs_fattore"]), int(r["annealing_time"]))
        istanze_ok, totale = punteggi.get(chiave, (0, 0))
        validi = int(r["validi"])
        punteggi[chiave] = (istanze_ok + (validi > 0), totale + validi)

    print("\nRiassunto del pilota:")
    for (cs, at), (istanze_ok, totale) in sorted(punteggi.items()):
        print(f"  cs_fattore={cs}  annealing={at:>3}  ->  istanze con soluzioni valide: "
              f"{istanze_ok}/{len(ISTANZE_PILOTA)}, letture valide in totale: {totale}")
    return max(punteggi, key=lambda c: (punteggi[c][0], punteggi[c][1], -c[1]))


if __name__ == "__main__":
    istanze = {I.id: I for I in load_instances("data/p05.json")}
    ottimi = leggi_ottimi()

    print("=== FASE 1: pilota ===")
    lavori = [(id_, cs, at, 1) for id_ in ISTANZE_PILOTA for cs in CS_FATTORI for at in ANNEALING]
    esegui_lista(FILE_PILOTA, lavori, istanze, ottimi)

    print("\n=== FASE 2: scelta ===")
    cs, at = scegli_migliore(leggi_righe(FILE_PILOTA))
    print(f"Impostazione scelta: cs_fattore={cs}, annealing_time={at}")

    print("\n=== FASE 3: produzione ===")
    lavori = [(id_, cs, at, rip) for id_ in istanze for rip in range(1, RIPETIZIONI + 1)]
    esegui_lista(FILE_PRODUZIONE, lavori, istanze, ottimi)

    print(f"\nFINITO. Tempo di QPU usato in totale: {tempo_usato():.1f} s")
