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
    deltas.filter(baseline="ssp245", variable="Surface Air Temperature Change")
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

mean_df["scenario"] = mean_df["scenario"].replace({"LDC": "LI"})

mean_scm = scmdata.ScmRun(mean_df)

# %%
# Figure 1
# Temperature plots of the future scenarios compared with IE-C, against the four different baselines
scenarios = [
    "TN-IE",
    "ZCH4",
    "ZN2O",
    "TZ",
    "NZ",
]

data = mean_scm.filter(
    scenario=scenarios,
)

ax = data.convert_unit(data.get_unique_meta("unit")[-1]).lineplot(
    hue="scenario",
    estimator=None,
    time_axis="year",
)

sns.move_legend(ax, loc="center left", bbox_to_anchor=(1.05, 0.5))
ax.axvline(2100, color="black", linestyle="--")
plt.xlim(2000, 2200)
plt.ylim(0.002, 0.0034)
plt.grid(True)
plt.xlabel("Year")
plt.ylabel("\u0394T (\u00B0C)")
plt.savefig(FIG_DIR / "figure_1.png", bbox_inches="tight")
plt.show()

# %%
# Evaluation of effect on carbon budget
df = (
    deltas.filter(
        variable="Surface Air Temperature Change",
        baseline="ssp245",
        time=dt.datetime(2100, 1, 1),
    )
    .copy()
    .timeseries()
)
delta_T_TN = np.mean(
    df.loc[df.index.get_level_values("scenario") == "TN-IE"].values
)  # All warming induced by TN-IE emissions
delta_T_TZ = np.mean(
    df.loc[df.index.get_level_values("scenario") == "TZ"].values
)  # All warming induced by TZ emissions (i.e. TN-IE with CH4 and N2O removed)

T_TZ = delta_T_TN - delta_T_TZ  # Warming induced by CH4 and N2O emissions in TN-IE

TCRE = [1.0, 1.65, 2.3]  # IPCC AR6 WG1 Ch5 "likely" range and best estimate of TCRE
print(f"Temperature contribution of remaining TN-IE GHG emissions: {T_TZ} K")
# Calculate how CH4 and N2O emissions in TN-IE affect the carbon budget
lower = (T_TZ / TCRE[2]) * 10e6 * (12 / 44)
best_guess = (T_TZ / TCRE[1]) * 10e6 * (12 / 44)
upper = (T_TZ / TCRE[0]) * 10e6 * (12 / 44)
print("Effect of remaining TN_IE GHG emissions on carbon budget")
print(f"Best guess: {round(best_guess, 1)} MT CO2")
print(f"Likely range: {round(lower, 1)} to {round(upper, 1)} MT CO2")


# %%
# For Figure 2

# Find the years that TN is reached for each scenario

hist_scens = [
    "TN-IE",
    "2CH4",
    "0.5CH4",
    "NPCH4",
    "LI",
]
TN_year = {}
for scen in hist_scens:
    data = mean_scm.filter(
        scenario=scen,
        year=range(2030, 2200),
    ).timeseries()
    for i in range(data.shape[1]):
        if data.iloc[0, i + 3] <= data.iloc[0, i]:
            TN_year[scen] = data.iloc[:, i + 3].name.year
            break
print(TN_year)

# %%
scens = ["LI", ["TN-IE", "NPCH4", "2CH4", "0.5CH4"]]
pops = {"IRE": 5_262_382, "LI": 880_000_000}

custom_palette = {
    "LI": "blue",
    "TN-IE": "orange",
    "NPCH4": "purple",
    "2CH4": "red",
    "0.5CH4": "green",
}

# convert data to per capita
data_ldc = (
    mean_scm.filter(
        scenario="LI",
    ).convert_unit(mean_scm.get_unique_meta("unit"))
    * 1_000_000
    / pops["LI"]
)
data_ire = (
    mean_scm.filter(
        variable="Surface Air Temperature Change",
        baseline="ssp245",
        scenario=["TN-IE", "NPCH4", "2CH4", "0.5CH4"],
    ).convert_unit(mean_scm.get_unique_meta("unit"))
    * 1_000_000
    / pops["IRE"]
)

data_tot = data_ldc.append(data_ire)

# Plot Figure 2
plot = data_tot.lineplot(
    estimator=None,
    time_axis="year",
    legend=True,
    hue="scenario",
    palette=custom_palette,
)

# Add TN year vertical lines
(handles, labels) = plot.get_legend_handles_labels()
colors = {label: handle.get_color() for handle, label in zip(handles, labels)}
for s in scens[1]:
    plt.axvline(
        TN_year[s],
        linestyle="--",
        color=colors[s],
    )

sns.move_legend(plot, loc="center left", bbox_to_anchor=(1.05, 0.5))
plt.xlim(2000, 2100)
plt.grid(True)
plt.ylabel("\u0394T / 1M population (\u00B0C)")
plt.xlabel("Year")
plt.savefig(FIG_DIR / "figure_2.png", bbox_inches="tight")

# %%
mean_scm.to_csv(TEMPERATURE_CONTRIBUTIONS)
