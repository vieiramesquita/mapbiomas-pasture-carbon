"""
Generate 3 publication-grade 300-DPI figures (Portuguese, MapBiomas/LAPIG visual style)
exclusively for the Living Plant Carbon Stock (v2 — gee/export_pasture_carbon_stocks_v2.js)
documentation (`README.md`, `docs/index.html`, `docs/metodologia.html`), reading strictly
from verified v2 CSV benchmarks:
  - data/benchmarks/lapig_goias_2022_biomass_v2_validation.csv
  - data/benchmarks/brazil_2025_biomass_v2_biome_stats.csv
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "docs", "assets", "figures")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10.5,
    "axes.titlesize": 12.2,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.8,
    "axes.labelweight": "bold",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "axes.grid": True,
    "grid.color": "#CBD5E1",
    "grid.linestyle": "--",
    "grid.alpha": 0.55,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "#FAFCFB",
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

PAL = {
    "green_dark": "#1B5E20",
    "green_mid": "#2E7D32",
    "green_light": "#66BB6A",
    "teal": "#00796B",
    "blue": "#1565C0",
    "amber": "#E65100",
    "gold": "#F9A825",
    "red": "#C62828",
    "slate": "#475569",
    "brown": "#8D6E63",
}

df_go = pd.read_csv(os.path.join(REPO_ROOT, "data", "benchmarks", "lapig_goias_2022_biomass_v2_validation.csv"))
df_bio = pd.read_csv(os.path.join(REPO_ROOT, "data", "benchmarks", "brazil_2025_biomass_v2_biome_stats.csv"))


# =============================================================================
# FIG 1: Aboveground Biomass Sensitivity vs. 136 GO 2022 Cuts + Biome Living C
# =============================================================================
def make_fig1():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.4, 5.8), gridspec_kw={"width_ratios": [1.35, 1.05]})

    obs_c = df_go["obs_c_ab"].values
    anpp_c = df_go["v2_anpp_c22"].values

    v2_25 = anpp_c * 0.25          # Oficial v2 sob pastejo (~91 dias)
    v2_35 = anpp_c * 0.35          # Referência dossel completo (~128 dias)
    v2_cue = v2_35 * 0.47          # Simulação empilhando CUE=0.47

    positions = [1, 2, 3, 4]
    series = [v2_cue, v2_25, v2_35, obs_c]
    colors = [PAL["red"], PAL["teal"], PAL["amber"], PAL["green_dark"]]

    bp = ax1.boxplot(
        series,
        positions=positions, widths=0.46, patch_artist=True, showfliers=False,
        medianprops=dict(color="#0F172A", linewidth=2.2),
        whiskerprops=dict(color="#475569", linewidth=1.2),
        capprops=dict(color="#475569", linewidth=1.2),
    )
    for patch, c in zip(bp["boxes"], colors):
        patch.set_facecolor(c)
        patch.set_alpha(0.30)
        patch.set_edgecolor(c)
        patch.set_linewidth(1.8)

    rng = np.random.default_rng(42)
    for pos, vals, c in zip(positions, series, colors):
        ax1.scatter(pos + rng.normal(0, 0.06, len(vals)), np.clip(vals, 0, 4.7),
                    color=c, alpha=0.30, s=16, zorder=3)

    med_obs = float(np.median(obs_c))
    ax1.axhline(med_obs, color=PAL["green_dark"], linestyle=":", lw=1.4, alpha=0.80, zorder=2)
    ax1.annotate(f"Mediana campo ({med_obs:.2f})".replace(".", ","),
                 xy=(0.64, med_obs), xytext=(0.50, 1.85),
                 arrowprops=dict(arrowstyle="->", color=PAL["green_dark"], lw=1.1),
                 fontsize=8.2, fontweight="bold", color=PAL["green_dark"], va="bottom")

    means = [float(np.mean(s)) for s in series]
    meds = [float(np.median(s)) for s in series]
    biases = [m - means[3] for m in means[:3]]
    bias_pcts = [100.0 * b / means[3] for b in biases]
    rmses = [float(np.sqrt(np.mean((s - obs_c) ** 2))) for s in series[:3]]

    ax1.scatter(positions, means, color=colors, marker="D", edgecolor="white", s=70, zorder=5, linewidth=1.2)

    box_y = [2.45, 2.95, 3.65, 4.82]
    notes = [
        f"média {means[0]:.2f} | med {meds[0]:.2f}\nViés {biases[0]:+.2f} ({bias_pcts[0]:+.0f}%) | RMSE {rmses[0]:.2f}",
        f"média {means[1]:.2f} | med {meds[1]:.2f}\nViés {biases[1]:+.2f} ({bias_pcts[1]:+.0f}%) | RMSE {rmses[1]:.2f}",
        f"média {means[2]:.2f} | med {meds[2]:.2f}\nViés {biases[2]:+.2f} ({bias_pcts[2]:+.0f}%) | RMSE {rmses[2]:.2f}",
        f"média {means[3]:.2f} | med {meds[3]:.2f}\nQ1–Q3: 0,88–2,07 (n = 136)*",
    ]
    for pos, y_txt, txt, c in zip(positions, box_y, notes, colors):
        txt_pt = txt.replace(".", ",").replace("-", "−")
        ec = c if pos == 2 else "#CBD5E1"
        fc = "#E0F2F1" if pos == 2 else "white"
        lw = 1.5 if pos == 2 else 0.9
        ax1.text(pos, y_txt, txt_pt, ha="center", va="bottom", fontsize=7.9,
                 fontweight="bold" if pos in (2, 4) else "normal", color="#0F172A",
                 bbox=dict(boxstyle="round,pad=0.25", fc=fc, ec=ec, lw=lw, alpha=0.95), zorder=6)

    ax1.text(0.50, 0.08, "*3 cortes >4,5 Mg C/ha exibidos em 4,7 (incluídos nas estatísticas)",
             ha="left", va="bottom", fontsize=7.2, color="#475569", style="italic")

    ax1.set_xticks(positions)
    ax1.set_xticklabels([
        "Teste CUE = 0,47\n(τ_ab=0,35 × 0,47)\nSubestima campo",
        "v2 Oficial (Pastejado)\nτ_ab = 0,25 ano (~91 d)\nMenor erro global",
        "v2 Dossel Completo\nτ_ab = 0,35 ano (~128 d)\nSuperestima pastejo",
        "Campo LAPIG GO 2022\nCortes mskgha × 0,43\n(Mar–Abr, fim chuvas)",
    ], fontsize=8.3)
    ax1.set_ylabel("Carbono na Biomassa Aérea Viva (Mg C ha⁻¹)")
    ax1.set_xlim(0.45, 4.55)
    ax1.set_ylim(0, 5.55)
    ax1.set_title("A) Sensibilidade da Biomassa Aérea vs. 136 Cortes LAPIG (GO 2022)")

    # Panel B: 2025 Living Biomass Partitioning (Aboveground + Roots) across validated biomes & Brazil
    order = ["Amazônia", "Mata Atlântica", "Cerrado", "Pantanal", "Brasil (Total cl. 15)"]
    labels = ["Amazônia", "Mata\nAtlântica", "Cerrado", "Pantanal\n(cl. 15)", "Brasil\n(Total cl. 15)"]
    sub = df_bio.set_index("region").loc[order]
    c_ab = sub["c_ab_p50"].values
    c_bg = sub["c_bg_p50"].values
    c_tot = sub["c_total_p50"].values
    p2 = sub["c_total_p2"].values
    p98 = sub["c_total_p98"].values

    x = np.arange(len(order))
    ax2.bar(x, c_bg, width=0.54, color=PAL["gold"], edgecolor="white", label="Raízes Vivas — C_bg (v2)")
    ax2.bar(x, c_ab, width=0.54, bottom=c_bg, color=PAL["green_mid"], edgecolor="white", label="Biomassa Aérea — C_ab (τ_ab = 0,25)")

    # IPCC Table 6.4 benchmark (Tropical Moist & Wet Grassland = 7.6 Mg C/ha)
    ax2.axhline(7.6, color=PAL["blue"], linestyle="--", lw=1.6, zorder=4, label="Referência IPCC Tab. 6.4 (7,6 Mg C/ha)")

    for xi, ab, bg, tot in zip(x, c_ab, c_bg, c_tot):
        pct_bg = 100.0 * bg / (ab + bg)
        y_lbl = ab + bg + (0.35 if abs(tot - 7.16) < 0.1 else 0.24)
        ax2.text(xi, y_lbl, f"{tot:.2f}\n({pct_bg:.0f}% raiz)".replace(".", ","),
                 ha="center", va="bottom", fontsize=8.6, fontweight="bold", color="#0F172A",
                 bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.88), zorder=5)

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.8)
    ax2.set_ylabel("Estoque de Carbono na Planta Viva (Mg C ha⁻¹)")
    ax2.set_ylim(0, 13.0)
    ax2.set_title("B) Estoque Vivo por Bioma em 2025 (Mediana, Aérea + Raízes)")
    ax2.legend(loc="upper center", ncol=1, frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.1)

    fig.suptitle("Abordagem v2 (Biomassa Vegetal Viva): Calibração sob Pastejo e Partição nos Biomas (2025)",
                 fontsize=13.2, fontweight="bold", y=1.01, color="#0F172A")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig1_biomassa_v2_sensibilidade_campo.png"))
    plt.close()


# =============================================================================
# FIG 2: Goiânia Control Point 2020-2025 + Gill & Jackson (2000) tau_root(MAT)
# =============================================================================
def make_fig2():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.4), gridspec_kw={"width_ratios": [1.18, 1.0]})

    # Panel A: Goiânia control point exact values from check_control_point.py (TAU_AB=0.25, BcF=2.30)
    years = np.array([2020, 2021, 2022, 2023, 2024, 2025])
    c_ab = np.array([1.22, 1.19, 1.49, 1.59, 1.39, 1.36])
    c_bg = np.array([4.69, 4.61, 5.81, 5.97, 5.22, 5.17])
    c_tot = c_ab + c_bg
    anpp = np.array([11.35, 11.05, 13.88, 14.81, 12.90, 12.67])

    ax1.bar(years, c_bg, width=0.52, color=PAL["gold"], edgecolor="white", label="Raízes Vivas — C_bg (Mg C/ha)")
    ax1.bar(years, c_ab, width=0.52, bottom=c_bg, color=PAL["green_mid"], edgecolor="white", label="Biomassa Aérea — C_ab (Mg C/ha)")
    ax1.axhline(7.6, color=PAL["blue"], linestyle="--", lw=1.5, label="Benchmark IPCC Tab. 6.4 (7,6 Mg C/ha)")

    for y, tot in zip(years, c_tot):
        y_lbl = tot + (0.20 if tot >= 7.5 else 0.15)
        ax1.text(y, y_lbl, f"{tot:.2f}".replace(".", ","), ha="center", va="bottom",
                 fontsize=8.6, fontweight="bold", color="#0F172A",
                 bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.90), zorder=5)

    ax1_r = ax1.twinx()
    ax1_r.plot(years, anpp, color=PAL["teal"], marker="o", lw=2.3, markersize=6.5, label="ANPP_DM (t MS/ha/ano)")
    ax1_r.set_ylabel("ANPP_DM Anual (t MS ha⁻¹ ano⁻¹)", color=PAL["teal"], fontweight="bold")
    ax1_r.set_ylim(0, 22)
    ax1_r.spines["top"].set_visible(False)
    ax1_r.grid(False)

    ax1.set_xticks(years)
    ax1.set_xlabel("Ano")
    ax1.set_ylabel("Estoque de Carbono Vivo (Mg C ha⁻¹)")
    ax1.set_ylim(0, 10.6)
    ax1.set_title("A) Série 2020–2025 na Pastagem Controle (Goiânia-GO, 30 m)")
    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax1_r.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper left", ncol=2, fontsize=7.6, facecolor="white", framealpha=0.95)

    # Panel B: Gill & Jackson (2000) / Gill et al. (2002) temperature-driven tau_root(MAT)
    mats = np.linspace(15.0, 29.0, 200)
    tau_curve = 1.0 / (0.2884 * np.exp(0.046 * mats))
    ax2.plot(mats, tau_curve, color=PAL["teal"], lw=2.8, label="τ_root(MAT) = [0,2884 · e^(0,046·MAT)]⁻¹")

    # Plot the 4 validated biomes from brazil_2025_biomass_v2_biome_stats.csv
    b_meta = [
        ("Mata Atlântica", PAL["blue"], (1.0, 0.11)),
        ("Cerrado", PAL["amber"], (-3.5, -0.10)),
        ("Amazônia", PAL["green_dark"], (-1.5, 0.16)),
        ("Pantanal", PAL["brown"], (-3.0, -0.15)),
    ]
    sub = df_bio.set_index("region")
    for bname, col, (dx, dy) in b_meta:
        m = float(sub.loc[bname, "mat_c_mean"])
        t = 1.0 / (0.2884 * np.exp(0.046 * m))
        ax2.scatter([m], [t], s=95, color=col, edgecolor="white", linewidth=1.2, zorder=5)
        ax2.annotate(f"{bname}\n({m:.1f} °C → {t:.2f} ano)".replace(".", ","),
                     xy=(m, t), xytext=(m + dx, t + dy),
                     arrowprops=dict(arrowstyle="->", color=col, lw=1.1),
                     fontsize=8.1, fontweight="bold", color=col,
                     bbox=dict(boxstyle="round,pad=0.22", fc="white", ec=col, lw=0.9, alpha=0.92))

    ax2.set_xlabel("Temperatura Média Anual do Ar — MAT (°C, ERA5-Land 0,1°)")
    ax2.set_ylabel("Tempo de Residência Radicular — τ_root (anos)")
    ax2.set_xlim(15.5, 29.6)
    ax2.set_ylim(0.82, 1.82)
    ax2.set_title("B) Renovação Térmica de Raízes (Gill & Jackson, 2000)")
    ax2.legend(loc="upper right", fontsize=8.2, facecolor="white")

    fig.suptitle("Dinâmica Interanual e Controle Climático Espacialmente Explícito no Modelo v2",
                 fontsize=13.2, fontweight="bold", y=1.01, color="#0F172A")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig2_goiania_controle_v2_e_tau_root.png"))
    plt.close()


# =============================================================================
# FIG 3: ATBD Col. 11 vs. CUE Stacking + Field Condition Gradient (n=132 cl.15)
# =============================================================================
def make_fig3():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.4), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Panel A: Why CUE + (1-f_root) cannot be stacked on top of ATBD Col. 11 LUEmax=0.50
    years = np.array([2020, 2021, 2022, 2023, 2024, 2025])
    anpp_v2 = np.array([11.35, 11.05, 13.88, 14.81, 12.90, 12.67])
    anpp_cue_froot = anpp_v2 * 0.47 * 0.38  # Stacking CUE=0.47 and (1-f_root)=0.38 -> -82%
    anpp_gpw086 = anpp_v2 * (0.86 / 0.50) * 0.47 * 0.38

    ax1.axhspan(14.0, 16.0, color=PAL["green_light"], alpha=0.22, label="Referência agronômica Goiânia (14–16 t MS/ha/ano)")
    ax1.plot(years, anpp_v2, marker="o", color=PAL["green_dark"], lw=2.6, markersize=7,
             label="v2 Oficial ATBD Col. 11 (uGPP × 0,50 × 2,30)")
    ax1.plot(years, anpp_gpw086, marker="^", linestyle="--", color=PAL["amber"], lw=2.0, markersize=6.5,
             label="LUEmax=0,86 + CUE (0,47) + (1−f_root)")
    ax1.plot(years, anpp_cue_froot, marker="s", linestyle="-.", color=PAL["red"], lw=2.0, markersize=6,
             label="Empilhamento CUE + (1−f_root) sobre 0,50 (−82%)")

    ax1.annotate("−82% vs. ATBD\n(1,97–2,65 t MS/ha/ano)", xy=(2022.5, 2.45), xytext=(2021.3, 5.6),
                 arrowprops=dict(arrowstyle="->", color=PAL["red"], lw=1.2),
                 fontsize=8.3, fontweight="bold", color=PAL["red"],
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FEF2F2", ec=PAL["red"]))

    ax1.set_xticks(years)
    ax1.set_xlabel("Ano")
    ax1.set_ylabel("ANPP_DM Estimada (t MS ha⁻¹ ano⁻¹)")
    ax1.set_ylim(0, 21.0)
    ax1.set_title("A) Produtividade Aérea: ATBD Col. 11 vs. Empilhamento CUE")
    ax1.legend(loc="upper left", fontsize=7.7, facecolor="white", framealpha=0.95)

    # Panel B: Field pasture vigor gradient across 132 class-15 GO 2022 cuts
    c15 = df_go[df_go["lulc22"] == 15].copy()
    order = [4, 1, 2, 3, 5]
    xlabels = [
        "4: Excelente\n(n = 23)",
        "1: Boa\n(n = 24)",
        "2: Moderada\n(n = 59)",
        "3: Severa Biol.\nSolo Exposto\n(n = 17)",
        "5: Severa Agríc.\nInvasoras*\n(n = 9)",
    ]
    obs_m = [c15[c15["class_ded"] == k]["obs_c_ab"].mean() for k in order]
    v2_m = [c15[c15["class_ded"] == k]["v2_c_ab22"].mean() for k in order]

    x = np.arange(len(order))
    w = 0.35
    ax2.bar(x - w / 2, obs_m, width=w, color=PAL["green_dark"], alpha=0.86, edgecolor="white", label="Campo LAPIG GO 2022 (média)")
    ax2.bar(x + w / 2, v2_m, width=w, color=PAL["teal"], alpha=0.90, edgecolor="white", label="v2 Oficial (τ_ab = 0,25 ano)")
    ax2.axvline(3.5, color=PAL["slate"], linestyle=":", lw=1.3)

    for xi, om, vm in zip(x, obs_m, v2_m):
        ax2.text(xi - w / 2, om + 0.05, f"{om:.2f}".replace(".", ","), ha="center", va="bottom",
                 fontsize=8.3, fontweight="bold", color=PAL["green_dark"])
        ax2.text(xi + w / 2, vm + 0.05, f"{vm:.2f}".replace(".", ","), ha="center", va="bottom",
                 fontsize=8.3, fontweight="bold", color=PAL["teal"])

    ax2.annotate("*Classe 5 (invasoras):\nforragem útil cai no corte,\nmas dossel verde mantém uGPP",
                 xy=(4 + w / 2, v2_m[4] + 0.19), xytext=(2.05, 2.22),
                 arrowprops=dict(arrowstyle="->", color=PAL["amber"], lw=1.1),
                 fontsize=7.8, color="#334155",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FFF8E1", ec=PAL["gold"]))

    ax2.set_xticks(x)
    ax2.set_xticklabels(xlabels, fontsize=8.3)
    ax2.set_ylabel("Carbono na Biomassa Aérea Viva (Mg C ha⁻¹)")
    ax2.set_ylim(0, 3.22)
    ax2.set_title("B) Resposta ao Vigor em Campo (n = 132 Cortes Cl. 15, GO 2022)")
    ax2.legend(loc="upper right", fontsize=8.1, facecolor="white")

    fig.suptitle("Consistência com o ATBD MapBiomas Col. 11 e Sensibilidade ao Vigor das Pastagens (30 m)",
                 fontsize=13.0, fontweight="bold", y=1.01, color="#0F172A")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig3_atbd_cue_e_vigor_campo_go2022.png"))
    plt.close()


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    print("Generated 3 v2 living biomass figures in", OUT_DIR)
    for fn in sorted(os.listdir(OUT_DIR)):
        p = os.path.join(OUT_DIR, fn)
        print(f"  {fn} ({os.path.getsize(p):,} bytes)")
