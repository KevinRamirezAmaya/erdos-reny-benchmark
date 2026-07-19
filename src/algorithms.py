"""Implementación unificada de los tres algoritmos evolutivos del paper
de Bucheli, Solarte & Ordoñez (2024), adaptados para consumir matrices de
distancias TSPLIB (.npy) en lugar de ciudades aleatorias.

Los tres modelos comparten exactamente la misma función de fitness
(lookup sobre la matriz, con tramo de cierre), el mismo operador de cruce
(order-based crossover) y la misma mutación (swap por posición); solo
difieren en la estrategia de selección/recombinación:

  - traditional : GA generacional clásico (elitismo + ruleta).
  - ws          : población sobre red Watts–Strogatz; cruce con el mejor
                  vecino, reemplazo solo si mejora, rewiring dinámico.
  - er          : idéntico a ws pero la red inicial es Erdős–Rényi(n, p).

Es un port fiel de los notebooks EnvNorm2023, SwBest2023 y ErdosBest2023
(ver audit/A2_auditoria_codigo_base.md para las decisiones de fidelidad),
con dos optimizaciones semánticamente neutras:
  - el fitness de cada individuo se cachea y solo se recalcula cuando el
    individuo cambia (el original lo recalculaba en cada comparación);
  - la pertenencia en el cruce usa un set (el original hacía `not in`
    sobre una lista, O(N^2)).
"""

import random
import time

import numpy as np
import networkx as nx


# ---------------------------------------------------------------------------
# Operadores compartidos por los tres modelos
# ---------------------------------------------------------------------------

def route_length(route, matrix):
    """Distancia total de la ruta, INCLUYENDO el tramo de cierre
    (última ciudad -> primera). Lookup O(1) por tramo sobre la matriz."""
    arr = np.asarray(route)
    return float(matrix[arr, np.roll(arr, -1)].sum())


def breed(parent1, parent2, rng):
    """Order-based crossover, port fiel de `breed` del notebook original."""
    n = len(parent1)
    gene_a = int(rng.random() * n)
    gene_b = int(rng.random() * n)
    start, end = min(gene_a, gene_b), max(gene_a, gene_b)
    child_p1 = parent1[start:end]
    taken = set(child_p1)
    child_p2 = [item for item in parent2 if item not in taken]
    return child_p1 + child_p2


def mutate(individual, mutation_rate, rng):
    """Mutación por intercambio (swap), port fiel de `mutate` original.
    Modifica el individuo en el lugar y lo devuelve."""
    n = len(individual)
    for swapped in range(n):
        if rng.random() < mutation_rate:
            swap_with = int(rng.random() * n)
            individual[swapped], individual[swap_with] = (
                individual[swap_with], individual[swapped])
    return individual


def initial_population(pop_size, n_cities, rng):
    return [rng.sample(range(n_cities), n_cities) for _ in range(pop_size)]


def _log_row(log, iteration, fits, elapsed):
    log.append({
        "iteracion": iteration,
        "mejor_fitness": float(np.min(fits)),
        "fitness_promedio": float(np.mean(fits)),
        "tiempo_acum": elapsed,
    })


# ---------------------------------------------------------------------------
# Modelo 1: algoritmo evolutivo tradicional (EnvNorm2023)
# ---------------------------------------------------------------------------

def _roulette_selection(lengths, elite_size, rng):
    """Elitismo + ruleta por fitness acumulado, port de `selection`.
    `lengths` son distancias; el fitness original es 1/distancia."""
    order = np.argsort(lengths)  # mejor (menor distancia) primero
    fitness_sorted = 1.0 / lengths[order]
    cum_perc = 100.0 * np.cumsum(fitness_sorted) / fitness_sorted.sum()

    selected = [int(order[i]) for i in range(elite_size)]
    for _ in range(len(lengths) - elite_size):
        pick = 100.0 * rng.random()
        idx = int(np.searchsorted(cum_perc, pick))
        idx = min(idx, len(lengths) - 1)
        selected.append(int(order[idx]))
    return selected


