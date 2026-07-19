"""Smoke tests con WI29 (y DJ38), parámetros del paper,
1 sola semilla. Verifica:

1. Convergencia: curva de mejor fitness monótonamente no creciente en los
   modelos de red (reemplazo "solo si mejora"); en el tradicional se reporta
   si empeora (esperado: muta también a los elites, ver auditoría).
2. Orden de magnitud frente al óptimo conocido (27603 para WI29).
3. Sanidad de la ruta: permutación válida (chequeo automático).
4. Comparación visual: mejor ruta dibujada sobre las coordenadas reales.
5. Tiempo por corrida y estimación del presupuesto del experimento completo.

Uso:  python experiments/smoke_test.py
"""

import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from instances import load_matrix, read_tsp_coords, validate_route  # noqa: E402
from algorithms import run_algorithm  # noqa: E402

OPTIMA = {"wi29": 27603, "dj38": 6656}
ALGOS = ["tradicional", "watts_strogatz", "erdos_renyi"]
COLORS = {"tradicional": "tab:blue", "watts_strogatz": "gold",
          "erdos_renyi": "tab:red"}
SEED = 42


def smoke(instance):
    matrix, n = load_matrix(
        os.path.join("data", "processed", f"matriz_{instance}.npy"))
    optimum = OPTIMA[instance]
    xs, ys = read_tsp_coords(os.path.join("data", "raw", f"{instance}.tsp"))

    print(f"\n===== {instance.upper()} (N={n}, óptimo={optimum}) =====")
    results = {}
    for algo in ALGOS:
        res = run_algorithm(algo, matrix, seed=SEED)
        results[algo] = res
        best_curve = [row["mejor_fitness"] for row in res["log"]]

        # 1. Convergencia
        increases = sum(1 for a, b in zip(best_curve, best_curve[1:]) if b > a)
        if algo == "tradicional":
            mono = f"{increases} subidas (esperado>0: muta elites)"
        else:
            assert increases == 0, f"{algo}: la curva subió {increases} veces (bug de reemplazo)"
            mono = "monótona no creciente [OK]"

        # 3. Sanidad de ruta
        validate_route(res["best_route"], n)

        # 2. Orden de magnitud
        gap = 100.0 * (res["best_fitness"] - optimum) / optimum
        assert optimum * 0.9 < res["best_fitness"] < optimum * 20, \
            f"{algo}: fitness {res['best_fitness']} fuera de orden de magnitud"

        print(f"  {algo:15s} mejor={res['best_fitness']:>9.0f}  gap={gap:6.1f}%  "
              f"t={res['total_time']:6.2f}s  ruta válida [OK]  convergencia: {mono}")

    # 4. Comparación visual: curvas + mejor tour ER sobre el mapa
    os.makedirs("figures", exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for algo in ALGOS:
        curve = [row["mejor_fitness"] for row in results[algo]["log"]]
        axes[0].plot(curve, label=algo, color=COLORS[algo])
    axes[0].axhline(optimum, ls="--", c="gray", label=f"óptimo ({optimum})")
    axes[0].set_xlabel("Iteración")
    axes[0].set_ylabel("Mejor fitness (distancia del tour)")
    axes[0].set_title(f"Smoke test {instance}: convergencia (semilla {SEED})")
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    route = results["erdos_renyi"]["best_route"]
    tour_x = [xs[i] for i in route] + [xs[route[0]]]
    tour_y = [ys[i] for i in route] + [ys[route[0]]]
    axes[1].plot(tour_y, tour_x, "-o", ms=3, lw=0.8, c="tab:red")
    axes[1].set_xlabel("Longitud (coordenada TSPLIB y)")
    axes[1].set_ylabel("Latitud (coordenada TSPLIB x)")
    axes[1].set_title(
        f"Mejor tour ER ({results['erdos_renyi']['best_fitness']:.0f}) "
        f"vs óptimo {optimum}")
    axes[1].grid(alpha=0.3)
    fig.tight_layout()
    out = os.path.join("figures", f"smoke_{instance}.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"  Figura guardada: {out}")
    return results


if __name__ == "__main__":
    res_wi = smoke("wi29")
    res_dj = smoke("dj38")

    # 5. Presupuesto de cómputo del experimento completo (escala con N por el fitness O(N))
    t_wi = np.mean([res_wi[a]["total_time"] for a in ALGOS])
    print(f"\nTiempo promedio por corrida WI29: {t_wi:.2f}s")
    print("Estimación gruesa del experimento completo (tiempo proporcional a N, 1050 corridas):")
    for inst, n in [("wi29", 29), ("dj38", 38), ("qa194", 194),
                    ("uy734", 734), ("zi929", 929)]:
        runs = 2 * 30 + 5 * 30  # 2 algos + 5 valores de p del barrido ER
        est = t_wi * (n / 29) * runs
        print(f"  {inst}: ~{runs} corridas x ~{t_wi * n / 29:5.1f}s = "
              f"~{est / 60:6.1f} min")
