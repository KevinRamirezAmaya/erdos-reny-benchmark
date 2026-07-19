"""Script de ejecución por lotes del experimento completo.

Malla experimental:
  - Instancias: wi29, dj38, qa194, uy734, zi929
  - Algoritmos: tradicional, watts_strogatz, erdos_renyi
  - p (solo ER): 0.1, 0.3, 0.5, 0.7, 0.9
  - Semillas: 0..29 (30 repeticiones)
  - Población 100, mutación 0.1, 100 iteraciones (parámetros del paper)

Características:
  - CSV maestro en modo append: una fila por iteración con columnas
    instancia, algoritmo, semilla, p_erdos, iteracion, mejor_fitness,
    fitness_promedio, tiempo_acum (una caída no destruye lo hecho).
  - Checkpoint: al inicio lee el CSV maestro y salta configuraciones ya
    completadas (clave instancia+algoritmo+p+semilla).
  - Guarda la mejor ruta de cada corrida en results/rutas/ tras validar
    que es una permutación.
  - Imprime progreso (configuración i de M, tiempo transcurrido).

Uso:  python experiments/run_all.py [--instances wi29,dj38,...]
"""

import argparse
import csv
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from instances import load_matrix, validate_route  # noqa: E402
from algorithms import run_algorithm  # noqa: E402

INSTANCES = ["wi29", "dj38", "qa194", "uy734", "zi929"]
P_VALUES = [0.1, 0.3, 0.5, 0.7, 0.9]
SEEDS = list(range(30))
MASTER_CSV = os.path.join("results", "resultados_maestro.csv")
ROUTES_DIR = os.path.join("results", "rutas")
FIELDNAMES = ["instancia", "algoritmo", "semilla", "p_erdos", "iteracion",
              "mejor_fitness", "fitness_promedio", "tiempo_acum"]


def build_configs(instances):
    """Genera la lista de configuraciones. p_erdos = "" para los modelos
    sin parámetro p."""
    configs = []
    for inst in instances:
        for seed in SEEDS:
            configs.append((inst, "tradicional", "", seed))
            configs.append((inst, "watts_strogatz", "", seed))
            for p in P_VALUES:
                configs.append((inst, "erdos_renyi", str(p), seed))
    return configs


def load_done(path):
    """Checkpoint: claves (instancia, algoritmo, p, semilla) con la última
    iteración registrada == 100 se consideran completas."""
    done = set()
    if not os.path.exists(path):
        return done
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if int(row["iteracion"]) == 100:
                done.add((row["instancia"], row["algoritmo"],
                          row["p_erdos"], int(row["semilla"])))
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", default=",".join(INSTANCES),
                    help="lista separada por comas")
    args = ap.parse_args()
    instances = args.instances.split(",")

    os.makedirs("results", exist_ok=True)
    os.makedirs(ROUTES_DIR, exist_ok=True)

    configs = build_configs(instances)
    done = load_done(MASTER_CSV)
    pending = [c for c in configs if (c[0], c[1], c[2], c[3]) not in done]
    print(f"Configuraciones: {len(configs)} totales, {len(done)} completas, "
          f"{len(pending)} pendientes")

    new_file = not os.path.exists(MASTER_CSV)
    matrices = {}
    t_start = time.time()

    with open(MASTER_CSV, "a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDNAMES)
        if new_file:
            writer.writeheader()

        for i, (inst, algo, p_str, seed) in enumerate(pending, 1):
            if inst not in matrices:
                matrices[inst], _ = load_matrix(
                    os.path.join("data", "processed", f"matriz_{inst}.npy"))
            matrix = matrices[inst]

            kwargs = {"p": float(p_str)} if p_str else {}
            res = run_algorithm(algo, matrix, seed=seed, **kwargs)

            validate_route(res["best_route"], matrix.shape[0])

            for row in res["log"]:
                writer.writerow({
                    "instancia": inst, "algoritmo": algo,
                    "semilla": seed, "p_erdos": p_str,
                    "iteracion": row["iteracion"],
                    "mejor_fitness": row["mejor_fitness"],
                    "fitness_promedio": round(row["fitness_promedio"], 2),
                    "tiempo_acum": round(row["tiempo_acum"], 4),
                })
            fh.flush()

            tag = f"{inst}_{algo}" + (f"_p{p_str}" if p_str else "") + f"_s{seed}"
            with open(os.path.join(ROUTES_DIR, tag + ".txt"), "w",
                      encoding="utf-8") as rf:
                rf.write(" ".join(map(str, res["best_route"])) + "\n")

            elapsed = time.time() - t_start
            eta = elapsed / i * (len(pending) - i)
            print(f"[{i}/{len(pending)}] {tag}: mejor={res['best_fitness']:.0f} "
                  f"t={res['total_time']:.1f}s | transcurrido {elapsed/60:.1f}m, "
                  f"ETA {eta/60:.1f}m", flush=True)

    print(f"\nTerminado en {(time.time() - t_start)/60:.1f} min. "
          f"Resultados en {MASTER_CSV}")


if __name__ == "__main__":
    main()
