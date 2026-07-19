"""Pruebas de corrección de la integración:

1. Los tres algoritmos corren de principio a fin con una instancia .npy real.
2. Reproducibilidad: dos corridas con la misma semilla dan el mismo mejor
   fitness final; una semilla distinta da (casi seguro) otro resultado.
3. Corrección del fitness: la ruta trivial 0,1,...,N-1 coincide con el
   cálculo manual sobre la matriz, incluyendo el tramo de cierre.
4. Validación de matriz: matrices corruptas son rechazadas.
5. Toda ruta devuelta es una permutación válida.

Uso:  python src/test_correctness.py
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from instances import load_matrix, validate_route  # noqa: E402
from algorithms import route_length, run_algorithm  # noqa: E402

MATRIX_PATH = os.path.join("data", "processed", "matriz_wi29.npy")
ALGOS = [("tradicional", {}), ("watts_strogatz", {}), ("erdos_renyi", {"p": 0.5})]


def test_matrix_validation():
    m, n = load_matrix(MATRIX_PATH)
    assert n == 29, f"wi29 debe tener 29 ciudades, tiene {n}"

    for bad, desc in [
        (np.ones((3, 4)), "no cuadrada"),
        (np.array([[0, 1], [2, 0]]), "no simétrica"),
        (np.array([[1, 2], [2, 1]]), "diagonal no cero"),
    ]:
        path = os.path.join("data", "processed", "_bad_test.npy")
        np.save(path, bad)
        try:
            load_matrix(path)
            raise AssertionError(f"Matriz {desc} no fue rechazada")
        except ValueError:
            pass
        finally:
            os.remove(path)
    print("[OK] validación de matrices (cuadrada, simétrica, diagonal cero)")


def test_fitness_trivial_route():
    m, n = load_matrix(MATRIX_PATH)
    trivial = list(range(n))
    manual = sum(m[i][i + 1] for i in range(n - 1)) + m[n - 1][0]
    computed = route_length(trivial, m)
    assert computed == manual, f"fitness {computed} != cálculo manual {manual}"
    print(f"[OK] fitness ruta trivial 0..N-1 = {computed} "
          f"(coincide con suma manual, incluye tramo de cierre)")


def test_end_to_end_and_reproducibility():
    m, n = load_matrix(MATRIX_PATH)
    for algo, kw in ALGOS:
        r1 = run_algorithm(algo, m, seed=42, **kw)
        r2 = run_algorithm(algo, m, seed=42, **kw)
        r3 = run_algorithm(algo, m, seed=43, **kw)
        assert r1["best_fitness"] == r2["best_fitness"], \
            f"{algo}: misma semilla produjo distinto fitness"
        assert r1["best_route"] == r2["best_route"], \
            f"{algo}: misma semilla produjo distinta ruta"
        validate_route(r1["best_route"], n)
        assert len(r1["log"]) == 101  # iteración 0 + 100 generaciones
        diff = "distinto" if r3["best_fitness"] != r1["best_fitness"] else "igual"
        print(f"[OK] {algo}: corre fin a fin, reproducible con semilla fija "
              f"(mejor={r1['best_fitness']:.0f}; semilla distinta -> {diff})")


if __name__ == "__main__":
    test_matrix_validation()
    test_fitness_trivial_route()
    test_end_to_end_and_reproducibility()
    print("\nTodas las pruebas de corrección pasaron.")
