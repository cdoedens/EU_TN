# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.15.2
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Use deltas to plot figures


# %%
import matplotlib.pyplot as plt
import scmdata
import seaborn as sns
import tqdm.autonotebook as tqdman
import datetime as dt
import numpy as np
from matplotlib.ticker import FuncFormatter
import pandas as pd

from config import DELTAS, FIG_DIR, TEMPERATURE_CONTRIBUTIONS

# %%
FIG_DIR.mkdir(parents=True, exist_ok=True)

# %%
deltas = scmdata.ScmRun(DELTAS)

# %%
import warnings

# Filter out all warnings
warnings.filterwarnings("ignore", category=Warning)


# %%
# Find the mean of ensemble runs
deltas_df = (
    deltas.filter(variable="Surface Air Temperature Change")
    .timeseries()
    .copy()
    .reset_index()
)
deltas_rundrop = deltas_df.drop(columns="run_id")
numeric_columns = deltas_rundrop.select_dtypes(include="number").columns
non_numeric_columns = deltas_rundrop.select_dtypes(exclude="number").columns

mean_df = (
    deltas_rundrop.groupby(non_numeric_columns.tolist())[numeric_columns.tolist()]
    .mean()
    .reset_index()
)

# mean_df["scenario"] = mean_df["scenario"].replace({"LDC": "LI"})

mean_scm = scmdata.ScmRun(mean_df)

# %%
# Figure 1
# Temperature plots of the future scenarios compared with IE-C, against the four different baselines

ax = mean_scm.convert_unit(mean_scm.get_unique_meta("unit")[-1]).lineplot(
    hue="scenario",
    # Each EU scenario has one delta per baseline (ssp119, ssp126). Without
    # style="baseline" both get drawn as one line, zig-zagging between them.
    style="baseline",
    estimator=None,
    time_axis="year",
)

sns.move_legend(ax, loc="center left", bbox_to_anchor=(1.05, 0.5))
plt.xlim(2000, 2100)
plt.ylim(0.15, 0.25)
plt.grid(True)
plt.xlabel("Year")
plt.ylabel("\u0394T (\u00B0C)")
plt.savefig(FIG_DIR / "figure_1.png", bbox_inches="tight")
plt.show()

# %%
mean_scm.to_csv(TEMPERATURE_CONTRIBUTIONS)
