"""Draw the article's charts from the warehouse.

Usage: python -I analysis/charts.py docs/charts

Colours: blue for satellite measurements and for gains, orange for what KNBS reports as deforestation and for
the one thing a chart is about (always labelled), light blue for the 30% canopy series, and a single blue
ramp for magnitudes. Every chart has a plain title and a source line.
"""
import os
import sys
import warnings
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import psycopg  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

INK, INK_2, RULE = "#191919", "#666666", "#e3e3e0"
BLUE, ORANGE, MUTED, LIGHT, GREY = "#2370cd", "#f47230", "#b6d5f8", "#84b9f3", "#c9c9c6"
RAMP = ["#f4f8fd", "#b6d5f8", "#84b9f3", "#519ced", "#2370cd", "#1757ac", "#0e3d7e"]
KNBS = "KNBS: Kenya Natural Capital Accounts for Forests 2024 (October 2026), tables 4 to 9."
SAT = "Satellite: Hansen/UMD Global Forest Change 2024 v1.12, county figures from Global Forest Watch."

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 10, "text.color": INK, "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
    "axes.edgecolor": RULE, "figure.dpi": 100, "savefig.dpi": 200,
})


def query(sql):
    with psycopg.connect(host=os.environ["WAREHOUSE_HOST"], port=os.environ["WAREHOUSE_PORT"],
                         dbname=os.environ["WAREHOUSE_DB"], user=os.environ["WAREHOUSE_USER"],
                         password=os.environ["WAREHOUSE_PASSWORD"]) as conn:
        return pd.read_sql(sql, conn)


def titles(fig, title, subtitle, source):
    h = fig.get_figheight()
    fig.text(0.02, 1 - 0.12 / h, title, fontsize=14, fontweight="bold", va="top")
    fig.text(0.02, 1 - 0.42 / h, subtitle, fontsize=10, color=INK_2, va="top")
    fig.text(0.02, 0.015, source, fontsize=8, color=INK_2, va="bottom", wrap=True)


def plain_axes(ax, grid_axis="y"):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis=grid_axis, color=RULE, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def thousands(x, _=None):
    return f"{x / 1000:,.0f}k" if abs(x) >= 1000 else f"{x:,.0f}"


# --------------------------------------------------------------------------------------------------
def stock_flow(out):
    """A waterfall of the accounts: each year's afforestation up, deforestation down, from the 2019 stock."""
    d = query("""select year, knbs_afforestation_ha a, knbs_deforestation_ha d, knbs_forest_area_ha s
                 from marts.mart_national_yearly where year between 2019 and 2024 order by year""").set_index("year")
    fig, ax = plt.subplots(figsize=(9, 5))
    fig.subplots_adjust(left=0.09, right=0.97, top=0.8, bottom=0.14)
    level, x, labels = 0.0, 0, []
    for yr in range(2020, 2025):
        a, dd = d.loc[yr, "a"], d.loc[yr, "d"]
        hatch = "////" if yr == 2024 else None
        ax.bar(x - 0.19, a, bottom=level, width=0.36, color=BLUE, edgecolor="white", linewidth=1.5, hatch=hatch)
        ax.bar(x + 0.19, -dd, bottom=level + a, width=0.36, color=ORANGE, edgecolor="white", linewidth=1.5, hatch=hatch)
        ax.plot([x - 0.37, x + 0.55], [level + a - dd] * 2, color=INK, linewidth=1)
        ax.text(x - 0.19, level + a + 2500, f"+{a / 1000:.0f}k", ha="center", va="bottom", fontsize=8.5, color=INK_2)
        ax.text(x + 0.19, level + a - dd - 2500, f"-{dd / 1000:.0f}k", ha="center", va="top", fontsize=8.5, color=INK_2)
        level += a - dd
        labels.append(str(yr) if yr < 2024 else "2024\n(projected)")
        x += 1
    ax.bar(x, level, width=0.5, color=GREY, edgecolor="white", linewidth=1.5)
    ax.text(x, level + 2500, f"+{level:,.0f} ha", ha="center", va="bottom", fontsize=9, fontweight="bold")
    labels.append("Net\n2019-2024")
    ax.set_xticks(range(x + 1), labels)
    ax.yaxis.set_major_formatter(thousands)
    ax.set_ylabel("Hectares, cumulative from the 2019 stock")
    ax.set_ylim(0, 200000)
    plain_axes(ax)
    ax.legend(handles=[Patch(color=BLUE, label="Afforestation"), Patch(color=ORANGE, label="Deforestation")],
              loc="upper left", frameon=False, ncol=2, bbox_to_anchor=(0, 1.04))
    titles(fig, "Kenya's forest accounts show a net gain of 124,003 hectares",
           f"Forest area went from {d.loc[2019, 's']:,.0f} ha in 2019 to {d.loc[2024, 's']:,.0f} ha in 2024. "
           "Hatched bars are KNBS's projection for 2024.", KNBS + " Table 8, physical asset account.")
    fig.savefig(out / "stock_flow.png")
    plt.close(fig)


