"""Genera las matrices de distancias .npy para todas las instancias .tsp
de data/raw/ (versión no interactiva del parser del Informe 1).

Distancia EUC_2D redondeada al entero más cercano, la misma convención
con la que Waterloo calcula los tours óptimos publicados.

Uso:  python src/build_matrices.py
"""

import os
import sys
import time

import numpy as np
from scipy.spatial import distance

sys.path.insert(0, os.path.dirname(__file__))
from instances import read_tsp_coords  # noqa: E402

RAW_DIR = os.path.join("data", "raw")
OUT_DIR = os.path.join("data", "processed")


def build(tsp_path, out_path):
    xs, ys = read_tsp_coords(tsp_path)
    coords = np.column_stack((xs, ys))
    t0 = time.time()
    matrix = distance.cdist(coords, coords, "euclidean")
    matrix = np.round(matrix).astype(np.int32)
    np.save(out_path, matrix)
    print(f"  {os.path.basename(tsp_path)}: {len(xs)} ciudades -> "
          f"{out_path} ({time.time() - t0:.3f}s)")


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    for fname in sorted(os.listdir(RAW_DIR)):
        if fname.endswith(".tsp"):
            name = fname[:-4]
            build(os.path.join(RAW_DIR, fname),
                  os.path.join(OUT_DIR, f"matriz_{name}.npy"))
    print("Listo.")
