# Auditoría del código base del paper

**Código auditado:** carpeta `erdos-reny/` (repositorio de Bucheli et al. 2024).
Los tres modelos que evalúa el paper están en:

| Modelo | Notebook | Color en el paper |
|---|---|---|
| Tradicional (baseline) | `EnvNorm2023-Triana.ipynb` | Azul |
| Watts–Strogatz | `SwBest2023-Triana.ipynb` | Amarillo |
| Erdős–Rényi (propuesto) | `ErdosBest2023-Bucheli.ipynb` | Rojo |

La carpeta `complex_networks_in_EA/` corresponde al trabajo previo (Llanos-Mosquera et al. 2022, solo Watts–Strogatz); **no** contiene el modelo Erdős–Rényi, por lo que el código base para esta entrega es `erdos-reny/`.


### 1. ¿Dónde se generan las ciudades?

En las celdas experimentales (celda 14 en adelante) de cada notebook:

```python
cityList.append(City(x=int(random.random() * 200), y=int(random.random() * 200)))
```

Coordenadas enteras aleatorias en [0, 200) × [0, 200). **Ese es el punto de inyección**: en la integración se reemplaza `cityList` por la matriz de distancias `.npy` precalculada y los individuos pasan a ser permutaciones de índices `0..N-1`.

### 2. ¿Cómo calcula el fitness?

**Al vuelo**, como se anticipaba. La clase `City.distance()` calcula la distancia euclidiana con `np.sqrt` en cada llamada, y `Fitness.routeDistance()` recorre la ruta sumando tramos, **incluyendo el tramo de cierre** (cuando `i+1 == len(route)` usa `toCity = route[0]`). El fitness es `1/distancia`.

Dos observaciones críticas:

- La distancia es **euclidiana continua (float)**, mientras que los óptimos de Waterloo están definidos con **EUC_2D redondeada al entero más cercano** (la fórmula del parser del Informe 1). La versión integrada usa lookup sobre la matriz de enteros, que es la convención correcta para comparar contra el óptimo.
- En los modelos de red, el fitness de cada vecino se recalcula desde cero en cada comparación (se instancia un objeto `Fitness` nuevo cada vez): costo O(vecinos × N) por individuo y por generación. En la integración se cachea el fitness de cada individuo (solo cambia cuando el individuo es reemplazado), lo cual es **semánticamente idéntico** y órdenes de magnitud más rápido.

### 3. ¿Cómo representa un individuo?

Como una **lista de objetos `City`** (permutación de objetos, no de índices). La integración cambia la representación a permutación de índices enteros `0..N-1`, que es equivalente y permite el fitness por lookup.

**Desfase de índices TSPLIB:** los archivos `.tsp` numeran ciudades desde 1. El parser del Informe 1 lee las coordenadas en orden de aparición y las almacena en listas indexadas desde 0, de modo que la fila/columna `i` de la matriz `.npy` corresponde a la ciudad TSPLIB `i+1`. La convención se mantiene en toda la cadena (algoritmo, rutas guardadas, gráficas).

### 4. ¿Dónde están los tres modelos? ¿Comparten código?

- **Tradicional** (`EnvNorm`): GA generacional clásico — `rankRoutes` (ordena por fitness), `selection` (elitismo de 20 + ruleta por fitness acumulado), `matingPool`, `breedPopulation` (cruce ordenado), `mutatePopulation` (swap por posición). Sin red.
- **Watts–Strogatz** (`SwBest`): la población se monta sobre `nx.watts_strogatz_graph(popSize, 3, rewiring)`; cada individuo se cruza con su **mejor vecino** en la red; el hijo reemplaza al padre solo si mejora; después hay una fase de rewiring aleatorio de aristas con probabilidad 0.3.
- **Erdős–Rényi** (`ErdosBest`): **idéntico** al anterior salvo la red inicial: `nx.erdos_renyi_graph(popSize, 0.5)`.