def national_yearly(out):
    d = query("select * from marts.mart_national_yearly order by year").set_index("year")
    fig, ax = plt.subplots(figsize=(9, 5))
    fig.subplots_adjust(left=0.09, right=0.84, top=0.76, bottom=0.14)
    ax.axvspan(2019.5, 2024.5, color="#f4f8fd", zorder=0)
    ax.text(2022, 76000, "Years the accounts cover", ha="center", fontsize=8.5, color=INK_2)
    ax.plot(d.index, d["satellite_loss_ha_15"], color=BLUE, linewidth=2)
    ax.plot(d.index, d["satellite_loss_ha_30"], color=LIGHT, linewidth=2)
    k = d.dropna(subset=["knbs_deforestation_ha"])
    ax.plot(k.index, k["knbs_deforestation_ha"], color=ORANGE, linewidth=2)
    ax.scatter(k.index[:-1], k["knbs_deforestation_ha"].iloc[:-1], color=ORANGE, s=40, zorder=3, edgecolor="white", linewidth=1.5)
    ax.scatter([2024], [k.loc[2024, "knbs_deforestation_ha"]], facecolor="white", edgecolor=ORANGE, s=40, zorder=3, linewidth=2)
    for col, label, color, dy in [("satellite_loss_ha_15", "Satellite loss,\n15% canopy", BLUE, -2500),
                                  ("satellite_loss_ha_30", "Satellite loss,\n30% canopy", LIGHT, -3000),
                                  ("knbs_deforestation_ha", "KNBS\ndeforestation", ORANGE, 4500)]:
        ax.text(2024.6, d.loc[2024, col] + dy, label, va="center", fontsize=9, color=INK)
    ax.set_xlim(2000.5, 2024.5)
    ax.set_ylim(0, 80000)
    ax.yaxis.set_major_formatter(thousands)
    ax.set_ylabel("Hectares a year")
    plain_axes(ax)
    titles(fig, "KNBS records 2.4 times the loss satellites detect",
           "Hectares lost each year. Over 2020 to 2024 KNBS reports 218,424 ha of deforestation and satellites detect "
           "91,182 ha of tree cover loss.\nThe hollow point is KNBS's projection for 2024.", KNBS + " Table 8. " + SAT)
    fig.savefig(out / "national_yearly.png")
    plt.close(fig)


FLOOR = 5  # where zero (and anything under 5 ha) goes on a log axis


def county_dumbbell(out):
    d = query("""select county_name, knbs_deforestation_ha k, loss_2020_2024_ha_15 s from marts.mart_county_forest""")
    d["ratio"] = (d["k"].clip(lower=1)) / d["s"].clip(lower=1)
    d = d.sort_values("ratio").reset_index(drop=True)
    kx, sx = d["k"].where(d["k"] > 0, FLOOR), d["s"].where(d["s"] >= FLOOR, FLOOR)
    fig, ax = plt.subplots(figsize=(8.5, 12.5))
    fig.subplots_adjust(left=0.2, right=0.95, top=0.91, bottom=0.06)
    y = np.arange(len(d))
    ax.hlines(y, np.minimum(kx, sx), np.maximum(kx, sx), color=GREY, linewidth=2, zorder=1)
    ax.scatter(sx, y, color=BLUE, s=42, zorder=3, edgecolor="white", linewidth=1.5)
    ax.scatter(kx, y, color=ORANGE, s=42, zorder=3, edgecolor="white", linewidth=1.5)
    ax.set_xscale("log")
    ax.set_xlim(FLOOR * 0.7, 60000)
    ax.set_xticks([FLOOR, 100, 1000, 10000], ["Under 5", "100", "1,000", "10,000"])
    ax.set_yticks(y, d["county_name"])
    ax.set_ylim(-0.8, len(d) - 0.2)
    for i, r in d.iterrows():
        if r["k"] > 0 and r["s"] >= 50 and (r["ratio"] >= 10 or r["ratio"] <= 0.25):
            ax.text(max(kx[i], sx[i]) * 1.25, i, f"{r['ratio']:.0f}x" if r["ratio"] >= 1 else f"{r['ratio']:.1f}x",
                    va="center", fontsize=8, color=INK_2)
    plain_axes(ax, grid_axis="x")
    ax.axvline(FLOOR * 1.8, color=RULE, linewidth=0.8, linestyle=(0, (2, 2)))
    ax.legend(handles=[Line2D([], [], marker="o", color="none", markerfacecolor=ORANGE, markersize=8, label="KNBS deforestation 2019-2024"),
                       Line2D([], [], marker="o", color="none", markerfacecolor=BLUE, markersize=8, label="Satellite loss 2020-2024, 15% canopy")],
              loc="upper left", bbox_to_anchor=(-0.02, 1.035), ncol=2, frameon=False, fontsize=9)
    titles(fig, "County by county, the two records rarely agree",
           "Hectares, log scale. Sorted from counties where satellites see far more loss (top) to where KNBS records far more.",
           KNBS + " Table 9. " + SAT)
    fig.savefig(out / "county_dumbbell.png")
    plt.close(fig)


