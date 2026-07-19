"""Registro del entorno de ejecución -> results/entorno.txt."""

import os
import platform
import subprocess
import sys

import numpy, scipy, networkx, matplotlib, pandas


def wmic(query):
    try:
        out = subprocess.check_output(query, shell=True, text=True,
                                      stderr=subprocess.DEVNULL)
        return " ".join(line.strip() for line in out.splitlines()
                        if line.strip() and "=" in line)
    except Exception:
        return "n/d"


lines = [
    f"Sistema operativo : {platform.system()} {platform.release()} "
    f"({platform.version()})",
    f"CPU               : {wmic('wmic cpu get name /value')}",
    f"Nucleos fisicos   : {wmic('wmic cpu get numberofcores /value')}",
    f"Nucleos logicos   : {os.cpu_count()}",
    f"RAM total         : {wmic('wmic computersystem get totalphysicalmemory /value')}",
    f"Python            : {sys.version.split()[0]}",
    f"NumPy             : {numpy.__version__}",
    f"SciPy             : {scipy.__version__}",
    f"NetworkX          : {networkx.__version__}",
    f"Matplotlib        : {matplotlib.__version__}",
    f"Pandas            : {pandas.__version__}",
]

os.makedirs("results", exist_ok=True)
with open(os.path.join("results", "entorno.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
