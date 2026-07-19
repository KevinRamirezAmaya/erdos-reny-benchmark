"""Análisis de resultados: métricas, pruebas estadísticas,
figuras y tablas.

Entradas:  results/resultados_maestro.csv, results/resultados_largo.csv,
           data/optimos.csv
Salidas:   figures/*.png, results/tablas/*.csv, results/analisis.md

Uso:  python experiments/analyze.py
"""

import os
import sys

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from instances import read_tsp_coords  # noqa: E402

# Convención de colores del paper: azul tradicional, amarillo WS, rojo ER
COLORS = {"tradicional": "tab:blue", "watts_strogatz": "gold",
          "erdos_renyi": "tab:red"}
# Estilos de línea distintos para que las curvas sean distinguibles
# también impresas en blanco y negro
LINESTYLES = {"tradicional": ":", "watts_strogatz": "--", "erdos_renyi": "-"}
LABELS = {"tradicional": "Tradicional", "watts_strogatz": "Watts–Strogatz",
          "erdos_renyi": "Erdős–Rényi"}
INSTANCE_ORDER = ["wi29", "dj38", "qa194", "uy734", "zi929"]

FIG_DIR = "figures"
TAB_DIR = os.path.join("results", "tablas")


def holm_correction(pvals):
    """Corrección de Holm. Recibe lista de p-valores, devuelve ajustados."""
    m = len(pvals)
    order = np.argsort(pvals)
    adjusted = np.empty(m)
    running_max = 0.0
    for rank, idx in enumerate(order):
        adj = (m - rank) * pvals[idx]
        running_max = max(running_max, min(adj, 1.0))
        adjusted[idx] = running_max
    return adjusted


def load_data():
    df = pd.read_csv(os.path.join("results", "resultados_maestro.csv"))
    optima = pd.read_csv(os.path.join("data", "optimos.csv")) \
               .set_index("instancia")["optimo"].to_dict()
    df["optimo"] = df["instancia"].map(optima)
    df["gap"] = 100.0 * (df["mejor_fitness"] - df["optimo"]) / df["optimo"]
    # Etiqueta de configuración: los 3 modelos principales usan ER p=0.5
    df["config"] = np.where(
        df["algoritmo"] == "erdos_renyi",
        "erdos_renyi_p" + df["p_erdos"].astype(str),
        df["algoritmo"])
    return df, optima


# ---------------------------------------------------------------------------
# Métricas
# ---------------------------------------------------------------------------

def convergence_speed(df):
    """Iteración en la que cada corrida alcanza el 95% de su mejora total."""
    rows = []
    keys = ["instancia", "config", "semilla"]
    for (inst, config, seed), g in df.groupby(keys, sort=False):
        g = g.sort_values("iteracion")
        f0 = g["mejor_fitness"].iloc[0]
        ffin = g["mejor_fitness"].iloc[-1]
        target = f0 - 0.95 * (f0 - ffin)
        reached = g[g["mejor_fitness"] <= target]
        rows.append({"instancia": inst, "config": config, "semilla": seed,
                     "iter_95": int(reached["iteracion"].iloc[0])})
    return pd.DataFrame(rows)


def build_metrics(df):
    fin = df[df["iteracion"] == 100].copy()
    fin["tiempo_total"] = fin["tiempo_acum"]

    agg = fin.groupby(["instancia", "config"]).agg(
        mejor=("mejor_fitness", "min"),
        promedio=("mejor_fitness", "mean"),
        desv=("mejor_fitness", "std"),
        gap_promedio=("gap", "mean"),
        gap_desv=("gap", "std"),
        tiempo_promedio=("tiempo_total", "mean"),
        corridas=("mejor_fitness", "size"),
    ).reset_index()

    speed = convergence_speed(df)
    speed_agg = speed.groupby(["instancia", "config"])["iter_95"] \
                     .agg(iter95_promedio="mean").reset_index()
    agg = agg.merge(speed_agg, on=["instancia", "config"])

    # Fitness en iteraciones 25, 50, 100 (métrica complementaria)
    hitos = df[df["iteracion"].isin([25, 50, 100])] \
        .groupby(["instancia", "config", "iteracion"])["mejor_fitness"] \
        .mean().unstack("iteracion")
    hitos.columns = [f"fitness_iter{c}" for c in hitos.columns]
    agg = agg.merge(hitos.reset_index(), on=["instancia", "config"])
    return fin, agg


# ---------------------------------------------------------------------------
# Pruebas estadísticas
# ---------------------------------------------------------------------------

