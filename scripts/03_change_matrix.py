#!/usr/bin/env python3
"""
03_change_matrix.py
=========================================================================
Build the 2015 -> 2025 land-cover CHANGE MATRIX from the two classified
rasters exported by gee/01_landcover_classification_multiyear.js.

Inputs (place in outputs/gee_exports/):
    landcover_2015.tif
    landcover_2025.tif        (same grid / CRS / extent - both 30 m, EPSG:32749)

Outputs (outputs/change/):
    change_matrix_ha.csv      full 14x14 from->to area matrix (hectares)
    change_matrix_pct.csv     same, as % of project
    top_transitions.csv       largest transitions, ranked
    gain_loss_by_class.csv    net gain / loss per class
    change_matrix.png         heatmap for the report

Run:
    pip install -r requirements.txt
    python 03_change_matrix.py
=========================================================================
"""
import os
import numpy as np
import pandas as pd

try:
    import rasterio
except ImportError:
    raise SystemExit("Install rasterio: pip install -r requirements.txt")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GEE = os.path.join(ROOT, "outputs", "gee_exports")
OUT = os.path.join(ROOT, "outputs", "change")
os.makedirs(OUT, exist_ok=True)

# KLHK class table - keep in sync with the GEE script CLASSES[]
CLASSES = {
    1: "Hutan rawa primer", 2: "Hutan rawa sekunder", 3: "Hutan lahan kering sek.",
    4: "Hutan tanaman", 5: "Belukar rawa", 6: "Semak belukar",
    7: "Perkebunan", 8: "Pertanian lahan kering", 9: "Pertanian campur semak",
    10: "Sawah", 11: "Permukiman", 12: "Tanah terbuka",
    13: "Tubuh air", 14: "Pertambangan/lainnya",
}
PEAT_FOREST = {1, 2}          # classes whose loss = peat-forest deforestation
OPEN_DEGRADED = {5, 6, 12}    # candidate ARR / rewetting strata


def read_lc(path):
    with rasterio.open(path) as src:
        arr = src.read(1)
        px_ha = abs(src.transform.a * src.transform.e) / 10_000.0
    return arr, px_ha


def main():
    p15 = os.path.join(GEE, "landcover_2015.tif")
    p25 = os.path.join(GEE, "landcover_2025.tif")
    for p in (p15, p25):
        if not os.path.exists(p):
            raise SystemExit(f"Missing {p}. Export it from the GEE script first.")

    a15, px_ha = read_lc(p15)
    a25, _ = read_lc(p25)
    if a15.shape != a25.shape:
        raise SystemExit("Rasters must share the same grid. Re-export with identical region/scale/crs.")

    valid = (a15 > 0) & (a25 > 0)
    ids = sorted(CLASSES)
    n = len(ids)
    idx = {c: i for i, c in enumerate(ids)}

    mat = np.zeros((n, n))
    f = a15[valid].ravel()
    t = a25[valid].ravel()
    for fr, to in zip(f, t):
        if fr in idx and to in idx:
            mat[idx[fr], idx[to]] += px_ha

    labels = [CLASSES[c] for c in ids]
    df_ha = pd.DataFrame(mat, index=labels, columns=labels).round(1)
    total = mat.sum()
    df_pct = (df_ha / total * 100).round(2)
    df_ha.to_csv(os.path.join(OUT, "change_matrix_ha.csv"))
    df_pct.to_csv(os.path.join(OUT, "change_matrix_pct.csv"))

    # gain / loss
    area15 = mat.sum(axis=1)
    area25 = mat.sum(axis=0)
    persist = np.diag(mat)
    gl = pd.DataFrame({
        "class": labels,
        "area_2015_ha": area15.round(1),
        "area_2025_ha": area25.round(1),
        "net_change_ha": (area25 - area15).round(1),
        "persisted_ha": persist.round(1),
    }).sort_values("net_change_ha")
    gl.to_csv(os.path.join(OUT, "gain_loss_by_class.csv"), index=False)

    # top transitions (off-diagonal)
    trans = []
    for i, ci in enumerate(ids):
        for j, cj in enumerate(ids):
            if i != j and mat[i, j] > 0:
                trans.append({"from": CLASSES[ci], "to": CLASSES[cj],
                              "area_ha": round(mat[i, j], 1),
                              "pct": round(mat[i, j] / total * 100, 2)})
    top = pd.DataFrame(trans).sort_values("area_ha", ascending=False)
    top.to_csv(os.path.join(OUT, "top_transitions.csv"), index=False)

    # carbon-relevant headline numbers
    peat_loss = sum(mat[idx[c], j] for c in PEAT_FOREST for j in range(n)
                    if ids[j] not in PEAT_FOREST)
    print(f"Total mapped area     : {total:,.0f} ha")
    print(f"Peat-forest loss 15-25: {peat_loss:,.0f} ha "
          f"({peat_loss/total*100:.1f}% of area, "
          f"{peat_loss/10:.0f} ha/yr over 10 yrs)")
    print(f"Wrote change matrix + summaries to {OUT}")

    # heatmap
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        m = df_ha.values.copy()
        np.fill_diagonal(m, 0)                 # emphasise change, not persistence
        fig, ax = plt.subplots(figsize=(11, 9))
        im = ax.imshow(m, cmap="YlOrRd")
        ax.set_xticks(range(n)); ax.set_xticklabels(labels, rotation=90, fontsize=8)
        ax.set_yticks(range(n)); ax.set_yticklabels(labels, fontsize=8)
        ax.set_xlabel("To (2025)"); ax.set_ylabel("From (2015)")
        ax.set_title("Land-cover transitions 2015->2025 (ha, persistence removed)")
        fig.colorbar(im, label="ha")
        fig.tight_layout()
        fig.savefig(os.path.join(OUT, "change_matrix.png"), dpi=150)
        print("Wrote change_matrix.png")
    except ImportError:
        print("matplotlib not installed - skipped heatmap")


if __name__ == "__main__":
    main()
