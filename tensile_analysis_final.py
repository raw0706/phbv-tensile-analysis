"""
Tensile analysis of PHBV fibre mats: aligned vs random, 1 vs 2 layers.
Put this script in the same folder as the two Excel files and run:  python tensile_analysis_v2.py
"""
import os
import itertools
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

# =============================== SETTINGS ===============================
FILE_1 = "261109-PHBV-tensile.xlsx"          # first test day (aligned)
FILE_2 = "261126-Rawan-PHBV-tensile.xlsx"    # second test day (random + aligned-01)

# sample label: (file, sheet name)
SAMPLES = {
    "A1-01": (FILE_1, "01"),
    "A1-03-01": (FILE_1, "03-01"),
    "A1-aligned-01": (FILE_2, "aligned-01"),   # replaces 02 from the first file
    "A2-DL-01": (FILE_1, "DL-01"),
    "A2-DL-02": (FILE_1, "DL-02"),
    "A2-DL-03": (FILE_1, "DL-03"),
    "A1-03": (FILE_1, "03"),
    "R1-01-1": (FILE_2, "01-1"),
    "R1-01-2": (FILE_2, "01-2"),
    "R1-02": (FILE_2, "02"),
    "R1-03": (FILE_2, "03"),
    "R2-DB-01": (FILE_2, "DB-01"),
    "R2-DB-02": (FILE_2, "DB-02"),
    "R2-DB-03": (FILE_2, "DB-03"),
}
GROUPS = {
    "Aligned 1L": ["A1-01", "A1-03-01", "A1-aligned-01"],
    "Aligned 2L": ["A2-DL-01", "A2-DL-02", "A2-DL-03"],
    "Random 1L": ["R1-01-1", "R1-02", "R1-03"],
    "Random 2L": ["R2-DB-01", "R2-DB-02"],
}
EXCLUDED = {
    "file 1, 02": "positioned incorrectly in the grips (load through thicker edge); replaced by aligned-01",
    "file 2, DB-03": "the two layers separated during the test and were loaded one at a time",
    "file 1, 03": "excluded - state the recorded technical reason in the report",
    "file 2, 01-2": "excluded - state the recorded technical reason in the report",
}
# Sensitivity check: samples excluded without a written technical reason, added back in
SENSITIVITY_ADD = {"Aligned 1L": ["A1-03"], "Random 1L": ["R1-01-2"]}

# Force multiplier (1 = raw force). Not used: all forces are as measured.
FORCE_SCALE = {}

# Strip widths (mm)
WIDTH_MM = {
    "A1-01": 8.0, "A1-03-01": 10.0, "A1-aligned-01": 10.0,
    "A2-DL-01": 10.0, "A2-DL-02": 10.0, "A2-DL-03": 8.0,
    "A1-03": 10.0, "R1-01-2": 14.0,   # 03 width assumed 10 mm - check
    "R1-01-1": 14.0, "R1-02": 14.0, "R1-03": 12.0,
    "R2-DB-01": 15.0, "R2-DB-02": 13.0, "R2-DB-03": 12.0,
}
# Thickness (mm) - midpoints of measured ranges.
# Random: approximate values (single ~17 um, double ~30 um) - confirm measured ranges.
THICKNESS_MM = {"Aligned 1L": 0.011, "Aligned 2L": 0.0245, "Random 1L": 0.017, "Random 2L": 0.030}

# Comparisons of interest (Holm-corrected within each property)
COMPARISONS = [("Aligned 1L", "Aligned 2L"), ("Random 1L", "Random 2L"),
               ("Aligned 1L", "Random 1L"), ("Aligned 2L", "Random 2L")]

TOE_START = 0.05           # curve starts where force first passes 5% of its maximum (removes slack)
FIT_RANGE = (0.20, 0.60)   # straight part used for stiffness: 20-60% of max force
ALPHA = 0.05
OUTPUT_NAME = "tensile_figure_final"
# ========================================================================