def pairwise_tests(fin):
    """Mann–Whitney U: ER(p=0.5) vs tradicional y vs WS, por instancia,
    con corrección de Holm y tamaño del efecto (diferencia de gap promedio)."""
    rows = []
    for inst in INSTANCE_ORDER:
        er = fin[(fin.instancia == inst) & (fin.config == "erdos_renyi_p0.5")]
        for rival in ["tradicional", "watts_strogatz"]:
            rv = fin[(fin.instancia == inst) & (fin.config == rival)]
            u, p = stats.mannwhitneyu(er["mejor_fitness"], rv["mejor_fitness"],
                                      alternative="two-sided")
            rows.append({
                "instancia": inst,
                "comparacion": f"ER(p=0.5) vs {LABELS[rival]}",
                "U": u, "p_valor": p,
                "delta_gap_pp": er["gap"].mean() - rv["gap"].mean(),
            })
    out = pd.DataFrame(rows)
    out["p_holm"] = holm_correction(out["p_valor"].to_numpy())
    out["significativo"] = out["p_holm"] < 0.05
    return out


def p_effect_tests(fin):
    """Kruskal–Wallis sobre los 5 valores de p por instancia + pares con Holm."""
    kw_rows, pair_rows = [], []
    p_configs = [f"erdos_renyi_p{p}" for p in [0.1, 0.3, 0.5, 0.7, 0.9]]
    for inst in INSTANCE_ORDER:
        groups = [fin[(fin.instancia == inst) & (fin.config == c)]
                  ["mejor_fitness"].to_numpy() for c in p_configs]
        h, p = stats.kruskal(*groups)
        kw_rows.append({"instancia": inst, "H": h, "p_valor": p,
                        "significativo": p < 0.05})
        if p < 0.05:
            pvals, labels = [], []
            for i in range(len(p_configs)):
                for j in range(i + 1, len(p_configs)):
                    _, pp = stats.mannwhitneyu(groups[i], groups[j],
                                               alternative="two-sided")
                    pvals.append(pp)
                    labels.append(f"p={p_configs[i][-3:]} vs p={p_configs[j][-3:]}")
            adj = holm_correction(np.array(pvals))
            for lab, praw, padj in zip(labels, pvals, adj):
                pair_rows.append({"instancia": inst, "par": lab,
                                  "p_valor": praw, "p_holm": padj,
                                  "significativo": padj < 0.05})
    return pd.DataFrame(kw_rows), pd.DataFrame(pair_rows)


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------

MAIN_CONFIGS = ["tradicional", "watts_strogatz", "erdos_renyi_p0.5"]


def _algo_of(config):
    return config.split("_p0")[0] if config.startswith("erdos") else config


def fig_convergencia(df, optima):
    """Figura tipo Fig. 4 del paper: curvas de convergencia promedio con
    banda de +-1 desviación estándar."""
    fig, axes = plt.subplots(2, 3, figsize=(16, 9))
    for ax, inst in zip(axes.flat, INSTANCE_ORDER):
        sub = df[df.instancia == inst]
        for config in MAIN_CONFIGS:
            g = sub[sub.config == config].groupby("iteracion")["mejor_fitness"]
            mean, std = g.mean(), g.std()
            algo = _algo_of(config)
            ax.plot(mean.index, mean, color=COLORS[algo], ls=LINESTYLES[algo],
                    label=LABELS[algo])
            ax.fill_between(mean.index, mean - std, mean + std,
                            color=COLORS[algo], alpha=0.2)
        ax.axhline(optima[inst], ls=(0, (1, 3)), c="gray", lw=1,
                   label=f"Óptimo ({optima[inst]:,})")
        ax.set_title(f"{inst.upper()} (N={sub['optimo'].iloc[0] and len(read_tsp_coords(os.path.join('data','raw',inst+'.tsp'))[0])})")
        ax.set_xlabel("Iteración")
        ax.set_ylabel("Mejor fitness (longitud del tour)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    axes.flat[-1].axis("off")
    fig.suptitle("Convergencia promedio (30 semillas, banda ±1 desv. est.) — "
                 "cf. Fig. 4 de Bucheli et al. (2024)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig1_convergencia.png"), dpi=150)
    plt.close(fig)


