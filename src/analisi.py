"""Tabelle e grafici per la relazione, blocco per blocco.

    python src/analisi.py

Funziona anche senza i dati della QPU: quando arrivano, basta rilanciarlo.
Crea results/tabella_blocchi.csv, figure/confronto.png e figure/confronto.pdf
"""
import os

import matplotlib
matplotlib.use("Agg")                # salva i grafici su file, senza aprire finestre
import matplotlib.pyplot as plt
import pandas as pd

COLORI = {"QPU": "#257de0", "SA": "#f47230", "CP-SAT": "#00b894", "Embedding": "#6b6a66"}
SEGNI = {"QPU": "o", "SA": "s", "CP-SAT": "^", "Embedding": "D"}


def leggi_prove(file, colonna_tempo):
    """Legge i risultati di QPU o SA e fa la media delle ripetizioni: una riga per istanza."""
    if not os.path.exists(file):
        return None
    df = pd.read_csv(file)
    df["valide_%"] = 100 * df["validi"] / df["letture"]
    df["ottime_%"] = 100 * df["ottimi"] / df["letture"]
    # distanza dall'ottimo; resta vuota se la prova non ha trovato soluzioni valide
    df["gap_%"] = 100 * (df["migliore"] - df["ottimo"]) / df["ottimo"].abs()
    df["prove_con_valide_%"] = 100.0 * df["migliore"].notna()
    df["tempo_s"] = df[colonna_tempo]
    misure = ["valide_%", "ottime_%", "gap_%", "prove_con_valide_%", "tempo_s"]
    return df.groupby(["blocco", "id"])[misure].mean().reset_index()


def per_blocco(df, misura):
    """Media e deviazione standard sulle 4 istanze di ogni blocco."""
    return df.groupby("blocco")[misura].agg(["mean", "std"])


def linea(ax, df, misura, nome, spostamento=0.0):
    """Disegna una linea con le barre di errore (deviazione standard)."""
    s = per_blocco(df, misura).dropna(subset=["mean"])
    # la barra verso il basso non scende sotto zero
    basso = s["std"].fillna(0).clip(upper=s["mean"])
    if ax.get_yscale() == "log":
        basso = basso.clip(upper=0.9 * s["mean"])
    ax.errorbar(s.index + spostamento, s["mean"], yerr=[basso, s["std"].fillna(0)],
                label=nome, color=COLORI[nome], marker=SEGNI[nome],
                markersize=6, linewidth=2, elinewidth=1, capsize=3)


if __name__ == "__main__":
    os.makedirs("figure", exist_ok=True)
    cpsat = pd.read_csv("results/classico_tempi.csv")
    embedding = pd.read_csv("results/embedding.csv")
    metodi = {
        "QPU": leggi_prove("results/produzione_qpu.csv", "qpu_access_s"),
        "SA": leggi_prove("results/sa_finale.csv", "tempo_s"),
    }
    metodi = {nome: df for nome, df in metodi.items() if df is not None}
    if "QPU" not in metodi:
        print("ATTENZIONE: manca results/produzione_qpu.csv, per ora niente QPU\n")

    # ---------- tabella ----------
    dim = embedding.groupby("blocco")
    tabella = pd.DataFrame({
        "test": dim["var_test"].mean(),
        "slack": dim["var_slack"].mean(),
        "variabili": dim["var_logiche"].mean(),
        "qubit": dim["qubit_fisici"].mean(),
        "catena_media": dim["catena_media"].mean(),
        "catena_max": dim["catena_max"].max(),
        "embedding_s": dim["tempo_medio_s"].mean(),
    })
    for nome, df in metodi.items():
        for misura in ["valide_%", "ottime_%", "gap_%", "prove_con_valide_%", "tempo_s"]:
            s = per_blocco(df, misura)
            tabella[f"{nome} {misura}"] = s["mean"]
            tabella[f"{nome} {misura} std"] = s["std"]
    s = per_blocco(cpsat, "tempo_medio_s")
    tabella["CP-SAT tempo_s"] = s["mean"]
    tabella["CP-SAT tempo_s std"] = s["std"]
    tabella = tabella.round(4)
    tabella.to_csv("results/tabella_blocchi.csv")
    print(tabella.T.to_string())

    # ---------- grafici ----------
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e4e3df",
                         "axes.axisbelow": True})
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(10, 3.3))
    c.set_yscale("log")
    for k, (nome, df) in enumerate(metodi.items()):
        linea(a, df, "valide_%", nome, 0.08 * k)
        linea(b, df, "gap_%", nome, 0.08 * k)
        linea(c, df, "tempo_s", nome, 0.08 * k)
    linea(c, cpsat, "tempo_medio_s", "CP-SAT")
    linea(c, embedding, "tempo_medio_s", "Embedding")

    a.set_title("Letture valide (%)", loc="left")
    b.set_title("Distanza dall'ottimo (%)", loc="left")
    c.set_title("Tempo (s, scala logaritmica)", loc="left")
    a.set_ylim(bottom=0)
    b.set_ylim(bottom=0)
    for ax in (a, b, c):
        ax.set_xticks([1, 2, 3, 4, 5], ["1\n18", "2\n24", "3\n30", "4\n36", "5\n42"])
        ax.set_xlabel("Blocco / numero di test")

    segni, nomi = c.get_legend_handles_labels()
    fig.legend(segni, nomi, loc="upper center", ncol=len(nomi), frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig("figure/confronto.png", dpi=200)
    fig.savefig("figure/confronto.pdf")
    print("\nSalvati: results/tabella_blocchi.csv, figure/confronto.png, figure/confronto.pdf")