def run_traditional(matrix, pop_size=100, elite_size=20, mutation_rate=0.1,
                    generations=100, seed=0):
    rng = random.Random(seed)
    n_cities = matrix.shape[0]
    pop = initial_population(pop_size, n_cities, rng)

    log = []
    t0 = time.perf_counter()
    lengths = np.array([route_length(ind, matrix) for ind in pop])
    _log_row(log, 0, lengths, time.perf_counter() - t0)

    for gen in range(1, generations + 1):
        selected = _roulette_selection(lengths, elite_size, rng)
        matingpool = [pop[i] for i in selected]

        pool = rng.sample(matingpool, len(matingpool))
        children = [list(matingpool[i]) for i in range(elite_size)]
        for i in range(pop_size - elite_size):
            children.append(breed(pool[i], pool[pop_size - i - 1], rng))

        pop = [mutate(child, mutation_rate, rng) for child in children]
        lengths = np.array([route_length(ind, matrix) for ind in pop])
        _log_row(log, gen, lengths, time.perf_counter() - t0)

    best_idx = int(np.argmin(lengths))
    return {
        "log": log,
        "best_route": list(pop[best_idx]),
        "best_fitness": float(lengths[best_idx]),
        "total_time": time.perf_counter() - t0,
    }


# ---------------------------------------------------------------------------
# Modelos 2 y 3: evolutivo guiado por red (SwBest2023 / ErdosBest2023)
# ---------------------------------------------------------------------------

def run_network(matrix, network="er", p=0.5, k=3, rewiring=0.3,
                pop_size=100, mutation_rate=0.1, generations=100, seed=0):
    """`network`: "er" (Erdős–Rényi(n, p)) o "ws" (Watts–Strogatz(n, k, rewiring))."""
    rng = random.Random(seed)
    n_cities = matrix.shape[0]

    if network == "er":
        G = nx.erdos_renyi_graph(pop_size, p, seed=seed)
    elif network == "ws":
        G = nx.watts_strogatz_graph(pop_size, k, rewiring, seed=seed)
    else:
        raise ValueError(f"Red desconocida: {network!r}")

    pop = initial_population(pop_size, n_cities, rng)

    log = []
    t0 = time.perf_counter()
    fits = np.array([route_length(ind, matrix) for ind in pop])
    _log_row(log, 0, fits, time.perf_counter() - t0)

    for gen in range(1, generations + 1):
        for j in range(pop_size):
            neighbors = list(G[j])
            if not neighbors:
                continue
            # Mejor vecino (menor distancia), comparación estricta como el original
            best_nb = neighbors[0]
            best_nb_fit = fits[neighbors[0]]
            for nb in neighbors[1:]:
                if fits[nb] < best_nb_fit:
                    best_nb_fit = fits[nb]
                    best_nb = nb

            child = breed(pop[j], pop[best_nb], rng)
            child = mutate(child, mutation_rate, rng)
            child_fit = route_length(child, matrix)

            # Reemplazo elitista: el hijo sustituye a j solo si mejora
            if child_fit < fits[j]:
                pop[j] = child
                fits[j] = child_fit
                G.add_edge(j, best_nb)  # no-op (la arista existe); fiel al original

        # Fase de rewiring dinámico (fiel al original, con pop_size en vez
        # del 100 quemado del notebook)
        for j in range(pop_size):
            for nb in list(G.adj[j]):
                if rng.random() < rewiring:
                    random_index = int(rng.random() * pop_size)
                    G.remove_edge(j, nb)
                    G.add_edge(j, random_index)

        _log_row(log, gen, fits, time.perf_counter() - t0)

    best_idx = int(np.argmin(fits))
    return {
        "log": log,
        "best_route": list(pop[best_idx]),
        "best_fitness": float(fits[best_idx]),
        "total_time": time.perf_counter() - t0,
    }


# ---------------------------------------------------------------------------
# Punto de entrada unificado
# ---------------------------------------------------------------------------

def run_algorithm(algorithm, matrix, seed, p=0.5, pop_size=100,
                  mutation_rate=0.1, generations=100, elite_size=20,
                  k=3, rewiring=0.3):
    """algorithm: "tradicional" | "watts_strogatz" | "erdos_renyi"."""
    if algorithm == "tradicional":
        return run_traditional(matrix, pop_size=pop_size,
                               elite_size=elite_size,
                               mutation_rate=mutation_rate,
                               generations=generations, seed=seed)
    if algorithm == "watts_strogatz":
        return run_network(matrix, network="ws", k=k, rewiring=rewiring,
                           pop_size=pop_size, mutation_rate=mutation_rate,
                           generations=generations, seed=seed)
    if algorithm == "erdos_renyi":
        return run_network(matrix, network="er", p=p, rewiring=rewiring,
                           pop_size=pop_size, mutation_rate=mutation_rate,
                           generations=generations, seed=seed)
    raise ValueError(f"Algoritmo desconocido: {algorithm!r}")