def fig_fitness_vs_tiempo(agg):
    """Figura tipo Fig. 5: fitness final promedio vs tiempo de CPU promedio."""
    fig, ax = plt.subplots(figsize=(9, 6))
    markers = dict(zip(INSTANCE_ORDER, ["o", "s", "^", "D", "v"]))
    for _, row in agg[agg.config.isin(MAIN_CONFIGS)].iterrows():
        algo = _algo_of(row["config"])
        ax.scatter(row["tiempo_promedio"], row["promedio"],
                   color=COLORS[algo], marker=markers[row["instancia"]], s=70)
    for inst in INSTANCE_ORDER:
        sub = agg[(agg.instancia == inst) & agg.config.isin(MAIN_CONFIGS)]
        x = sub["tiempo_promedio"].max()
        y = sub["promedio"].max()
        ax.annotate(inst.upper(), (x, y), textcoords="offset points",
                    xytext=(8, 4), fontsize=9)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Tiempo de CPU promedio por corrida (s, escala log)")
    ax.set_ylabel("Fitness final promedio (longitud, escala log)")
    handles = [plt.Line2D([], [], color=COLORS[a], marker="o", ls="",
                          label=LABELS[a]) for a in COLORS]
    handles += [plt.Line2D([], [], color="k", marker=markers[i], ls="",
                           label=i.upper()) for i in INSTANCE_ORDER]
    ax.legend(handles=handles, fontsize=8, ncol=2)
    ax.set_title("Fitness final vs. tiempo de CPU — cf. Fig. 5 del paper")
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig2_fitness_vs_tiempo.png"), dpi=150)
    plt.close(fig)


def fig_boxplots_gap(fin):
    """Boxplots del gap porcentual por algoritmo, un panel por instancia."""
    fig, axes = plt.subplots(1, 5, figsize=(18, 4.5), sharey=False)
    for ax, inst in zip(axes, INSTANCE_ORDER):
        data = [fin[(fin.instancia == inst) & (fin.config == c)]["gap"]
                for c in MAIN_CONFIGS]
        bp = ax.boxplot(data, tick_labels=["Trad.", "WS", "ER"],
                        patch_artist=True)
        for patch, config in zip(bp["boxes"], MAIN_CONFIGS):
            patch.set_facecolor(COLORS[_algo_of(config)])
            patch.set_alpha(0.6)
        ax.set_title(inst.upper())
        ax.set_ylabel("Gap vs. óptimo (%)" if inst == "wi29" else "")
        ax.grid(alpha=0.3, axis="y")
    fig.suptitle("Gap porcentual respecto al óptimo de Waterloo "
                 "(30 semillas) — métrica no disponible en el paper original")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig3_boxplots_gap.png"), dpi=150)
    plt.close(fig)


def fig_efecto_p(fin):
    """Gap final vs. valor de p en ER, boxplots por instancia."""
    p_configs = [f"erdos_renyi_p{p}" for p in [0.1, 0.3, 0.5, 0.7, 0.9]]
    fig, axes = plt.subplots(1, 5, figsize=(18, 4.5))
    for ax, inst in zip(axes, INSTANCE_ORDER):
        data = [fin[(fin.instancia == inst) & (fin.config == c)]["gap"]
                for c in p_configs]
        bp = ax.boxplot(data, tick_labels=["0.1", "0.3", "0.5", "0.7", "0.9"],
                        patch_artist=True)
        for patch in bp["boxes"]:
            patch.set_facecolor("tab:red")
            patch.set_alpha(0.5)
        ax.set_title(inst.upper())
        ax.set_xlabel("p (Erdős–Rényi)")
        ax.set_ylabel("Gap vs. óptimo (%)" if inst == "wi29" else "")
        ax.grid(alpha=0.3, axis="y")
    fig.suptitle("Efecto del parámetro de conectividad p sobre el gap final "
                 "(30 semillas por valor)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig4_efecto_p.png"), dpi=150)
    plt.close(fig)


def fig_mejor_tour(fin, optima):
    """Mejor tour ER(p=0.5) encontrado en WI29 sobre el mapa real."""
    inst = "wi29"
    sub = fin[(fin.instancia == inst) & (fin.config == "erdos_renyi_p0.5")]
    best_row = sub.loc[sub["mejor_fitness"].idxmin()]
    seed = int(best_row["semilla"])
    tag = f"{inst}_erdos_renyi_p0.5_s{seed}"
    with open(os.path.join("results", "rutas", tag + ".txt")) as fh:
        route = list(map(int, fh.read().split()))
    xs, ys = read_tsp_coords(os.path.join("data", "raw", f"{inst}.tsp"))

    fig, ax = plt.subplots(figsize=(8, 7))
    tx = [ys[i] for i in route] + [ys[route[0]]]
    ty = [xs[i] for i in route] + [xs[route[0]]]
    ax.plot(tx, ty, "-o", ms=4, lw=1, c="tab:red")
    ax.set_xlabel("Coordenada y TSPLIB (longitud)")
    ax.set_ylabel("Coordenada x TSPLIB (latitud)")
    ax.set_title(
        f"Mejor tour ER(p=0.5) en WI29: {best_row['mejor_fitness']:.0f} "
        f"(óptimo {optima[inst]:,}, gap "
        f"{100*(best_row['mejor_fitness']-optima[inst])/optima[inst]:.1f}%)\n"
        f"semilla {seed}; comparar con el tour óptimo oficial "
        f"(data/witour.gif)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig5_mejor_tour_wi29.png"), dpi=150)
    plt.close(fig)


