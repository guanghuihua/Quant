import os, pandas as pd, numpy as np, matplotlib.pyplot as plt

# ---- 1) Load your results ----
csv_path = "grid_outputs/param_plane.csv"   # change if needed
df = pd.read_csv(csv_path)

# ---- 2) Clean & pick metric ----
for c in ["WINDOW","TOP_Q","MAX_HOLDINGS"]:
    if c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")

metric_col = next((c for c in ["sharpe","Sharpe","sharpe_ratio","sharpeRatio"] if c in df.columns), None)
if metric_col is None:
    raise ValueError("Sharpe-like column not found in CSV.")

df[metric_col] = pd.to_numeric(df[metric_col], errors="coerce")
df = df.dropna(subset=["WINDOW","TOP_Q",metric_col])

# ---- 3) Heatmap: WINDOW × TOP_Q (values = Sharpe) ----
pv = df.pivot_table(index="WINDOW", columns="TOP_Q", values=metric_col, aggfunc="mean")
pv = pv.sort_index().sort_index(axis=1)

plt.figure(figsize=(7,5))
im = plt.imshow(pv.values, aspect="auto")        # no explicit colors; uses matplotlib default
plt.title("Sharpe by WINDOW (rows) and TOP_Q (columns)")
plt.xlabel("TOP_Q")
plt.ylabel("WINDOW")
plt.xticks(np.arange(pv.shape[1]), [str(x) for x in pv.columns])
plt.yticks(np.arange(pv.shape[0]), [str(int(y)) for y in pv.index])
plt.colorbar(im, fraction=0.046, pad=0.04)
plt.tight_layout()
plt.show()

# ---- 4) Line chart: Sharpe vs WINDOW, one line per TOP_Q ----
plt.figure(figsize=(7,5))
for q, grp in df.groupby("TOP_Q"):
    agg = grp.groupby("WINDOW")[metric_col].mean().sort_index()
    plt.plot(agg.index, agg.values, marker="o", label=f"TOP_Q={q:g}")
plt.title("Sharpe vs WINDOW (grouped by TOP_Q)")
plt.xlabel("WINDOW")
plt.ylabel("Sharpe")
plt.legend()
plt.tight_layout()
plt.show()

# ---- 5) (Optional) Effect of MAX_HOLDINGS ----
if "MAX_HOLDINGS" in df.columns:
    plt.figure(figsize=(7,5))
    agg2 = df.groupby("MAX_HOLDINGS")[metric_col].mean().sort_index()
    plt.plot(agg2.index, agg2.values, marker="o")
    plt.title("Sharpe vs MAX_HOLDINGS")
    plt.xlabel("MAX_HOLDINGS")
    plt.ylabel("Sharpe")
    plt.tight_layout()
    plt.show()
