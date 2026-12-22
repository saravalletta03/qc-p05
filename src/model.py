import dimod

# Costruzione della funzione obiettivo
def build_objective(I):
    """Crea il BQM con la funzione obiettivo: premia i test efficaci e penalizza le coppie di test che coprono gli stessi rami"""
    bqm = dimod.BinaryQuadraticModel("BINARY") # variabili 0/1

    # Termini lineari: -d_i x_i
    for i in range(I.n):
        bqm.add_linear(i, -I.d[i])

    # Termini quadratici: rho o_ij x_i x_j
    for (i,j), o_ij in I.o.items():
        bqm.add_quadratic(i, j, I.rho * o_ij)

    return bqm

def add_smoke_constraints(bqm, I, P):
    """Aggiunge una multa P se in un modulo non viene scelto esattamente uno smoke test"""
    for smoke_tests in I.smoke:
        bqm.add_linear_equality_constraint(
            [(i,1) for i in smoke_tests], # i termini a sinistra: 1 * x_i per ogni smoke test
            lagrange_multiplier = P, # multa P
            constant = -1, # il -1 dentro le parentesi
        )
    return bqm

def add_coverage_constraints(bqm, I, P):
    """Aggiunge una multa P se un ramo normale è coperto da meno di 1 test e un ramo critico è coperto da meno di 2 test"""
    for j, tests in enumerate(I.tests_of):
        bqm.add_linear_inequality_constraint(
            [(i,1) for i in tests], # 1 * x_i per ogni test che copre il ramo j
            lagrange_multiplier = P, # multa P
            label = f"cov{j}", # etichetta diversa per ogni slack
            lb = I.k[j], # lower bound
            ub = len(tests), # upper bound
        )
    return bqm

def add_duration_constraint(bqm, I, P):
    """Aggiunge una multa P se la durata totale dei test scelti superano la durata massima prevista"""
    bqm.add_linear_inequality_constraint(
        [(i,I.tau[i]) for i in range(I.n)], # durata totale: tau_i * x_i per ogni test
        lagrange_multiplier = P, # multa P
        label = "durata",
        ub = I.T_max, # la durata massima è T_max
    )
    return bqm

def build_bqm(I, P_smoke, P_cov, P_dur):
    """Costruisce il BQM completo: obiettivo + le tre multe."""
    bqm = build_objective(I)
    add_smoke_constraints(bqm, I, P_smoke)
    add_coverage_constraints(bqm, I, P_cov)
    add_duration_constraint(bqm, I, P_dur)
    return bqm