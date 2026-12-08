"""Caricamento delle istanze del progetto P05 (minimizzazione di una test suite).

Uso da riga di comando:
    python src/load.py data/p05.json
"""
import json
import sys
from dataclasses import dataclass


@dataclass
class Instance:
    id: str              # es. "P05-00"
    blocco: int          # 1..5
    n: int               # numero di test
    nu: int              # numero di rami
    cov: list            # cov[i]   = insieme dei rami coperti dal test i
    crit: set            # insieme dei rami critici
    k: list              # k[j]     = copertura minima del ramo j (1 o 2)
    smoke: list          # smoke[h] = lista degli smoke test del modulo h
    tau: list            # tau[i]   = durata del test i
    T_max: int           # durata massima complessiva
    d: list              # d[i]     = efficacia del test i
    o: dict              # o[(i,j)] = rami in comune tra i test i e j (solo i<j, solo >0)
    rho: float           # peso della ridondanza
    tests_of: list       # tests_of[j] = lista dei test che coprono il ramo j, cioè T(b_j)


def load_instances(path):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    instances = []
    for r in raw["istanze"]:
        n, nu = r["n"], r["nu"]
        cov = [set(c) for c in r["Cov"]]
        tests_of = [[i for i in range(n) if j in cov[i]] for j in range(nu)]
        o = {(i, j): v for i, j, v in r["o"]}

        inst = Instance(
            id=r["id"], blocco=r["blocco"], n=n, nu=nu, cov=cov,
            crit=set(r["B_c"]), k=r["k"], smoke=r["S"], tau=r["tau"],
            T_max=r["T_max"], d=r["d"], o=o, rho=r["rho"], tests_of=tests_of,
        )
        _sanity_check(inst)
        instances.append(inst)
    return instances


def _sanity_check(inst):
    """Controlla che i dati del file siano coerenti tra loro."""
    assert len(inst.cov) == inst.n and len(inst.tau) == inst.n and len(inst.d) == inst.n
    assert len(inst.k) == inst.nu
    for j in range(inst.nu):
        assert inst.k[j] == (2 if j in inst.crit else 1), f"{inst.id}: k[{j}] incoerente"
        assert len(inst.tests_of[j]) >= inst.k[j], f"{inst.id}: ramo {j} non copribile"
    # o_ij deve essere proprio |Cov(t_i) ∩ Cov(t_j)|
    for i in range(inst.n):
        for j in range(i + 1, inst.n):
            assert inst.o.get((i, j), 0) == len(inst.cov[i] & inst.cov[j]), \
                f"{inst.id}: o[{i},{j}] incoerente"
    # gli smoke test di moduli diversi sono disgiunti
    all_smoke = [t for S in inst.smoke for t in S]
    assert len(all_smoke) == len(set(all_smoke)), f"{inst.id}: smoke test ripetuti"


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/p05.json"
    insts = load_instances(path)
    print(f"Caricate {len(insts)} istanze, tutti i controlli superati.\n")
    print(f"{'id':8} {'blocco':>6} {'test':>5} {'rami':>5} {'critici':>8} {'moduli':>7} {'T_max':>6}")
    for I in insts:
        print(f"{I.id:8} {I.blocco:6d} {I.n:5d} {I.nu:5d} {len(I.crit):8d} {len(I.smoke):7d} {I.T_max:6d}")
