def check(I, scelti):
    """Controlla una selezione di test.
    scelti: insieme dei test selezionati, es. {0, 4, 14}.
    Restituisce: (ammissibile sì/no, valore dell'obiettivo, lista delle regole violate).
    """

    # x[i] = 1 se il test i è scelto, 0 altrimenti
    x = [1 if i in scelti else 0 for i in range(I.n)]
    violazioni = []

    # copertura: ogni ramo deve essere coperto almeno k volte
    for j,tests in enumerate(I.tests_of):
        coperto = sum(x[i] for i in tests)
        if coperto < I.k[j]:
            violazioni.append(f"ramo {j}: coperto {coperto} volte, ne servono {I.k[j]}")

    # smoke test: esattamente uno per modulo
    for h, smoke_tests in enumerate(I.smoke):
        n_smoke = sum(x[i] for i in smoke_tests)
        if n_smoke != 1:
            violazioni.append(f"modulo {h}: {n_smoke} smoke test scelti, ne serve 1")

    # durata: al massimo T_max
    durata = sum(I.tau[i] * x[i] for i in range(I.n))
    if durata > I.T_max:
        violazioni.append(f"durata {durata}, supera T_max = {I.T_max}")

    # funzione obiettivo: -premio + rho * doppioni
    premio = sum(I.d[i] * x[i] for i in range(I.n))
    doppioni = sum(o_ij * x[i] * x[j] for (i,j), o_ij in I.o.items())
    obiettivo = -premio + I.rho * doppioni

    ammissibile = len(violazioni) == 0
    return ammissibile, obiettivo, violazioni

def test_scelti(sample, I):
    """Da una risposta (QPU o SA) tiene solo i test scelti, ignorando le slack."""
    return {i for i in range(I.n) if sample[i] == 1}

def riassunto(I, sampleset, ottimo):
    """Conta su tutte le letture: quante valide, voto migliore, quante ottime.
    Tiene conto delle risposte ripetute (num_occurrences) della QPU.
    """
    validi = 0
    ottimi = 0
    voti = []
    for s, volte in zip(sampleset.samples(), sampleset.record.num_occurrences):
        amm, obj, viol = check(I, test_scelti(s, I))
        if amm:
            validi += volte
            voti.append(obj)
            if obj == ottimo:
                ottimi += volte
    migliore = min(voti) if voti else None
    return validi, migliore, ottimi