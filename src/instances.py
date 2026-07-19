"""Carga y validación de instancias TSP.

Dos modos de operación:
  - "benchmark": carga una matriz de distancias precalculada (.npy) generada
    por el parser del Informe 1 a partir de un archivo TSPLIB.
  - "aleatorio": replica el comportamiento del código original del paper
    (ciudades con coordenadas enteras aleatorias en [0, 200)), pero
    materializado como matriz de distancias para usar el mismo pipeline.
"""

import numpy as np


def load_matrix(path):
    """Carga una matriz de distancias .npy y devuelve (matriz, N).

    Valida que la matriz sea cuadrada, simétrica y con diagonal cero;
    aborta con un mensaje claro si no lo es (protección contra errores
    silenciosos del parser).
    """
    matrix = np.load(path)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError(
            f"La matriz de {path} no es cuadrada: forma {matrix.shape}")
    if not np.array_equal(matrix, matrix.T):
        raise ValueError(f"La matriz de {path} no es simétrica")
    if np.any(np.diag(matrix) != 0):
        raise ValueError(f"La matriz de {path} no tiene diagonal cero")
    if matrix.shape[0] > 1 and np.all(matrix == 0):
        raise ValueError(f"La matriz de {path} es toda ceros")
    return matrix, matrix.shape[0]


def random_matrix(n_cities, rng):
    """Modo 'aleatorio': ciudades como en el código original del paper
    (coordenadas enteras uniformes en [0, 200)), devueltas como matriz
    de distancias euclidianas continuas (sin redondear, fiel al original).
    """
    coords = rng.integers(0, 200, size=(n_cities, 2)).astype(float)
    diff = coords[:, None, :] - coords[None, :, :]
    matrix = np.sqrt((diff ** 2).sum(axis=2))
    return matrix, n_cities


def read_tsp_coords(path):
    """Lee las coordenadas de un archivo TSPLIB (NODE_COORD_SECTION).

    La ciudad TSPLIB i+1 queda en el índice i (convención del parser
    del Informe 1).
    """
    xs, ys = [], []
    reading = False
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            if line == "EOF":
                break
            if line == "NODE_COORD_SECTION":
                reading = True
                continue
            if reading:
                parts = line.split()
                if len(parts) >= 3:
                    xs.append(float(parts[1]))
                    ys.append(float(parts[2]))
    return np.array(xs), np.array(ys)


def validate_route(route, n_cities):
    """Valida que una ruta sea una permutación de 0..N-1."""
    route = list(route)
    if len(route) != n_cities:
        raise ValueError(
            f"Ruta inválida: {len(route)} elementos, se esperaban {n_cities}")
    if sorted(route) != list(range(n_cities)):
        raise ValueError("Ruta inválida: no es una permutación de 0..N-1")
    return True