def agreement_scatter(out):
    d = query("""select county_name, knbs_deforestation_ha k, loss_2020_2024_ha_15 s from marts.mart_county_forest""")
    kx, sx = d["k"].where(d["k"] > 0, FLOOR), d["s"].where(d["s"] >= FLOOR, FLOOR)
    fig, ax = plt.subplots(figsize=(8, 7.4))
    fig.subplots_adjust(left=0.12, right=0.95, top=0.85, bottom=0.12)
    lim = (FLOOR * 0.7, 50000)
    line = np.array(lim)
    ax.fill_between(line, line / 2, line * 2, color="#f4f8fd", zorder=0)
    ax.plot(line, line, color=INK_2, linewidth=1, linestyle=(0, (4, 3)))
    ax.text(30000, 30000 * 0.8, "Same figure", rotation=45, fontsize=8.5, color=INK_2, ha="right", va="top", rotation_mode="anchor")
    ax.text(25, 25 * 2.3, "Within a factor of two", rotation=45, fontsize=8.5, color=INK_2, rotation_mode="anchor")
    far = (d["k"] > 2 * d["s"]) | (d["s"] > 2 * d["k"])
    ax.scatter(sx[~far], kx[~far], s=46, color=LIGHT, edgecolor="white", linewidth=1.5, zorder=3)
    ax.scatter(sx[far], kx[far], s=46, color=BLUE, edgecolor="white", linewidth=1.5, zorder=3)
    for name, dx, dy, ha in [("Turkana", 8, 0, "left"), ("Makueni", -8, 0, "right"), ("Samburu", -8, 0, "right"),
                             ("Narok", -8, 0, "right"), ("Kilifi", 8, 0, "left"), ("Kwale", 8, 0, "left"),
                             ("Mandera", 8, 0, "left"), ("Marsabit", 8, 0, "left"), ("Trans Nzoia", 0, 8, "center"),
                             ("Nandi", 8, 0, "left"), ("Siaya", 0, 9, "center")]:
        i = d.index[d["county_name"] == name][0]
        ax.annotate(name, (sx[i], kx[i]), xytext=(dx, dy), textcoords="offset points", fontsize=8.5, ha=ha,
                    va="bottom" if dy > 5 else "center", color=INK)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(*lim)
    ax.set_ylim(*lim)
    ticks, names = [FLOOR, 100, 1000, 10000], ["Under 5", "100", "1,000", "10,000"]
    ax.set_xticks(ticks, names)
    ax.set_yticks(ticks, names)
    ax.set_xlabel("Satellite tree cover loss 2020-2024, ha (15% canopy)")
    ax.set_ylabel("KNBS deforestation 2019-2024, ha")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(color=RULE, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    titles(fig, "Only 11 of 47 counties land within a factor of two",
           "Each dot is a county. Dark dots fall outside the shaded band. Figures under 5 ha, zeros included, sit on the axis.",
           KNBS + " Table 9. " + SAT)
    fig.savefig(out / "agreement_scatter.png")
    plt.close(fig)


def loss_heatmap(out):
    d = query("""select county_name, year, loss_share_of_2000_cover share, extent_2000_ha
                 from marts.mart_loss_yearly where canopy_threshold_pct = 15""")
    top = (d.groupby("county_name")["extent_2000_ha"].max().sort_values(ascending=False).head(25).index)
    m = d[d["county_name"].isin(top)].pivot(index="county_name", columns="year", values="share") * 100
    m = m.loc[m.loc[:, 2020:2024].sum(axis=1).sort_values(ascending=False).index]
    cmap = LinearSegmentedColormap.from_list("ramp", RAMP)
    fig, ax = plt.subplots(figsize=(10, 8.6))
    fig.subplots_adjust(left=0.15, right=0.9, top=0.88, bottom=0.1)
    im = ax.imshow(m.values, aspect="auto", cmap=cmap, vmin=0, vmax=1.0, interpolation="nearest")
    ax.set_xticks(range(0, 24, 2), [str(y) for y in m.columns[::2]])
    ax.set_yticks(range(len(m)), m.index)
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    ax.set_xticks(np.arange(-0.5, 24, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(m), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.5)
    ax.tick_params(which="minor", length=0)
    i0 = list(m.columns).index(2020)
    ax.add_patch(plt.Rectangle((i0 - 0.5, -0.5), 5, len(m), fill=False, edgecolor=ORANGE, linewidth=2.5, zorder=5, clip_on=False))
    ax.text(i0 + 2, -0.9, "Accounts period", ha="center", va="bottom", fontsize=8.5, color=INK_2)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cb.set_label("% of 2000 tree cover lost that year", color=INK_2)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0)
    titles(fig, "Where satellites detect tree cover loss, year by year",
           "Share of each county's 2000 tree cover (15% canopy) lost each year. The 25 counties with the most tree cover, "
           "sorted by loss in 2020-2024. Capped at 1%.", SAT)
    fig.savefig(out / "loss_heatmap.png")
    plt.close(fig)


def repeated_values(out):
    flows = query("""select county_name, afforestation_ha a, deforestation_ha d from staging.stg_knbs__county_flows""")
    v = pd.concat([flows[["county_name", "a"]].rename(columns={"a": "ha"}).assign(kind="afforestation"),
                   flows[["county_name", "d"]].rename(columns={"d": "ha"}).assign(kind="deforestation")])
    v = v[v["ha"] > 0].sort_values("ha").reset_index(drop=True)
    counts = v["ha"].value_counts()
    v["repeat"] = v["ha"].map(counts) > 1
    observed = int(len(v) - v["ha"].nunique())
    rng = np.random.default_rng(2024)
    lo, hi = np.log(v["ha"].min()), np.log(v["ha"].max())
    sims = np.array([len(v) - len(np.unique(np.round(np.exp(rng.uniform(lo, hi, len(v)))))) for _ in range(20000)])

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 5), gridspec_kw={"width_ratios": [1.7, 1]})
    fig.subplots_adjust(left=0.05, right=0.97, top=0.76, bottom=0.17, wspace=0.18)
    jitter = np.where(v.groupby("ha").cumcount() == 0, 0, 0.22 * v.groupby("ha").cumcount())
    a1.scatter(v.loc[~v["repeat"], "ha"], np.zeros((~v["repeat"]).sum()), s=30, color=LIGHT, edgecolor="white", linewidth=1, zorder=2)
    a1.scatter(v.loc[v["repeat"], "ha"], jitter[v["repeat"]], s=34, color=ORANGE, edgecolor="white", linewidth=1, zorder=3)
    for ha, n in counts[counts > 1].items():
        if ha in (3057, 429, 1968, 999):
            a1.text(ha, 0.22 * (n - 1) + 0.08, f"{int(ha):,}", ha="center", fontsize=8.5, color=INK)
    a1.set_xscale("log")
    a1.set_xticks([500, 1000, 5000, 10000, 40000], ["500", "1,000", "5,000", "10,000", "40,000"])
    a1.set_ylim(-0.3, 1.0)
    a1.set_yticks([])
    a1.set_xlabel("Hectares (log scale)")
    plain_axes(a1, grid_axis="x")
    a1.set_title("The 83 non-zero county flows in table 9", fontsize=10, loc="left", color=INK)
    a1.legend(handles=[Line2D([], [], marker="o", color="none", markerfacecolor=ORANGE, markersize=7, label="Printed for more than one county"),
                       Line2D([], [], marker="o", color="none", markerfacecolor=LIGHT, markersize=7, label="Printed once")],
              loc="upper left", frameon=False, fontsize=8.5)

    bins = np.arange(-0.5, max(sims.max(), observed) + 1.5, 1)
    a2.hist(sims, bins=bins, color=GREY, edgecolor="white", linewidth=1.5)
    a2.axvline(observed, color=ORANGE, linewidth=2)
    a2.text(observed - 0.3, a2.get_ylim()[1] * 0.92, f"Table 9:\n{observed} repeats", ha="right", va="top", fontsize=9, color=INK)
    a2.set_xlabel("Repeated values in 83 numbers")
    a2.set_yticks([])
    plain_axes(a2)
    a2.set_title("Simulated: 20,000 sets of 83 random figures", fontsize=10, loc="left", color=INK)
    titles(fig, "Ten figures in table 9 repeat one printed elsewhere in the table",
           f"Independent figures over the same range repeat {sims.mean():.1f} times on average. "
           f"None of the {len(sims):,} simulated sets reached {observed}.",
           KNBS + " Table 9. Right panel: simulated, log-uniform draws over the range of the printed figures.")
    fig.savefig(out / "repeated_values.png")
    plt.close(fig)


