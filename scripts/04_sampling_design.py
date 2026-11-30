#!/usr/bin/env python3
"""
04_sampling_design.py
=========================================================================
Stratified sampling design + IPCC-aligned sample-size calculation for the
field measurement campaign in the Area of Interest (report section 3).

Method
------
Strata are the 2025 KLHK land-cover classes (carbon-relevant ones). Sample
size follows the stratified-random formula used by IPCC GPG / Winrock /
Verra for forest-carbon inventories (Cochran 1977):

        n = ( SUM(W_h * s_h) )^2  /  ( (E / t)^2 + (1/N) * SUM(W_h * s_h^2) )

then Neyman (optimal) allocation distributes plots to strata:

        n_h = n * (W_h * s_h) / SUM(W_h * s_h)

    W_h = A_h / A_total            stratum area weight
    s_h = std. dev. of C density   (t C/ha) within stratum (pilot/literature)
    E   = allowable error          (t C/ha) = target_precision * mean_C
    t   = Student-t (~1.96 @ 95%)
    N   = total possible plots = A_total / plot_area

Edit the STRATA table with your real 2025 areas (from the GEE area export)
and carbon-density mean/SD (from a pilot cruise or peer-reviewed literature).

Run (pure numpy, no internet):
    python 04_sampling_design.py
=========================================================================
"""
import math
import os
import csv

# --------------------------------------------------------------------- inputs
# Areas: BIG RBI 1:50k land cover inside the AOI, grouped into four strata
# (data/dashboard/summary.js from 07_feasibility_analysis.py; water and settlements excluded).
# Mean / sd of biomass carbon (AGB + BGB, t C/ha) are indicative literature values
# for degraded peat-swamp landscapes; replace them with pilot-plot data.
# Peat soil carbon is measured separately (depth, bulk density), not by these plots.
STRATA = [
    # name,                         area_ha,  mean_C(tC/ha), sd_C(tC/ha)
    ("Forest",                       94500,    140,           48),
    ("Shrub and open swamp",        155500,     45,           22),
    ("Plantation",                   78500,     38,           18),
    ("Agriculture",                  34300,     25,           14),
]

TARGET_PRECISION = 0.10     # allowable error = 10% of the project mean (Verra-typical)
CONF_T = 1.96               # 95% confidence (use 2.0 to be conservative)
PLOT_AREA_HA = 0.05         # nested plot footprint (e.g. 0.05 ha = 12.62 m radius)

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "outputs", "sampling")
os.makedirs(OUT, exist_ok=True)


def main():
    names = [s[0] for s in STRATA]
    A = [s[1] for s in STRATA]
    mean = [s[2] for s in STRATA]
    sd = [s[3] for s in STRATA]

    A_total = sum(A)
    N = A_total / PLOT_AREA_HA                       # total possible plots
    W = [a / A_total for a in A]                     # area weights
    mean_proj = sum(w * m for w, m in zip(W, mean))  # area-weighted mean C density
    E = TARGET_PRECISION * mean_proj                 # allowable error (t C/ha)

    sum_Wsd = sum(w * s for w, s in zip(W, sd))
    sum_Wsd2 = sum(w * s * s for w, s in zip(W, sd))

    # Cochran stratified sample size (with finite-population correction)
    numerator = sum_Wsd ** 2
    denominator = (E / CONF_T) ** 2 + (1.0 / N) * sum_Wsd2
    n = numerator / denominator
    n_ceil = math.ceil(n)

    # Neyman optimal allocation
    alloc = [n_ceil * (w * s) / sum_Wsd for w, s in zip(W, sd)]
    alloc_ceil = [max(3, math.ceil(a)) for a in alloc]   # min 3 plots/stratum for variance
    n_final = sum(alloc_ceil)

    # report
    print(f"Project area          : {A_total:,.0f} ha")
    print(f"Area-weighted mean C   : {mean_proj:,.1f} t C/ha")
    print(f"Allowable error (E)    : {E:,.2f} t C/ha  ({TARGET_PRECISION*100:.0f}% @ "
          f"{int(round((CONF_T==1.96 and 95) or 95))}% CI)")
    print(f"Total possible plots N : {N:,.0f}")
    print(f"Required n (Cochran)   : {n:,.1f}  -> {n_ceil} plots")
    print(f"After 3-plot floor     : {n_final} plots\n")
    print(f"{'Stratum':28} {'Area ha':>9} {'W_h':>6} {'mean':>6} {'sd':>5} {'plots':>6}")
    rows = []
    for i, name in enumerate(names):
        print(f"{name:28} {A[i]:>9,.0f} {W[i]:>6.3f} {mean[i]:>6.0f} "
              f"{sd[i]:>5.0f} {alloc_ceil[i]:>6}")
        rows.append({"stratum": name, "area_ha": A[i], "weight": round(W[i], 3),
                     "mean_tCha": mean[i], "sd_tCha": sd[i],
                     "neyman_raw": round(alloc[i], 1), "plots_final": alloc_ceil[i]})

    with open(os.path.join(OUT, "sampling_design.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    with open(os.path.join(OUT, "sampling_summary.txt"), "w") as f:
        f.write(f"Project area: {A_total:,.0f} ha\n")
        f.write(f"Area-weighted mean C density: {mean_proj:.1f} t C/ha\n")
        f.write(f"Allowable error: {E:.2f} t C/ha ({TARGET_PRECISION*100:.0f}% @ 95% CI)\n")
        f.write(f"Required plots (Cochran): {n_ceil}\n")
        f.write(f"Final plots after 3/stratum floor (Neyman): {n_final}\n")
    print(f"\nWrote sampling_design.csv + sampling_summary.txt to {OUT}")


if __name__ == "__main__":
    main()
