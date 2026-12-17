"""
Generate 4 publication-grade 300-DPI figures (Portuguese, MapBiomas/LAPIG visual style)
exclusively for MapBiomas Carbono — Coleção 1 Beta (Biomassa Vegetal Viva de Pastagens;
gee/export_pasture_carbon_stocks_v2.js) documentation (`README.md`, `docs/index.html`,
`docs/metodologia.html`) and presentation, reading strictly from verified CSV benchmarks:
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
    v2_30 = anpp_c * 0.30          # Teste intermediário (~110 dias)
    v2_35 = anpp_c * 0.35          # Referência dossel completo (~128 dias)

    positions = [1, 2, 3, 4]
    series = [v2_25, v2_30, v2_35, obs_c]
    colors = [PAL["teal"], PAL["blue"], PAL["amber"], PAL["green_dark"]]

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
                 xy=(0.56, med_obs), xytext=(0.48, 0.56),
                 arrowprops=dict(arrowstyle="->", color=PAL["green_dark"], lw=1.1),
                 fontsize=8.0, fontweight="bold", color=PAL["green_dark"], va="top")

    means = [float(np.mean(s)) for s in series]
    meds = [float(np.median(s)) for s in series]
    biases = [m - means[3] for m in means[:3]]
    bias_pcts = [100.0 * b / means[3] for b in biases]
    rmses = [float(np.sqrt(np.mean((s - obs_c) ** 2))) for s in series[:3]]

    ax1.scatter(positions, means, color=colors, marker="D", edgecolor="white", s=70, zorder=5, linewidth=1.2)

    box_y = [2.62, 3.22, 3.85, 4.82]
    notes = [
        f"média {means[0]:.2f} | med {meds[0]:.2f}\nViés {biases[0]:+.2f} ({bias_pcts[0]:+.0f}%) | RMSE {rmses[0]:.2f}",
        f"média {means[1]:.2f} | med {meds[1]:.2f}\nViés {biases[1]:+.2f} ({bias_pcts[1]:+.0f}%) | RMSE {rmses[1]:.2f}",
        f"média {means[2]:.2f} | med {meds[2]:.2f}\nViés {biases[2]:+.2f} ({bias_pcts[2]:+.0f}%) | RMSE {rmses[2]:.2f}",
        f"média {means[3]:.2f} | med {meds[3]:.2f}\nQ1–Q3: 0,88–2,07 (n = 136)*",
    ]
    for pos, y_txt, txt, c in zip(positions, box_y, notes, colors):
        txt_pt = txt.replace(".", ",").replace("-", "−")
        ec = c if pos == 1 else "#CBD5E1"
        fc = "#E0F2F1" if pos == 1 else "white"
        lw = 1.5 if pos == 1 else 0.9
        ax1.text(pos, y_txt, txt_pt, ha="center", va="bottom", fontsize=7.9,
                 fontweight="bold" if pos in (1, 4) else "normal", color="#0F172A",
                 bbox=dict(boxstyle="round,pad=0.25", fc=fc, ec=ec, lw=lw, alpha=0.95), zorder=6)

    ax1.text(0.50, 0.08, "*3 amostras >4,5 Mg C/ha exibidas em 4,7 (incluídas nas estatísticas)",
             ha="left", va="bottom", fontsize=7.2, color="#475569", style="italic")

    ax1.set_xticks(positions)
    ax1.set_xticklabels([
        "MapBiomas Carbono\nColeção 1 Beta\nτ_ab = 0,25 ano (~91 d)",
        "Cenário Intermediário\nτ_ab = 0,30 ano (~110 d)\nSuperestima mediana",
        "Cenário Dossel Pleno\nτ_ab = 0,35 ano (~128 d)\nSuperestima pastejo",
        "Campo Goiás 2022\nTeles et al. (2025)\n(Mar–Abr, fim chuvas)",
    ], fontsize=8.1)
    ax1.set_ylabel("Carbono na Biomassa Aérea Viva (Mg C ha⁻¹)")
    ax1.set_xlim(0.45, 4.55)
    ax1.set_ylim(0, 5.55)
    ax1.set_title("A) Sensibilidade da Biomassa Aérea vs. 136 Amostras de Campo (Goiás 2022)")

    # Panel B: 2025 Living Biomass Partitioning (Aboveground + Roots) across 5 Pasture Biomes & Brazil
    order = ["Amazônia", "Mata Atlântica", "Cerrado", "Caatinga", "Pantanal", "Brasil (Total cl. 15)"]
    labels = ["Amazônia", "Mata\nAtlântica", "Cerrado", "Caatinga", "Pantanal", "Brasil"]
    sub = df_bio.set_index("region").loc[order]
    c_ab = sub["c_ab_p50"].values
    c_bg = sub["c_bg_p50"].values
    c_tot = sub["c_total_p50"].values
    p2 = sub["c_total_p2"].values
    p98 = sub["c_total_p98"].values

    x = np.arange(len(order))
    ax2.bar(x, c_bg, width=0.56, color=PAL["gold"], edgecolor="white", label="Raízes Vivas — C_bg (Col. 1 Beta)")
    ax2.bar(x, c_ab, width=0.56, bottom=c_bg, color=PAL["green_mid"], edgecolor="white", label="Biomassa Aérea — C_ab (τ_ab = 0,25)")

    # IPCC Table 6.4 benchmark (Tropical Moist & Wet Grassland = 7.6 Mg C/ha)
    ax2.axhline(7.6, color=PAL["blue"], linestyle="--", lw=1.6, zorder=4, label="Referência IPCC Tab. 6.4 (7,6 Mg C/ha)")

    for xi, ab, bg, tot in zip(x, c_ab, c_bg, c_tot):
        pct_bg = 100.0 * bg / tot
        y_lbl = ab + bg + (0.58 if abs(tot - 7.16) < 0.1 else 0.24)
        ax2.text(xi, y_lbl, f"{tot:.2f}\n({pct_bg:.0f}% raiz)".replace(".", ","),
                 ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#0F172A",
                 bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.88), zorder=5)

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.4)
    ax2.set_ylabel("Estoque de Carbono na Planta Viva (Mg C ha⁻¹)")
    ax2.set_ylim(0, 13.2)
    ax2.set_title("B) Estoque Vivo por Bioma em 2025 (Mediana, Aérea + Raízes)")
    ax2.legend(loc="upper center", ncol=1, frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.0)

    fig.suptitle("MapBiomas Carbono — Coleção 1 Beta: Calibração sob Pastejo e Partição nos Biomas (2025)",
                 fontsize=13.0, fontweight="bold", y=1.01, color="#0F172A")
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
    ax1.set_title("A) Série 2020–2025 na Pastagem Controle (Goiânia, Goiás · 30 m)")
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

    fig.suptitle("MapBiomas Carbono — Coleção 1 Beta: Dinâmica Interanual e Controle Climático de Raízes",
                 fontsize=13.0, fontweight="bold", y=1.01, color="#0F172A")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig2_goiania_controle_v2_e_tau_root.png"))
    plt.close()


# =============================================================================
# FIG 3: ATBD Col. 11 Productivity (Goiânia) + Field Condition Gradient (n=132 cl.15)
# =============================================================================
def make_fig3():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.4), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Panel A: Official ATBD Col. 11 ANPP_DM in Goiânia (2020-2025) vs. agronomic reference band
    years = np.array([2020, 2021, 2022, 2023, 2024, 2025])
    anpp_v2 = np.array([11.35, 11.05, 13.88, 14.81, 12.90, 12.67])
    anpp_c = anpp_v2 * 0.43
    bnpp_c = anpp_c * (0.45 / 0.55)

    ax1.axhspan(14.0, 16.0, color=PAL["green_light"], alpha=0.22,
                label="Referência agronômica Goiânia (14–16 t MS/ha/ano)")
    ax1.bar(years, anpp_v2, width=0.52, color=PAL["teal"], alpha=0.82, edgecolor="white",
            label="ANPP_DM Oficial ATBD Col. 11 (uGPP × 0,50 × 2,30)")
    for y, v in zip(years, anpp_v2):
        ax1.text(y, v + 0.30, f"{v:.2f}".replace(".", ","), ha="center", va="bottom",
                 fontsize=8.6, fontweight="bold", color="#0F172A")

    ax1_r = ax1.twinx()
    ax1_r.plot(years, anpp_c, marker="o", color=PAL["green_dark"], lw=2.2, markersize=6,
               label="ANPP_C (Mg C/ha/ano)")
    ax1_r.plot(years, bnpp_c, marker="s", linestyle="--", color=PAL["amber"], lw=2.0, markersize=5.8,
               label="BNPP_C — Raízes (Mg C/ha/ano)")
    ax1_r.set_ylabel("Fluxo Anual de Carbono (Mg C ha⁻¹ ano⁻¹)", color=PAL["green_dark"], fontweight="bold")
    ax1_r.set_ylim(0, 10.5)
    ax1_r.spines["top"].set_visible(False)
    ax1_r.grid(False)

    ax1.set_xticks(years)
    ax1.set_xlabel("Ano")
    ax1.set_ylabel("Produtividade Aérea ANPP_DM (t MS ha⁻¹ ano⁻¹)")
    ax1.set_ylim(0, 21.5)
    ax1.set_title("A) Produtividade ATBD Col. 11 e Fluxos de C (Goiânia, Goiás)")
    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax1_r.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper left", fontsize=7.5, facecolor="white", framealpha=0.95)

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
    ax2.bar(x - w / 2, obs_m, width=w, color=PAL["green_dark"], alpha=0.86, edgecolor="white", label="Campo Goiás 2022 (Teles et al., 2025)")
    ax2.bar(x + w / 2, v2_m, width=w, color=PAL["teal"], alpha=0.90, edgecolor="white", label="MapBiomas Carbono — Col. 1 Beta (τ_ab = 0,25)")
    ax2.axvline(3.5, color=PAL["slate"], linestyle=":", lw=1.3)

    for xi, om, vm in zip(x, obs_m, v2_m):
        ax2.text(xi - w / 2, om + 0.05, f"{om:.2f}".replace(".", ","), ha="center", va="bottom",
                 fontsize=8.3, fontweight="bold", color=PAL["green_dark"])
        ax2.text(xi + w / 2, vm + 0.05, f"{vm:.2f}".replace(".", ","), ha="center", va="bottom",
                 fontsize=8.3, fontweight="bold", color=PAL["teal"])

    ax2.annotate("*Classe 5 (invasoras):\nforragem útil cai em campo,\nmas dossel verde mantém uGPP",
                 xy=(4 + w / 2, v2_m[4] + 0.19), xytext=(2.05, 2.22),
                 arrowprops=dict(arrowstyle="->", color=PAL["amber"], lw=1.1),
                 fontsize=7.8, color="#334155",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#FFF8E1", ec=PAL["gold"]))

    ax2.set_xticks(x)
    ax2.set_xticklabels(xlabels, fontsize=8.3)
    ax2.set_ylabel("Carbono na Biomassa Aérea Viva (Mg C ha⁻¹)")
    ax2.set_ylim(0, 3.22)
    ax2.set_title("B) Resposta ao Vigor em Campo (n = 132 Pastagem MapBiomas, Goiás 2022)")
    ax2.legend(loc="upper right", fontsize=8.1, facecolor="white")

    fig.suptitle("Produtividade Oficial do ATBD MapBiomas Col. 11 e Sensibilidade ao Vigor em Campo (30 m)",
                 fontsize=13.0, fontweight="bold", y=1.01, color="#0F172A")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig3_vigor_campo_e_produtividade_go2022.png"))
    plt.close()


# =============================================================================
# FIG 4: True 1:1 Scatter Plot — MapBiomas Carbono Col. 1 Beta vs. Field Cuts
#        Panel A: Clean scatter with Field & Modeled Median Lines
#        Panel B: 1:1 by Field Pasture Condition Class (Mean ± SE)
# =============================================================================
def _br(val, fmt=".2f"):
    return format(val, fmt).replace(".", ",").replace("-", "−")


def make_fig4():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 6.0))

    x_all = df_go["obs_c_ab"].values
    y_all = df_go["v2_c_ab22"].values
    med_x = float(np.median(x_all))
    med_y = float(np.median(y_all))
    mean_x = float(np.mean(x_all))
    mean_y = float(np.mean(y_all))
    r_p = float(np.corrcoef(x_all, y_all)[0, 1])
    rho_s = float(pd.Series(x_all).corr(pd.Series(y_all), method="spearman"))
    bias = float(np.mean(y_all - x_all))
    bias_pct = 100.0 * bias / mean_x
    mae = float(np.mean(np.abs(y_all - x_all)))
    rmse = float(np.sqrt(np.mean((y_all - x_all) ** 2)))

    class_styles = [
        (4, "4 — Excelente (alto vigor)", PAL["green_dark"], "o"),
        (1, "1 — Boa (sem degradação)", PAL["teal"], "s"),
        (2, "2 — Moderada", PAL["gold"], "^"),
        (3, "3 — Severa biol. (solo exposto)", PAL["red"], "D"),
        (5, "5 — Severa agríc. (invasoras)", PAL["amber"], "P"),
    ]

    # --- Panel A: Clean Point-by-Point 1:1 with Field & Modeled Median Lines ---
    lim_max = 4.65
    cap_x = 4.55
    grid_v = np.linspace(0, lim_max, 200)
    ax1.fill_between(grid_v, np.maximum(0, grid_v - 0.75), np.minimum(lim_max, grid_v + 0.75),
                     color="#ECEFF4", alpha=0.80, zorder=1)
    ax1.plot([0, lim_max], [0, lim_max], linestyle="--", color="#64748B", lw=1.25, zorder=2)

    ax1.text(3.68, 3.83, "Linha 1:1", rotation=45, ha="center", va="center",
             fontsize=8.6, color="#475569", fontweight="bold", zorder=3)
    ax1.text(3.82, 3.18, "±0,75 Mg C/ha (~1 MAE)", rotation=45, ha="center", va="center",
             fontsize=7.5, color="#94A3B8", zorder=3)

    in_range = x_all <= 4.5
    x_plot = np.where(in_range, x_all, cap_x)
    ax1.scatter(x_plot[in_range], y_all[in_range], s=36, color="#4A7C8C", alpha=0.58,
                edgecolors="white", linewidths=0.55, zorder=3)
    ax1.scatter(x_plot[~in_range], y_all[~in_range], s=40, facecolors="white",
                edgecolors="#4A7C8C", linewidths=1.25, zorder=4)

    # Vertical line: Field Median
    c_field = "#D97706"
    ax1.axvline(med_x, color=c_field, linestyle="-", lw=2.0, alpha=0.92, zorder=4)
    ax1.text(med_x + 0.08, 4.44, f"Mediana Campo\n{_br(med_x)} Mg C/ha",
             ha="left", va="top", fontsize=8.4, fontweight="bold", color="#B45309",
             bbox=dict(boxstyle="round,pad=0.30", fc="#FFFBEB", ec="#FCD34D", lw=0.9), zorder=6)

    # Horizontal line: Modeled Median (Col. 1 Beta)
    c_mod = PAL["green_dark"]
    ax1.axhline(med_y, color=c_mod, linestyle="-", lw=2.0, alpha=0.92, zorder=4)
    ax1.text(4.36, med_y + 0.14, f"Mediana Col. 1 Beta\n{_br(med_y)} Mg C/ha",
             ha="right", va="bottom", fontsize=8.4, fontweight="bold", color=c_mod,
             bbox=dict(boxstyle="round,pad=0.30", fc="#F0FDF4", ec="#86EFAC", lw=0.9), zorder=6)

    # Median intersection diamond
    ax1.scatter([med_x], [med_y], s=110, marker="D", color="#0F172A",
                edgecolors="white", linewidths=1.4, zorder=7)
    ax1.annotate(
        f"Interseção das medianas\n({_br(med_x)}; {_br(med_y)}) · Δ = +{_br(med_y - med_x)}",
        xy=(med_x + 0.04, med_y + 0.07), xytext=(1.45, 3.05),
        ha="left", va="center", fontsize=7.9, fontweight="bold", color="#1E293B",
        bbox=dict(boxstyle="round,pad=0.30", fc="white", ec="#CBD5E1", lw=0.9, alpha=0.96),
        arrowprops=dict(arrowstyle="-|>", mutation_scale=10.5, color="#334155", lw=1.1,
                        connectionstyle="arc3,rad=-0.18"),
        zorder=8
    )

    ax1.annotate("3 amostras >4,5 Mg C/ha\n(5,03; 5,15; 7,25) em 4,55*",
                 xy=(cap_x - 0.03, float(y_all[~in_range].mean()) - 0.04), xytext=(3.38, 0.98),
                 ha="center", va="center", fontsize=7.2, style="italic", color="#64748B",
                 arrowprops=dict(arrowstyle="-|>", mutation_scale=9.0, color="#94A3B8", lw=0.9,
                                 connectionstyle="arc3,rad=0.18"),
                 zorder=5)

    stats_txt = (
        f"n = {len(x_all)} amostras de campo (Goiás 2022 · Teles et al., 2025)\n"
        f"Mediana: {_br(med_y)} vs. {_br(med_x)} | Média: {_br(mean_y)} vs. {_br(mean_x)} Mg C/ha\n"
        f"Viés: {_br(bias, '+.2f')} ({_br(bias_pct, '+.1f')}%) | MAE: {_br(mae)} | RMSE: {_br(rmse)}"
    )
    ax1.text(4.52, 0.12, stats_txt, ha="right", va="bottom", fontsize=7.3, color="#1E293B",
             linespacing=1.42,
             bbox=dict(boxstyle="round,pad=0.36", fc="#F8FAFC", ec="#CBD5E1", lw=0.85), zorder=6)

    ax1.set_xlim(0, lim_max)
    ax1.set_ylim(0, lim_max)
    ax1.set_aspect("equal", adjustable="box")
    ax1.set_xticks([0, 1, 2, 3, 4])
    ax1.set_yticks([0, 1, 2, 3, 4])
    ax1.set_xlabel("Campo Goiás 2022 — Biomassa Aérea (Mg C ha⁻¹)")
    ax1.set_ylabel("MapBiomas Carbono — Col. 1 Beta (Mg C ha⁻¹)")
    ax1.set_title("A) Dispersão 1:1 com Retas de Mediana (136 Amostras de Campo)", pad=10)

    # --- Panel B: 1:1 by Field Pasture Condition Class (Mean ± SE, n=132 MapBiomas Pasture) ---
    c15 = df_go[df_go["lulc22"] == 15]
    lims_b = [0.55, 2.85]
    ax2.plot(lims_b, lims_b, "k--", lw=1.4, alpha=0.75, label="Linha 1:1 (perfeita)", zorder=2)
    ax2.fill_between(lims_b, [v - 0.35 for v in lims_b], [v + 0.35 for v in lims_b],
                     color="#CBD5E1", alpha=0.22, label="Faixa ±0,35 Mg C/ha", zorder=1)

    offsets = {
        4: (-0.38, 0.34),
        1: (0.14, 0.28),
        2: (0.18, -0.24),
        3: (-0.34, -0.34),
        5: (-0.12, 0.38),
    }
    short_names = {
        4: "Excelente\n(2,47; 1,56)",
        1: "Boa\n(1,56; 1,51)",
        2: "Moderada\n(1,54; 1,40)",
        3: "Severa Biol.\n(0,98; 1,26)",
        5: "Severa Agríc.*\n(0,88; 1,56)",
    }

    for k, lbl, col, mk in class_styles:
        g = c15[c15["class_ded"] == k]
        xm, ym = g["obs_c_ab"].mean(), g["v2_c_ab22"].mean()
        xse, yse = g["obs_c_ab"].std() / np.sqrt(len(g)), g["v2_c_ab22"].std() / np.sqrt(len(g))
        ax2.errorbar(xm, ym, xerr=xse, yerr=yse, fmt=mk, color=col, ecolor=col,
                     markersize=9.5, elinewidth=1.4, capsize=3.5, markeredgecolor="white",
                     markeredgewidth=0.9, zorder=5)
        dx, dy = offsets[k]
        ax2.annotate(short_names[k], xy=(xm, ym), xytext=(xm + dx, ym + dy),
                     arrowprops=dict(arrowstyle="->", color=col, lw=1.0),
                     fontsize=8.0, fontweight="bold", color=col,
                     bbox=dict(boxstyle="round,pad=0.22", fc="white", ec=col, lw=0.9, alpha=0.94), zorder=6)

    ax2.set_xlim(lims_b)
    ax2.set_ylim(lims_b)
    ax2.set_aspect("equal", adjustable="box")
    ax2.set_xlabel("Média Campo Goiás 2022 ± Erro Padrão (Mg C ha⁻¹)")
    ax2.set_ylabel("Média MapBiomas Carbono — Col. 1 Beta (Mg C ha⁻¹)")
    ax2.set_title("B) Dispersão 1:1 por Classe de Condição (n = 132 Pastagem)", pad=10)
    ax2.legend(loc="upper left", fontsize=8.0, facecolor="white", framealpha=0.94)

    note_b = (
        "Por que a dispersão horizontal é maior?\n"
        "• Campo: amostra instantânea em 1 dia (fim das chuvas)\n"
        "  captura piquetes recém-rapados até vedados.\n"
        "• Col. 1 Beta: média anual do pixel de 30 m (900 m²),\n"
        "  convergindo na média regional e por classe."
    )
    ax2.text(0.97, 0.04, note_b, transform=ax2.transAxes, ha="right", va="bottom",
             fontsize=7.5, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.30", fc="#FFF8E1", ec=PAL["gold"], lw=1.0), zorder=6)

    fig.suptitle("MapBiomas Carbono — Coleção 1 Beta (τ_ab = 0,25 ano) vs. 136 Amostras de Campo (Goiás 2022)",
                 fontsize=13.0, fontweight="bold", y=1.01, color="#0F172A")
    plt.tight_layout(w_pad=2.8)
    plt.savefig(os.path.join(OUT_DIR, "fig4_dispersao_1a1_v2_vs_campo_go2022.png"))
    plt.close()


def make_fig4_panelA_workshop():
    """Standalone clean 1:1 scatter with Field & Modeled Median Lines (no 'A)' prefix) for Workshop Slide 41."""
    fig, ax1 = plt.subplots(figsize=(6.8, 6.2))

    x_all = df_go["obs_c_ab"].values
    y_all = df_go["v2_c_ab22"].values
    med_x = float(np.median(x_all))
    med_y = float(np.median(y_all))
    mean_x = float(np.mean(x_all))
    mean_y = float(np.mean(y_all))
    bias = float(np.mean(y_all - x_all))
    bias_pct = 100.0 * bias / mean_x
    mae = float(np.mean(np.abs(y_all - x_all)))
    rmse = float(np.sqrt(np.mean((y_all - x_all) ** 2)))

    lim_max = 4.65
    cap_x = 4.55
    grid_v = np.linspace(0, lim_max, 200)
    ax1.fill_between(grid_v, np.maximum(0, grid_v - 0.75), np.minimum(lim_max, grid_v + 0.75),
                     color="#ECEFF4", alpha=0.80, zorder=1)
    ax1.plot([0, lim_max], [0, lim_max], linestyle="--", color="#64748B", lw=1.35, zorder=2)

    ax1.text(3.68, 3.84, "Linha 1:1", rotation=45, ha="center", va="center",
             fontsize=9.2, color="#475569", fontweight="bold", zorder=3)
    ax1.text(3.82, 3.16, "±0,75 Mg C/ha (~1 MAE)", rotation=45, ha="center", va="center",
             fontsize=8.0, color="#94A3B8", zorder=3)

    in_range = x_all <= 4.5
    x_plot = np.where(in_range, x_all, cap_x)
    ax1.scatter(x_plot[in_range], y_all[in_range], s=42, color="#4A7C8C", alpha=0.60,
                edgecolors="white", linewidths=0.6, zorder=3)
    ax1.scatter(x_plot[~in_range], y_all[~in_range], s=46, facecolors="white",
                edgecolors="#4A7C8C", linewidths=1.3, zorder=4)

    c_field = "#D97706"
    ax1.axvline(med_x, color=c_field, linestyle="-", lw=2.2, alpha=0.92, zorder=4)
    ax1.text(med_x + 0.08, 4.44, f"Mediana Campo\n{_br(med_x)} Mg C/ha",
             ha="left", va="top", fontsize=9.0, fontweight="bold", color="#B45309",
             bbox=dict(boxstyle="round,pad=0.32", fc="#FFFBEB", ec="#FCD34D", lw=1.0), zorder=6)

    c_mod = PAL["green_dark"]
    ax1.axhline(med_y, color=c_mod, linestyle="-", lw=2.2, alpha=0.92, zorder=4)
    ax1.text(4.36, med_y + 0.14, f"Mediana Col. 1 Beta\n{_br(med_y)} Mg C/ha",
             ha="right", va="bottom", fontsize=9.0, fontweight="bold", color=c_mod,
             bbox=dict(boxstyle="round,pad=0.32", fc="#F0FDF4", ec="#86EFAC", lw=1.0), zorder=6)

    ax1.scatter([med_x], [med_y], s=120, marker="D", color="#0F172A",
                edgecolors="white", linewidths=1.5, zorder=7)
    ax1.annotate(
        f"Interseção das medianas\n({_br(med_x)}; {_br(med_y)}) · Δ = +{_br(med_y - med_x)}",
        xy=(med_x + 0.04, med_y + 0.07), xytext=(1.45, 3.05),
        ha="left", va="center", fontsize=8.4, fontweight="bold", color="#1E293B",
        bbox=dict(boxstyle="round,pad=0.32", fc="white", ec="#CBD5E1", lw=0.95, alpha=0.96),
        arrowprops=dict(arrowstyle="-|>", mutation_scale=11.0, color="#334155", lw=1.2,
                        connectionstyle="arc3,rad=-0.18"),
        zorder=8
    )

    ax1.annotate("3 amostras >4,5 Mg C/ha\n(5,03; 5,15; 7,25) em 4,55*",
                 xy=(cap_x - 0.03, float(y_all[~in_range].mean()) - 0.04), xytext=(3.32, 0.96),
                 ha="center", va="center", fontsize=7.6, style="italic", color="#64748B",
                 arrowprops=dict(arrowstyle="-|>", mutation_scale=9.5, color="#94A3B8", lw=0.95,
                                 connectionstyle="arc3,rad=0.18"),
                 zorder=5)

    stats_txt = (
        f"n = {len(x_all)} amostras de campo (Goiás 2022 · Teles et al., 2025)\n"
        f"Mediana: {_br(med_y)} vs. {_br(med_x)} | Média: {_br(mean_y)} vs. {_br(mean_x)} Mg C/ha\n"
        f"Viés: {_br(bias, '+.2f')} ({_br(bias_pct, '+.1f')}%) | MAE: {_br(mae)} | RMSE: {_br(rmse)}"
    )
    ax1.text(4.52, 0.12, stats_txt, ha="right", va="bottom", fontsize=7.8, color="#1E293B",
             linespacing=1.44,
             bbox=dict(boxstyle="round,pad=0.38", fc="#F8FAFC", ec="#CBD5E1", lw=0.9), zorder=6)

    ax1.set_xlim(0, lim_max)
    ax1.set_ylim(0, lim_max)
    ax1.set_aspect("equal", adjustable="box")
    ax1.set_xticks([0, 1, 2, 3, 4])
    ax1.set_yticks([0, 1, 2, 3, 4])
    ax1.set_xlabel("Campo Goiás 2022 — Biomassa Aérea (Mg C ha⁻¹)", fontsize=10.8)
    ax1.set_ylabel("MapBiomas Carbono — Col. 1 Beta (Mg C ha⁻¹)", fontsize=10.8)
    ax1.set_title("Dispersão 1:1 com Retas de Mediana (136 Amostras de Campo)",
                  fontsize=11.6, fontweight="bold", color="#0F172A", pad=10)

    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig4_panelA_clean_workshop.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig4_panelA_workshop()
    print("Generated v2 living biomass figures (+ Workshop standalone Panel A) in", OUT_DIR)
    for fn in sorted(os.listdir(OUT_DIR)):
        p = os.path.join(OUT_DIR, fn)
        print(f"  {fn} ({os.path.getsize(p):,} bytes)")
