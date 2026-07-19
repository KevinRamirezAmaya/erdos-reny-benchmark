# Evaluación Experimental del Algoritmo Evolutivo Guiado por Redes Erdős–Rényi sobre Benchmarks de Waterloo (TSP)

**Autor:** Kevin Ariel Ramírez Amaya
**Base:** Bucheli, Solarte & Ordoñez (2024), *Evolutionary algorithms guided by Erdős–Rényi complex networks*, PeerJ Comput. Sci. 10:e1773.

Validación empírica del algoritmo evolutivo guiado por redes Erdős–Rényi sobre
instancias reales de los **National TSPs de la Universidad de Waterloo** (con
óptimos conocidos), en lugar de las ciudades aleatorias del paper original.
Aportes: evaluación con **gap porcentual respecto al óptimo real**, **barrido del
parámetro de conectividad p** (el paper fija p=0.5 sin justificación) y pipeline
completamente reproducible.

## Estructura del repositorio

```
data/raw/          Archivos .tsp originales de Waterloo (5 instancias)
data/processed/    Matrices de distancias .npy (generadas, no versionadas)
data/optimos.csv   Óptimos oficiales por instancia (copiados de la página de Waterloo)
src/               Parser TSPLIB, algoritmos unificados, pruebas de corrección
experiments/       Scripts de ejecución por lotes y análisis
results/           CSV maestro de resultados, tablas, rutas y registro del entorno
figures/           Figuras finales del informe
audit/             Auditoría del código base del paper y decisiones metodológicas
report/            Informe final
```

El código original del paper se audita desde sus repositorios públicos:
[jodatm/erdos-reny](https://github.com/jodatm/erdos-reny) (los 3 modelos usados aquí)
y [jodatm/complex_networks_in_EA](https://github.com/jodatm/complex_networks_in_EA)
(trabajo previo, solo Watts–Strogatz). Clónalos en la raíz del proyecto si quieres
reproducir la auditoría (`audit/auditoria_codigo_base.md`).

## Instalación

```bash
py -m venv .venv                       # Python 3.11.6
.venv/Scripts/python -m pip install -r requirements.txt
```

(En Linux/macOS: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
y sustituye `.venv/Scripts/python` por `.venv/bin/python` en lo que sigue.)

## Reproducción de TODOS los resultados

```bash
# 1. Construir las matrices de distancias EUC_2D desde los .tsp
.venv/Scripts/python src/build_matrices.py

# 2. Pruebas de corrección (validación de matrices, fitness, reproducibilidad)
.venv/Scripts/python src/test_correctness.py

# 3. Smoke tests (WI29/DJ38, 1 semilla, verificaciones de sanidad)
.venv/Scripts/python experiments/smoke_test.py

# 4. Experimento completo: 1.050 corridas (~50 min en un Ryzen 5 4500)
#    Reanudable: si se interrumpe, relanzar y salta lo ya completado.
.venv/Scripts/python experiments/run_all.py

# 5. Experimento de largo plazo (QA194, 1.000 iteraciones)
.venv/Scripts/python experiments/run_long.py

# 6. Registro del entorno de hardware/software
.venv/Scripts/python experiments/registro_entorno.py

# 7. Análisis: métricas, estadística, figuras y tablas
.venv/Scripts/python experiments/analyze.py
```

Los resultados quedan en `results/resultados_maestro.csv` (una fila por
iteración: `instancia, algoritmo, semilla, p_erdos, iteracion, mejor_fitness,
fitness_promedio, tiempo_acum`), las tablas en `results/tablas/` y las figuras
en `figures/`.

## Diseño experimental

| Factor | Valores |
|---|---|
| Instancias | WI29, DJ38, QA194, UY734, ZI929 (29 → 929 ciudades) |
| Algoritmos | Tradicional, Watts–Strogatz, Erdős–Rényi |
| p (solo ER) | 0.1, 0.3, 0.5, 0.7, 0.9 |
| Semillas | 30 por configuración (0–29) |
| Población / iteraciones / mutación | 100 / 100 / 0.1 (parámetros del paper) |

Las semillas controlan `random`, y la generación del grafo en NetworkX; dos
corridas con la misma semilla producen resultados idénticos
(verificado en `src/test_correctness.py`).

## Instancias y óptimos (fuente oficial)

| Instancia | País | N | Óptimo |
|---|---|---|---|
| WI29 | Sahara Occidental | 29 | 27.603 |
| DJ38 | Yibuti | 38 | 6.656 |
| QA194 | Catar | 194 | 9.352 |
| UY734 | Uruguay | 734 | 79.114 |
| ZI929 | Zimbabue | 929 | 95.345 |

Fuente: <https://www.math.uwaterloo.ca/tsp/world/countries.html> (tours óptimos
calculados con distancia EUC_2D redondeada al entero más cercano, la misma
convención de `src/build_matrices.py`).