HERE = os.path.dirname(os.path.abspath(__file__))
COLOURS = {"Aligned 1L": "#e8a063", "Aligned 2L": "#b5561a", "Random 1L": "#7eaee3", "Random 2L": "#1f5fae"}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.linewidth": 0.8,
})


def load_sample(file, sheet):
    """Row 1 = name, row 2 = column names, row 3 = units, then data."""
    raw = pd.read_excel(os.path.join(HERE, file), sheet_name=sheet, header=None, skiprows=3)
    raw = raw.iloc[:, :3].dropna()
    raw.columns = ["force_N", "travel_mm", "grip_mm"]
    return raw.astype(float)


def analyse(df, width):
    F, d = df.force_N.to_numpy(), df.travel_mm.to_numpy()
    L0 = df.grip_mm.iloc[0]
    i_max = int(F.argmax()); Fmax = F[i_max]
    i0 = int(np.argmax(F >= TOE_START * Fmax))      # remove slack
    d0 = d[i0]
    L_eff = L0 + d0                                  # length when the strip became taut
    strain = (d - d0) / L_eff
    rising = slice(i0, i_max + 1)
    Fr, er = F[rising], strain[rising]
    m = (Fr >= FIT_RANGE[0] * Fmax) & (Fr <= FIT_RANGE[1] * Fmax)
    slope = np.polyfit(er[m], Fr[m], 1)[0]           # N per unit strain
    return {"gauge_length_mm": L_eff, "Fmax_N": Fmax, "Fmax_per_width_N_per_mm": Fmax / width,
            "strain_at_Fmax_pct": 100 * strain[i_max], "stiffness_per_width_N_per_mm": slope / width,
            "width_mm": width, "_strain": strain, "_F": F, "_i0": i0}


# ------------------------------ analyse all ------------------------------
def run_groups(groups):
    rows, curves = [], {}
    for group, labels in groups.items():
        for s in labels:
            file, sheet = SAMPLES[s]
            df = load_sample(file, sheet)
            df["force_N"] *= FORCE_SCALE.get(s, 1.0)
            r = analyse(df, WIDTH_MM[s])
            curves[s] = (group, r.pop("_strain"), r.pop("_F"), r.pop("_i0"))
            t = THICKNESS_MM[group]
            r.update({"sample": s, "group": group, "file": file, "sheet": sheet,
                      "thickness_um": t * 1000,
                      "UTS_MPa": r["Fmax_N"] / (r["width_mm"] * t),
                      "modulus_MPa": r["stiffness_per_width_N_per_mm"] / t})
            rows.append(r)
    return pd.DataFrame(rows).set_index("sample"), curves


METRICS = {
    "UTS_MPa": "Ultimate tensile strength (MPa)",
    "modulus_MPa": "Young's modulus (MPa)",
    "strain_at_Fmax_pct": "Ultimate tensile strain (%)",
    "Fmax_per_width_N_per_mm": "Force per width (N/mm)",
    "stiffness_per_width_N_per_mm": "Stiffness per width (N/mm)",
}


def holm(p):
    p = np.asarray(p); order = np.argsort(p); adj = np.empty(len(p)); run = 0
    for rank, i in enumerate(order):
        run = max(run, min(1, (len(p) - rank) * p[i])); adj[i] = run
    return adj