def checks_grid(out):
    d = query("select table_no, check_name, subject, passed from marts.mart_knbs_checks order by table_no, passed desc, check_name")
    fig, ax = plt.subplots(figsize=(10, 4.2))
    fig.subplots_adjust(left=0.1, right=0.98, top=0.8, bottom=0.1)
    per_row = 52
    y = 0
    for t, g in d.groupby("table_no"):
        for i, (_, r) in enumerate(g.iterrows()):
            ax.add_patch(plt.Rectangle((i % per_row, -(y + i // per_row)), 0.82, 0.82,
                                       color=BLUE if r["passed"] else ORANGE, linewidth=0))
        ax.text(-1, -(y) + 0.4, f"Table {t}", ha="right", va="center", fontsize=9.5, color=INK)
        ax.text(min(len(g), per_row) + 0.6, -(y) + 0.4, f"{g['passed'].sum()} of {len(g)}", va="center", fontsize=8.5, color=INK_2)
        y += (len(g) - 1) // per_row + 1 + 0.5
    ax.set_xlim(-0.5, per_row + 4)
    ax.set_ylim(-y + 0.3, 2.6)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.legend(handles=[Patch(color=BLUE, label="Passed"), Patch(color=ORANGE, label="Failed")], loc="upper left",
              bbox_to_anchor=(0.0, 1.0), ncol=2, frameon=False)
    titles(fig, "The tables add up: 306 of 313 checks pass",
           "Each square is one arithmetic check between rows, columns and tables. Six of the failures are county areas, "
           "one is the 2019 column of table 5.", KNBS)
    fig.savefig(out / "checks_grid.png")
    plt.close(fig)


def canopy_thresholds(out):
    d = query("select * from marts.mart_canopy_thresholds where canopy_threshold_pct > 0 order by 1")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.8))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.74, bottom=0.17, wspace=0.28)
    x = np.arange(len(d))
    labels = [f"{t}%" for t in d["canopy_threshold_pct"]]
    for ax, col, ref, ref_label, title in [
        (a1, "tree_cover_2000_ha", d["knbs_forest_2019_ha"].iloc[0], "KNBS forest 2019", "Tree cover in 2000, ha"),
        (a2, "loss_2020_2024_ha", d["knbs_deforestation_2019_2024_ha"].iloc[0], "KNBS deforestation 2019-2024", "Satellite loss 2020-2024, ha"),
    ]:
        colors = [ORANGE if t == 15 else BLUE for t in d["canopy_threshold_pct"]]
        ax.bar(x, d[col], width=0.66, color=colors, edgecolor="white", linewidth=1.5)
        ax.axhline(ref, color=INK, linewidth=1.2, linestyle=(0, (4, 3)))
        ax.text(len(d) - 0.6, ref, ref_label, ha="right", va="bottom", fontsize=8.5, color=INK)
        ax.set_xticks(x, labels)
        ax.set_xlabel("Minimum canopy cover counted as tree cover")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v / 1e6:.0f}m" if v >= 1e6 else thousands(v))
        plain_axes(ax)
        ax.set_title(title, fontsize=10, loc="left", color=INK)
    a1.set_ylim(0, 12e6)
    titles(fig, "At Kenya's own 15% definition, satellites see more forest and less loss",
           "Orange bars use the 15% canopy that Kenya's forest definition sets. Dashed lines are the KNBS figures.",
           KNBS + " " + SAT)
    fig.savefig(out / "canopy_thresholds.png")
    plt.close(fig)


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/charts")
    out.mkdir(parents=True, exist_ok=True)
    for f in [stock_flow, national_yearly, county_dumbbell, agreement_scatter, loss_heatmap, repeated_values,
              checks_grid, canopy_thresholds]:
        f(out)
        print("drew", f.__name__)


if __name__ == "__main__":
    main()
