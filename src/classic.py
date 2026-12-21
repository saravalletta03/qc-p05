import time
from ortools.sat.python import cp_model

def solve_exact(I, time_limit=60):
    """Risolve l'istanza I in modo esatto con OR-Tools CP-SAT.
    Restituisce: (test scelti, valore dell'obiettivo, ottimo garantito sì/no, tempo in secondi).
    """

    model = cp_model.CpModel()

    # una variabile 0/1 per ogni test
    x = [model.new_bool_var(f"x{i}") for i in range(I.n)]

    # y[i, j] = 1 se i test i e j sono entrambi scelti (sostituisce x_i * x_j)
    y = {}
    for (i,j) in I.o:
        y[i,j] = model.new_bool_var(f"y{i}_{j}")
        model.add(y[i,j] >= x[i] + x[j] - 1)

    # copertura: ogni ramo deve essere coperto almeno k volte
    for j, tests in enumerate(I.tests_of):
        model.add(sum(x[i] for i in tests) >= I.k[j])

    # smoke test: esattamente uno per modulo
    for smoke_tests in I.smoke:
        model.add(sum(x[i] for i in smoke_tests) == 1)

    # durata: al massimo T_max
    model.add(sum(I.tau[i] * x[i] for i in range(I.n)) <= I.T_max)

    # obiettivo: -premio + rho * doppioni
    premio = sum(I.d[i] * x[i] for i in range(I.n))
    doppioni = sum(o_ij * y[i, j] for (i, j), o_ij in I.o.items())
    model.minimize(-premio + I.rho * doppioni)

    # risoluzione
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit   # limite di sicurezza
    t0 = time.perf_counter()
    status = solver.solve(model)
    tempo = time.perf_counter() - t0

    scelti = {i for i in range(I.n) if solver.value(x[i]) == 1} 
    ottimo = status == cp_model.OPTIMAL
    return scelti, solver.objective_value, ottimo, tempo

if __name__ == "__main__":
    import csv
    import sys
    from load import load_instances
    from check import check

    path = sys.argv[1] if len(sys.argv) > 1 else "data/p05.json"
    risultati = []

    for I in load_instances(path):
        scelti, valore, ottimo, tempo = solve_exact(I)
        ammissibile, obiettivo, _ = check(I, scelti)    # verifica incrociata
        risultati.append({
            "id": I.id,
            "blocco": I.blocco,
            "n_test": I.n,
            "ottimo": obiettivo,
            "ottimo_garantito": ottimo,
            "ammissibile": ammissibile,
            "n_scelti": len(scelti),
            "tempo_s": round(tempo, 4),
            "scelti": " ".join(str(i) for i in sorted(scelti)),
        })
        print(f"{I.id}  ottimo={obiettivo:4d}  garantito={ottimo}  tempo={tempo:.3f}s")

    with open("results/classico.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=risultati[0].keys())
        writer.writeheader()
        writer.writerows(risultati)
    print("\nSalvato in results/classico.csv")