def fig_largo_plazo(optima):
    path = os.path.join("results", "resultados_largo.csv")
    if not os.path.exists(path):
        print("  (sin resultados de largo plazo aún)")
        return
    dl = pd.read_csv(path)
    fig, ax = plt.subplots(figsize=(9, 6))
    for algo in ["tradicional", "watts_strogatz", "erdos_renyi"]:
        g = dl[dl.algoritmo == algo].groupby("iteracion")["mejor_fitness"]
        mean, std = g.mean(), g.std()
        ax.plot(mean.index, mean, color=COLORS[algo], ls=LINESTYLES[algo],
                label=LABELS[algo])
        ax.fill_between(mean.index, mean - std, mean + std,
                        color=COLORS[algo], alpha=0.2)
    ax.axhline(optima["qa194"], ls=(0, (1, 3)), c="gray",
               label=f"Óptimo ({optima['qa194']:,})")
    ax.set_xlabel("Iteración")
    ax.set_ylabel("Mejor fitness (longitud del tour)")
    ax.set_title("QA194 a 1.000 iteraciones (10 semillas, banda ±1 desv. est.) "
                 "— comportamiento de largo plazo")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig6_largo_plazo_qa194.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Tablas
# ---------------------------------------------------------------------------

def tabla_maestra(agg, pares):
    """Por instancia x algoritmo principal: mejor, promedio+-desv, gap %,
    tiempo promedio, p-valor (Holm) vs tradicional."""
    rows = []
    for inst in INSTANCE_ORDER:
        for config in MAIN_CONFIGS:
            r = agg[(agg.instancia == inst) & (agg.config == config)].iloc[0]
            if config == "erdos_renyi_p0.5":
                pv = pares[(pares.instancia == inst) &
                           (pares.comparacion.str.contains("Tradicional"))]
                p_txt = f"{pv['p_holm'].iloc[0]:.2e}"
            else:
                p_txt = "—"
            rows.append({
                "instancia": inst, "algoritmo": LABELS[_algo_of(config)],
                "mejor": round(r["mejor"]),
                "promedio": f"{r['promedio']:.0f} ± {r['desv']:.0f}",
                "gap_pct": f"{r['gap_promedio']:.1f} ± {r['gap_desv']:.1f}",
                "tiempo_s": round(r["tiempo_promedio"], 2),
                "iter95_promedio": round(r["iter95_promedio"], 1),
                "p_holm_vs_tradicional": p_txt,
            })
    return pd.DataFrame(rows)


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    os.makedirs(TAB_DIR, exist_ok=True)

    df, optima = load_data()
    print("Corridas completas:",
          len(df[df.iteracion == 100]), "de 1050 esperadas")

    fin, agg = build_metrics(df)
    pares = pairwise_tests(fin)
    kw, kw_pares = p_effect_tests(fin)
    maestra = tabla_maestra(agg, pares)

    agg.to_csv(os.path.join(TAB_DIR, "metricas_por_configuracion.csv"),
               index=False)
    pares.to_csv(os.path.join(TAB_DIR, "estadistica_pares.csv"), index=False)
    kw.to_csv(os.path.join(TAB_DIR, "estadistica_kruskal_p.csv"), index=False)
    if len(kw_pares):
        kw_pares.to_csv(os.path.join(TAB_DIR, "estadistica_p_pares.csv"),
                        index=False)
    maestra.to_csv(os.path.join(TAB_DIR, "tabla_maestra.csv"), index=False)

    print("\n--- Tabla maestra ---")
    print(maestra.to_string(index=False))
    print("\n--- Pruebas por pares (Mann-Whitney U, Holm) ---")
    print(pares.to_string(index=False))
    print("\n--- Kruskal-Wallis efecto de p ---")
    print(kw.to_string(index=False))

    fig_convergencia(df, optima)
    fig_fitness_vs_tiempo(agg)
    fig_boxplots_gap(fin)
    fig_efecto_p(fin)
    fig_mejor_tour(fin, optima)
    fig_largo_plazo(optima)
    print(f"\nFiguras en {FIG_DIR}/, tablas en {TAB_DIR}/")


if __name__ == "__main__":
    main()
