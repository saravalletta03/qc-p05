# PILOTA: prova diverse impostazioni della QPU su 5 istanze (una per blocco)
# per capire quali usare poi nella produzione su tutte e 20.

import csv                                # per scrivere la tabella dei risultati

from load import load_instances           # legge le istanze dal JSON
from qpu import esegui                    # manda un problema alla QPU (con il contatore del tempo)
from check import riassunto               # conta letture valide, voto migliore, letture ottime
from penalty_tuning import leggi_ottimi   # legge gli ottimi trovati da CP-SAT

# la prima istanza di ogni blocco, dalla più piccola alla più grande
ISTANZE = ["P05-00", "P05-04", "P05-08", "P05-12", "P05-16"]

# forza delle catene: quante volte il collegamento più forte del BQM
CS_FATTORI = [1.0, 1.5, 2.0]

# durata dell'annealing per ogni lettura, in microsecondi (20 = default)
ANNEALING = [20, 100, 200]


# questa parte gira solo lanciando il file con: python src/pilot.py
if __name__ == "__main__":

    # dizionario {id: istanza}, per prendere un'istanza dal suo nome
    istanze = {I.id: I for I in load_instances("data/p05.json")}

    # dizionario {id: ottimo}, es. {"P05-00": -33, ...}
    ottimi = leggi_ottimi()

    # qui raccogliamo i risultati: una riga per ogni esecuzione
    righe = []

    # 5 istanze x 3 forze x 3 durate = 45 esecuzioni
    for id_ in ISTANZE:
        I = istanze[id_]
        for cs in CS_FATTORI:
            for at in ANNEALING:

                # manda il problema alla QPU: 1000 letture, P = (3, 3, 0.5)
                ss = esegui(I, 3, 3, 0.5, num_reads=1000, annealing_time=at, cs_fattore=cs)

                # controlla le 1000 risposte e le confronta con l'ottimo
                validi, migliore, n_ottimi = riassunto(I, ss, ottimi[id_])

                # aggiunge una riga alla tabella
                righe.append({
                    "id": id_,
                    "blocco": I.blocco,
                    "cs_fattore": cs,
                    "annealing_time": at,
                    "validi": validi,            # letture che rispettano tutte le regole
                    "migliore": migliore,        # voto migliore tra le valide (None se nessuna)
                    "ottimo": ottimi[id_],       # voto perfetto, da CP-SAT
                    "ottimi": n_ottimi,          # letture che raggiungono l'ottimo
                    # frazione media di catene rotte (0 = nessuna)
                    "catene_rotte": round(float(ss.record.chain_break_fraction.mean()), 4),
                    # tempo di QPU usato, da microsecondi a secondi
                    "qpu_access_s": ss.info["timing"]["qpu_access_time"] / 1e6,
                })

                # mostra a che punto siamo
                print(f"   -> valide {validi}/1000, migliore {migliore} (ottimo {ottimi[id_]}), ottime {n_ottimi}")

    # alla fine salva tutte le righe in un file CSV
    with open("results/pilota_qpu.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=righe[0].keys())
        writer.writeheader()       # prima riga: i nomi delle colonne
        writer.writerows(righe)    # poi una riga per ogni esecuzione
    print("Salvato in results/pilota_qpu.csv")