Los tres notebooks **duplican** las celdas 0–12 (City, Fitness, breed, mutate, etc.) con código idéntico (verificado por diff). Los modelos de red comparten la celda 13 salvo la línea de generación del grafo. En la integración se **unificó** todo en un solo módulo (`src/algorithms.py`): una única función de fitness, un único `breed` (order-based crossover) y un único `mutate` (swap), de modo que la comparación sea limpia — los tres modelos solo difieren en la estrategia de selección/recombinación.

### 5. ¿Cómo selecciona vecinos en la red?

Para el individuo `j` se recorren sus vecinos en `G[j]` y se elige **determinísticamente el de mejor fitness** (menor distancia); se cruza `j × mejor_vecino`, el hijo se muta y **reemplaza a `j` solo si mejora su fitness** (reemplazo elitista, coincide con la Fig. 3 del paper). Si el hijo mejora, se hace `G.add_edge(j, mejor_vecino)`.

## Discrepancias código ↔ paper (material para la discusión)

1. **Selección de pareja: "ruleta entre vecinos" vs. mejor vecino determinista.** El paper describe una selección por ruleta favoreciendo al mejor vecino; el código (variante "Best", que es la reportada) elige siempre el mejor vecino determinísticamente. Se adopta el comportamiento del código (es el que produjo los resultados publicados).
2. **Tasa de mutación: 0.1 en el paper, 0.01 en el código.** Los comentarios de las celdas dicen "mutation rate 10%" pero el argumento es `mutationRate=0.01`. Decisión: usar **0.1** (valor declarado en el paper y en la Tabla 1), documentando la discrepancia.
3. **`add_edge` sin efecto.** `G.add_edge(j, mejor_vecino)` se ejecuta cuando el hijo mejora, pero esa arista **ya existe** (mejor_vecino se tomó de los vecinos de j); en NetworkX añadir una arista existente es un no-op. La "creación de nuevos enlaces" que describe el paper no ocurre en la práctica; la dinámica de red real proviene solo del rewiring aleatorio.
4. **Rewiring con tamaño de población quemado.** `random_index = int(random.random()*100)` asume popSize=100. Con otra población conectaría nodos inexistentes. En la integración se usa `popSize` (con población 100, comportamiento idéntico).
5. **Rewiring puede crear self-loops** (`random_index == j`) y puede eliminar aristas recién evaluadas. Se conserva el comportamiento (fidelidad al código) pero se documenta.
6. **`eliteSize` se pasa pero no se usa** en los modelos de red; solo el tradicional lo usa (20%).
7. **El tradicional muta también a los elites** (`mutatePopulation` se aplica a toda la descendencia, incluidas las copias elitistas), por lo que su curva de mejor fitness **puede empeorar** entre generaciones. En los modelos de red el reemplazo "solo si mejora" garantiza curva monótona no creciente. Esto se verifica en los smoke tests (la monotonía estricta solo se exige a ER/WS).
8. **El tradicional registra el mejor fitness ANTES de la primera generación** (punto extra en la curva, 101 valores); los modelos de red registran después de cada generación (100 valores). En la integración se unifica: se registra el mejor de la población al final de cada iteración (y el inicial como iteración 0 para todos).
9. **Distancia continua vs. EUC_2D redondeada** (ver pregunta 2).
10. **En los modelos de red, si `gen_scores` queda vacío** (todos los nodos aislados, posible con p muy bajo) `min(gen_scores)` lanzaría error. Con p≥0.1 y n=100 es improbabilísimo, pero la integración lo maneja registrando el mejor de la población directamente.

## Parámetros del paper (Tabla 1) adoptados

| Parámetro | Valor |
|---|---|
| Población | 100 |
| Iteraciones | 100 |
| Mutación | 0.1 (ver discrepancia 2) |
| Elite (solo tradicional) | 20% |
| Rewiring (redes) | 0.3 |
| p Erdős–Rényi | 0.5 (más barrido 0.1–0.9, aporte de este trabajo) |
| k Watts–Strogatz | 3 |
