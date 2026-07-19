# Síntesis del análisis de resultados

Datos: `results/resultados_maestro.csv` (1.050 corridas × 101 iteraciones) y
`results/resultados_largo.csv` (30 corridas × 1.001 iteraciones).
Tablas numéricas en `results/tablas/`, figuras en `figures/`.

## Preguntas centrales del análisis

### 1. ¿Se reproduce la conclusión del paper (ER > WS > tradicional)?

**Sí, en todas las escalas.** En las 5 instancias (29 → 929 ciudades) el orden
promedio del gap final es ER < WS < tradicional, y todas las comparaciones por
pares (Mann–Whitney U bilateral, corrección de Holm, 30 semillas) son
significativas:

| Instancia | Gap ER(p=0.5) | Gap WS | Gap Trad. | Δ ER−Trad (pp) | Δ ER−WS (pp) | p (Holm) ER vs Trad | p (Holm) ER vs WS |
|---|---|---|---|---|---|---|---|
| WI29  | 59.2 ± 8.2 | 77.6 ± 8.3 | 174.8 ± 13.2 | −115.6 | −18.4 | 3.0e−10 | 5.6e−09 |
| DJ38  | 116.2 ± 10.9 | 139.7 ± 8.1 | 216.9 ± 10.1 | −100.8 | −23.5 | 3.0e−10 | 9.8e−10 |
| QA194 | 671.3 ± 9.3 | 692.7 ± 9.2 | 776.4 ± 14.6 | −105.1 | −21.4 | 3.0e−10 | 2.2e−09 |
| UY734 | 1757.6 ± 12.6 | 1778.5 ± 10.2 | 1858.5 ± 11.3 | −100.9 | −21.0 | 3.0e−10 | 6.5e−08 |
| ZI929 | 2123.7 ± 12.7 | 2149.6 ± 10.6 | 2250.1 ± 18.0 | −126.4 | −25.9 | 3.0e−10 | 5.6e−09 |

En ER vs tradicional el estadístico U = 0 en las 5 instancias: **ninguna** de
las 30 corridas del tradicional superó a la peor corrida de ER (separación
completa de distribuciones). Velocidad: ER alcanza el 95% de su mejora total
en la iteración ~54–65 en promedio y sigue mejorando al corte; el tradicional
"converge" en la iteración ~5–8 porque se estanca de inmediato oscilando
(muta a sus elites), no porque resuelva el problema.

### 2. ¿Qué tan lejos del óptimo quedan con 100 iteraciones?

**Lejos, y la distancia crece fuertemente con N.** El mejor algoritmo (ER)
queda en promedio a 59% del óptimo con 29 ciudades, ~116% con 38, ~671% con
194, ~1758% con 734 y ~2124% con 929. La mejor corrida individual de todo el
experimento en WI29 quedó a 43.0% del óptimo (39.459 vs 27.603). El
experimento de largo plazo (QA194, 1.000 iteraciones) muestra que el margen no
se cierra con más presupuesto: ER pasa de ~72.5k (it. 100) a ~70.2k (it.
1.000) — mejora de ~3% en 900 iteraciones adicionales — frente a un óptimo de
9.352; WS lo alcanza (~70.6k) y el tradicional empeora (82.2k → 83.0k). La
comparación *entre* algoritmos es válida, pero ninguna de estas variantes es
competitiva en calidad absoluta frente a heurísticas especializadas (p. ej.
Lin–Kernighan), algo que el paper original no podía cuantificar al no tener
óptimos de referencia.

### 3. ¿Es p=0.5 la mejor elección?

**p=0.5 es razonable pero no especial.** Kruskal–Wallis sobre
p ∈ {0.1, 0.3, 0.5, 0.7, 0.9}:

| Instancia | H | p-valor | ¿Significativo? |
|---|---|---|---|
| WI29 | 9.35 | 0.053 | No |
| DJ38 | 5.06 | 0.281 | No |
| QA194 | 3.45 | 0.486 | No |
| UY734 | 16.93 | 0.0020 | Sí |
| ZI929 | 13.54 | 0.0089 | Sí |

En las tres instancias menores no hay efecto detectable de p. En UY734 y
ZI929 el efecto existe y lo explica **p=0.1**: la red demasiado rala (grado
promedio ~10) es significativamente peor que las densas (pares con Holm:
p=0.1 vs 0.5 y vs 0.7 en UY734; p=0.1 vs 0.3 y vs 0.9 en ZI929). Entre
p ≥ 0.3 ninguna diferencia por pares sobrevive la corrección. Interpretación:
basta con que la red no esté cerca del umbral de fragmentación; una vez
suficientemente conectada, densificarla más (selección casi global) ni ayuda
ni estorba. La elección del paper (0.5) queda validada a posteriori, pero
p=0.3 daría lo mismo con menor costo de vecindario.

### 4. ¿Es despreciable el costo computacional de la red?

**Sí, y cada vez más despreciable al crecer N.** Tiempos promedio por corrida
(100 iteraciones): ER 0.27s vs tradicional 0.22s en WI29 (~25% de sobrecosto
relativo, 0.05s absoluto), pero 1.87s vs 1.87s en UY734 y 2.30s vs 2.29s en
ZI929 (<1%). Al crecer N, el término dominante es la evaluación O(N) del
fitness, no la consulta de la red (cuyo costo depende solo del tamaño de
población, fijo en 100). WS es sistemáticamente el más rápido (red rala de
grado ~3 → menos vecinos que examinar). Se confirma la afirmación del paper
en instancias reales.

## Nota metodológica sobre la comparación de tiempos

El fitness cacheado (optimización semánticamente neutra documentada en la
auditoría) beneficia relativamente más a los modelos de red que al
tradicional; los tiempos absolutos no son comparables con los del paper
(hardware distinto), pero las relaciones ER/tradicional dentro de este
experimento sí son internamente consistentes.