def p_text(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def run_stats(res):
    out = []
    for col, label in METRICS.items():
        tmp = []
        for g1, g2 in COMPARISONS:
            a = res[res.group == g1][col].to_numpy(); b = res[res.group == g2][col].to_numpy()
            t = stats.ttest_ind(a, b, equal_var=False)
            tmp.append({"metric": label, "col": col, "comparison": f"{g1} vs {g2}", "test": "Welch t-test",
                        "p": t.pvalue, "mean_1": a.mean(), "sd_1": a.std(ddof=1), "n_1": len(a),
                        "mean_2": b.mean(), "sd_2": b.std(ddof=1), "n_2": len(b),
                        "ratio_2_over_1": b.mean() / a.mean()})
        for r, pa in zip(tmp, holm([r["p"] for r in tmp])):
            r["p_holm"] = pa; r["significant"] = pa < ALPHA
        out += tmp
    return pd.DataFrame(out)


res, curves = run_groups(GROUPS)
stats_df = run_stats(res)
res.round(4).to_csv(os.path.join(HERE, "tensile_results_final.csv"))
stats_df.round(4).to_csv(os.path.join(HERE, "tensile_statistics_final.csv"), index=False)
res.groupby("group")[list(METRICS)].agg(["mean", "std", "count"]).reindex(list(GROUPS)).round(4).to_csv(
    os.path.join(HERE, "tensile_summary_final.csv"))

# sensitivity check: add back samples excluded without a written reason
groups_all = {g: GROUPS[g] + SENSITIVITY_ADD.get(g, []) for g in GROUPS}
res_all, _ = run_groups(groups_all)
stats_all = run_stats(res_all)
stats_all.round(4).to_csv(os.path.join(HERE, "tensile_statistics_sensitivity.csv"), index=False)

# ------------------------------- figure -------------------------------
groups = list(GROUPS)
fig, ax = plt.subplots(2, 3, figsize=(7.4, 5.2))
ax = ax.ravel()
rng = np.random.default_rng(1)

a = ax[0]
for s, (g, eps, F, i0) in curves.items():
    a.plot(100 * eps[i0:], F[i0:] / (WIDTH_MM[s] * THICKNESS_MM[g]), color=COLOURS[g], lw=1.1)
a.set_xlabel("Strain (%)"); a.set_ylabel("Stress (MPa)")
a.set_xlim(0, None); a.set_ylim(0, None)
a.yaxis.grid(True, color=GRID, lw=0.6); a.set_axisbelow(True)
a.set_title("(a) Stress-strain curves", loc="left", fontsize=9)
ins = a.inset_axes([0.63, 0.55, 0.36, 0.38])
for s, (g, eps, F, i0) in curves.items():
    if g.startswith("Random"):
        ins.plot(100 * eps[i0:], F[i0:] / (WIDTH_MM[s] * THICKNESS_MM[g]), color=COLOURS[g], lw=0.9)
ins.set_title("random only", fontsize=6.5, pad=2); ins.tick_params(labelsize=6)
ins.set_xlim(0, None); ins.set_ylim(0, None)


def draw_bars(axis, col, sub, xs, size=12):
    top = 0
    for k, g in zip(xs, sub):
        v = res[res.group == g][col].to_numpy()
        axis.bar(k, v.mean(), width=0.6, color=COLOURS[g], alpha=0.35, edgecolor=COLOURS[g], lw=1)
        if len(v) > 1:
            axis.errorbar(k, v.mean(), yerr=v.std(ddof=1), color=INK, capsize=3, lw=0.9)
        axis.scatter(k + rng.uniform(-0.12, 0.12, len(v)), v, s=size, color=COLOURS[g],
                     edgecolor="white", lw=0.5, zorder=3)
        top = max(top, v.mean() + (v.std(ddof=1) if len(v) > 1 else 0), v.max())
    return top


def bars(axis, col, title, inset=True):
    top = draw_bars(axis, col, groups, range(4))
    step = 0.13 * top
    levels = {("Aligned 1L", "Aligned 2L"): 0, ("Random 1L", "Random 2L"): 0,
              ("Aligned 1L", "Random 1L"): 1, ("Aligned 2L", "Random 2L"): 2}
    for (g1, g2), lev in levels.items():
        i, j = groups.index(g1), groups.index(g2)
        y = top * 1.06 + lev * step
        p = stats_df[(stats_df.col == col) & (stats_df.comparison == f"{g1} vs {g2}")].p_holm.iloc[0]
        axis.plot([i, i, j, j], [y, y + step * 0.2, y + step * 0.2, y], color=INK, lw=0.7)
        axis.text((i + j) / 2, y + step * 0.27, p_text(p), ha="center", va="bottom", fontsize=6.5)
    axis.set_ylim(0, top * 1.06 + 3 * step)
    axis.set_xticks(range(4), [g.replace(" ", "\n") for g in groups], fontsize=7.5)
    axis.set_ylabel(METRICS[col], fontsize=8)
    axis.yaxis.grid(True, color=GRID, lw=0.6); axis.set_axisbelow(True)
    axis.set_title(title, loc="left", fontsize=9)
    if inset:   # zoom on the random groups so 1L vs 2L is visible
        ins = axis.inset_axes([0.6, 0.34, 0.38, 0.3])
        t2 = draw_bars(ins, col, groups[2:], [0, 1], size=7)
        ins.set_ylim(0, t2 * 1.25); ins.set_xticks([0, 1], ["R 1L", "R 2L"], fontsize=6)
        ins.tick_params(labelsize=6); ins.set_title("random (zoom)", fontsize=6, pad=2)


bars(ax[1], "UTS_MPa", "(b) Tensile strength")
bars(ax[2], "modulus_MPa", "(c) Young's modulus")
bars(ax[3], "strain_at_Fmax_pct", "(d) Ultimate strain", inset=False)
bars(ax[4], "Fmax_per_width_N_per_mm", "(e) Force per width")
ax[5].axis("off")
for g in groups:
    n = int((res.group == g).sum())
    ax[5].plot([], [], color=COLOURS[g], lw=6, alpha=0.6, label=f"{g} (n = {n})")
ax[5].legend(frameon=False, loc="center", fontsize=8.5, title="Mat type", title_fontsize=9)
fig.tight_layout(h_pad=1.2, w_pad=1.0)
fig.savefig(os.path.join(HERE, OUTPUT_NAME + ".png"), dpi=300)
fig.savefig(os.path.join(HERE, OUTPUT_NAME + ".pdf"))
plt.show()

# ---------------- split figures: aligned vs random, one per layer number ----------------
def split_figure(layer):
    g_al, g_ra = f"Aligned {layer}", f"Random {layer}"
    pair = [g_al, g_ra]
    fig, ax = plt.subplots(2, 3, figsize=(7.4, 5.0))
    ax = ax.ravel()
    a = ax[0]
    for s, (g, eps, F, i0) in curves.items():
        if g in pair:
            a.plot(100 * eps[i0:], F[i0:] / (WIDTH_MM[s] * THICKNESS_MM[g]), color=COLOURS[g], lw=1.2)
    a.set_xlabel("Strain (%)"); a.set_ylabel("Stress (MPa)")
    a.set_xlim(0, None); a.set_ylim(0, None)
    a.yaxis.grid(True, color=GRID, lw=0.6); a.set_axisbelow(True)
    a.set_title("(a) Stress-strain curves", loc="left", fontsize=9)
    ins = a.inset_axes([0.63, 0.55, 0.36, 0.38])
    for s, (g, eps, F, i0) in curves.items():
        if g == g_ra:
            ins.plot(100 * eps[i0:], F[i0:] / (WIDTH_MM[s] * THICKNESS_MM[g]), color=COLOURS[g], lw=0.9)
    ins.set_title("random only", fontsize=6.5, pad=2); ins.tick_params(labelsize=6)
    ins.set_xlim(0, None); ins.set_ylim(0, None)

    panels = [("UTS_MPa", "(b) Tensile strength", "{:.2f}"), ("modulus_MPa", "(c) Young's modulus", "{:.1f}"),
              ("strain_at_Fmax_pct", "(d) Ultimate strain", "{:.0f}"),
              ("Fmax_per_width_N_per_mm", "(e) Force per width", "{:.3f}")]
    for axis, (col, title, fmt) in zip(ax[1:5], panels):
        top = 0
        for k, g in enumerate(pair):
            v = res[res.group == g][col].to_numpy()
            sd = v.std(ddof=1) if len(v) > 1 else 0
            axis.bar(k, v.mean(), width=0.55, color=COLOURS[g], alpha=0.35, edgecolor=COLOURS[g], lw=1)
            axis.errorbar(k, v.mean(), yerr=sd, color=INK, capsize=3, lw=0.9)
            axis.scatter(k + rng.uniform(-0.1, 0.1, len(v)), v, s=14, color=COLOURS[g],
                         edgecolor="white", lw=0.5, zorder=3)
            top = max(top, v.mean() + sd, v.max())
        for k, g in enumerate(pair):   # mean value written above each bar so small bars stay readable
            v = res[res.group == g][col].to_numpy()
            sd = v.std(ddof=1) if len(v) > 1 else 0
            axis.text(k, max(v.mean() + sd, v.max()) + 0.03 * top, fmt.format(v.mean()),
                      ha="center", va="bottom", fontsize=7, color=INK2)
        y = top * 1.18
        p = stats_df[(stats_df.col == col) & (stats_df.comparison == f"{g_al} vs {g_ra}")].p_holm.iloc[0]
        axis.plot([0, 0, 1, 1], [y, y + 0.04 * top, y + 0.04 * top, y], color=INK, lw=0.7)
        axis.text(0.5, y + 0.06 * top, p_text(p), ha="center", va="bottom", fontsize=7)
        axis.set_ylim(0, top * 1.38)
        axis.set_xlim(-0.6, 1.6)
        axis.set_xticks([0, 1], ["Aligned", "Random"], fontsize=8)
        axis.set_ylabel(METRICS[col], fontsize=8)
        axis.yaxis.grid(True, color=GRID, lw=0.6); axis.set_axisbelow(True)
        axis.set_title(title, loc="left", fontsize=9)
    ax[5].axis("off")
    for g in pair:
        n = int((res.group == g).sum())
        ax[5].plot([], [], color=COLOURS[g], lw=6, alpha=0.6, label=f"{g.split()[0]} (n = {n})")
    name = "single layer" if layer == "1L" else "double layer"
    ax[5].legend(frameon=False, loc="center", fontsize=8.5, title=f"PHBV mat, {name}", title_fontsize=9)
    fig.tight_layout(h_pad=1.2, w_pad=1.0)
    out = f"tensile_figure_{layer}"
    fig.savefig(os.path.join(HERE, out + ".png"), dpi=300)
    fig.savefig(os.path.join(HERE, out + ".pdf"))
    plt.show()


split_figure("1L")
split_figure("2L")

# ------------------------------ print summary ------------------------------
print("\nPER SAMPLE")
cols = ["group", "file", "sheet", "width_mm", "gauge_length_mm", "Fmax_N", "Fmax_per_width_N_per_mm",
        "stiffness_per_width_N_per_mm", "strain_at_Fmax_pct", "thickness_um", "UTS_MPa", "modulus_MPa"]
print(res[cols].round(3).to_string())
print("\nNot used:")
for s, why in EXCLUDED.items():
    print(f"  {s}: {why}")
for title, r_, st_ in [("MAIN ANALYSIS", res, stats_df), ("SENSITIVITY (03 and 01-2 added back)", res_all, stats_all)]:
    print(f"\n===== {title} =====")
    for col, label in METRICS.items():
        print(f"  {label}: " + "; ".join(
            f"{g} {r_[r_.group == g][col].mean():.3f} ± {r_[r_.group == g][col].std(ddof=1):.3f} (n={int((r_.group == g).sum())})"
            for g in groups))
    for _, r in st_.iterrows():
        print(f"    {r.metric} - {r.comparison}: p = {r.p:.3f} (Holm {r.p_holm:.3f})"
              f"{' *' if r.significant else ''}; ratio {r.ratio_2_over_1:.2f}x")
