import dimod

# Costruzione della funzione obiettivo
def build_objective(I):
    """BQM con la sola funzione obiettivo: -Σ d_i x_i + ρ Σ o_ij x_i x_j."""
    bqm = dimod.BinaryQuadraticModel("BINARY") # variabili 0/1

    # Termini lineari: -d_i x_i
    for i in range(I.n):
        bqm.add_linear(i, -I.d[i])

    # Termini quadratici: ρ o_ij x_i x_j
    for (i,j), o_ij in I.o.items():
        bqm.add_quadratic(i, j, I.rho * o_ij)

    return bqm

def add_smoke_constraints(bqm, I, P):
    """Per ogni modulo h: Σ x_i (i in S_h) = 1, come multa P·(Σ x_i − 1)²."""
    for smoke_tests in I.smoke:
        bqm.add_linear_equality_constraint(
            [(i,1) for i in smoke_tests], # i termini a sinistra: 1·x_i per ogni smoke test
            lagrange_multiplier = P, # la multa P
            constant = -1, # il -1 dentro le parentesi
        )
    return bqm