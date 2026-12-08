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