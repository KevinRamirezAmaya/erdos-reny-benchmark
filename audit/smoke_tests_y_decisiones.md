# Resultados de los smoke tests y decisiones

**Configuración:** WI29 y DJ38, parámetros del paper (población 100, mutación 0.1,
100 iteraciones, p=0.5, k=3, rewiring 0.3, elite 20 en el tradicional), semilla 42.

## Resultados (semilla 42)

| Instancia | Algoritmo | Mejor fitness | Gap vs óptimo | Tiempo | Convergencia |
|---|---|---|---|---|---|
| WI29 (opt. 27603) | tradicional | 71347 | 158.5% | 0.21 s | 43 subidas (esperado: muta elites, ver auditoría) |
| WI29 | watts_strogatz | 48252 | 74.8% | 0.19 s | monótona no creciente ✓ |
| WI29 | erdos_renyi | 42424 | 53.7% | 0.25 s | monótona no creciente ✓ |
| DJ38 (opt. 6656) | tradicional | 21284 | 219.8% | 0.23 s | 47 subidas (esperado) |
| DJ38 | watts_strogatz | 15835 | 137.9% | 0.21 s | monótona ✓ |
| DJ38 | erdos_renyi | 13282 | 99.5% | 0.31 s | monótona ✓ |


1. **Convergencia:** los modelos de red (reemplazo elitista "solo si mejora") son
   estrictamente monótonos no crecientes, verificado por asserción automática. El
   tradicional oscila porque `mutatePopulation` muta también las copias elitistas
   (comportamiento del código original, documentado en la auditoría del código base).
2. **Orden de magnitud:** los valores quedan en el mismo orden que el óptimo
   (decenas de miles para WI29), no hay error de escala ni de índices.
3. **Sanidad de ruta:** todas las rutas finales pasan la validación de permutación
   (chequeo automático incluido en cada corrida del pipeline experimental).
4. **Visual:** `figures/smoke_wi29.png` y `figures/smoke_dj38.png` — curvas +
   mejor tour ER sobre el mapa. El tour aún tiene cruces, coherente con un gap ~50–100%
   a 100 iteraciones.
5. **Tiempo:** ~0.22 s por corrida en WI29.

El orden cualitativo del paper (ER mejor que WS mejor que tradicional) **se observa ya
en el smoke test**.

## Presupuesto de cómputo del experimento completo

Con tiempo aproximadamente proporcional a N (fitness O(N) por evaluación):

| Instancia | Corridas (2 algos + 5 p × 30 semillas = 210) | Tiempo estimado |
|---|---|---|
| WI29 | 210 | ~0.8 min |
| DJ38 | 210 | ~1.0 min |
| QA194 | 210 | ~5.3 min |
| UY734 | 210 | ~19.9 min |
| ZI929 | 210 | ~25.2 min |
| **Total** | **1050** | **~52 min** |

**Decisión:** el presupuesto es viable → se ejecuta la malla COMPLETA de
5 instancias × 30 semillas, barrido de p = {0.1, 0.3, 0.5, 0.7, 0.9}, sin recortes.

## Decisión sobre el criterio de parada

Se adopta un criterio **fiel al paper**:

- **100 iteraciones fijas** para toda la comparación principal — garantiza
  comparabilidad directa con Bucheli et al. (2024), cuyo experimento usa
  exactamente ese criterio de parada.
- **Un experimento adicional de largo plazo:** QA194 (instancia mediana, 194
  ciudades), 1.000 iteraciones, 10 semillas por algoritmo (ER con p=0.5), para
  mostrar el comportamiento asintótico (`experiments/run_long.py`).

Justificación: con instancias reales grandes, 100 iteraciones no alcanzan el
óptimo (los smoke tests ya muestran gaps de 50–200%); mantenerlas fijas preserva
la comparación *entre* algoritmos y el experimento
largo contextualiza cuánto margen de mejora queda con más presupuesto.
