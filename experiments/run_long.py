"""Experimento adicional de largo plazo: QA194,
1.000 iteraciones, 10 semillas, los 3 algoritmos (ER con p=0.5).

Salida: results/resultados_largo.csv (mismo formato que el maestro).

Uso:  python experiments/run_long.py
"""

import csv
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from instances import load_matrix, validate_route  # noqa: E402
from algorithms import run_algorithm  # noqa: E402

CSV_PATH = os.path.join("results", "resultados_largo.csv")
FIELDNAMES = ["instancia", "algoritmo", "semilla", "p_erdos", "iteracion",
              "mejor_fitness", "fitness_promedio", "tiempo_acum"]
GENERATIONS = 1000
SEEDS = list(range(10))
INSTANCE = "qa194"


def load_done(path):
    done = set()
    if not os.path.exists(path):
        return done
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if int(row["iteracion"]) == GENERATIONS:
                done.add((row["algoritmo"], row["p_erdos"], int(row["semilla"])))
    return done


def main():
    os.makedirs("results", exist_ok=True)
    matrix, n = load_matrix(
        os.path.join("data", "processed", f"matriz_{INSTANCE}.npy"))

    configs = [(algo, "0.5" if algo == "erdos_renyi" else "", seed)
               for algo in ["tradicional", "watts_strogatz", "erdos_renyi"]
               for seed in SEEDS]
    done = load_done(CSV_PATH)
    pending = [c for c in configs if c not in done]
    print(f"Largo plazo: {len(pending)} corridas pendientes de {len(configs)}")

    new_file = not os.path.exists(CSV_PATH)
    t_start = time.time()
    with open(CSV_PATH, "a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDNAMES)
        if new_file:
            writer.writeheader()
        for i, (algo, p_str, seed) in enumerate(pending, 1):
            kwargs = {"p": float(p_str)} if p_str else {}
            res = run_algorithm(algo, matrix, seed=seed,
                                generations=GENERATIONS, **kwargs)
            validate_route(res["best_route"], n)
            for row in res["log"]:
                writer.writerow({
                    "instancia": INSTANCE, "algoritmo": algo, "semilla": seed,
                    "p_erdos": p_str, "iteracion": row["iteracion"],
                    "mejor_fitness": row["mejor_fitness"],
                    "fitness_promedio": round(row["fitness_promedio"], 2),
                    "tiempo_acum": round(row["tiempo_acum"], 4),
                })
            fh.flush()
            print(f"[{i}/{len(pending)}] {algo} s{seed}: "
                  f"mejor={res['best_fitness']:.0f} t={res['total_time']:.1f}s",
                  flush=True)
    print(f"Terminado en {(time.time() - t_start)/60:.1f} min")


if __name__ == "__main__":
    main()
