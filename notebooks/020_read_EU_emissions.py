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

# %%
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import scmdata
import pandas as pd
import re
from config import EU_MAGICC_EMISSIONS

# %%
eu_emissions = pd.read_csv(EU_MAGICC_EMISSIONS)

# %%
id_cols = ["model", "scenario", "region", "variable", "unit"]
long = eu_emissions.melt(id_vars=id_cols, var_name="year", value_name="value")
long["year"] = long["year"].astype(int)
long = long[long["year"].between(2000, 2100)]   # inclusive on both ends

g = sns.relplot(
    data=long, x="year", y="value",
    hue="scenario", col="variable", col_wrap=3,
    kind="line", height=3, aspect=1.3,
    facet_kws={"sharey": False},
)
g.set_titles("{col_name}")
g.set(xlim=(2000, 2100))   # optional: fixes the axis even if some variables lack data at the ends
plt.show()

# %%
# Variable names to check: a + b should equal total
a, b, total = "Emissions|CH4|Biogenic", "Emissions|CH4|Fossil", "Emissions|CH4"   # <- your names

idx = ["model", "scenario", "region", "year"]
wide = (long[long.variable.isin([a, b, total])]
        .pivot_table(index=idx, columns="variable", values="value"))

wide["sum_ab"] = wide[a] + wide[b]
wide["diff"] = wide["sum_ab"] - wide[total]
wide["rel_diff"] = wide["diff"] / wide[total].abs()

ok = np.isclose(wide["sum_ab"], wide[total], rtol=1e-3, atol=1e-6)
print(f"{ok.mean():.1%} of rows add up")
print(wide[~ok].sort_values("diff", key=abs, ascending=False).head(20))


# %%
# --- 1. Parse scenario names into two factors -------------------------------
def parse_scenario(s):
    prefix, target = s.split("__")                       # e.g. "NZero_bioLim12_withICEPhOP", "TN_ssp119"
    m = re.search(r"bioLim([\dp]+)", prefix)
    bio = f"bioLim{m.group(1)}" if m else "no bioLim"     # the "NZero_withICEPhOP" case
    return pd.Series({"bio_limit": bio, "target": target})

long = long[long["year"].between(2040, 2100)].copy()
long[["bio_limit", "target"]] = long["scenario"].apply(parse_scenario)

bio_order = ["no bioLim", "bioLim12", "bioLim7p5"]
target_order = ["NZ", "TN_ssp119", "TN_ssp126"]

# --- 2. Plot function: fix one factor, compare across the other -------------
def plot_within(data, fixed, value, region=None, model=None, ncols=3):
    """fixed: 'target' or 'bio_limit'; value: the level to hold constant."""
    varied = "bio_limit" if fixed == "target" else "target"
    order = bio_order if varied == "bio_limit" else target_order

    sub = data[data[fixed] == value]
    if region is not None:
        sub = sub[sub["region"] == region]
    if model is not None:
        sub = sub[sub["model"] == model]

    g = sns.relplot(
        data=sub, x="year", y="value",
        hue=varied, hue_order=order,
        col="variable", col_wrap=ncols,
        kind="line", height=3, aspect=1.3,
        facet_kws={"sharey": False},
    )
    g.set_titles("{col_name}")
    g.set(xlim=(2040, 2100))
    g.figure.suptitle(f"{fixed} = {value}: comparing {varied}", y=1.02)
    return g

# --- 3. Make all six figures ------------------------------------------------
for value in target_order:                    # hold target fixed, compare bio limits
    g = plot_within(long, "target", value)
    g.savefig(f"compare_biolimit_target_{value}.png", dpi=150, bbox_inches="tight")

for value in bio_order:                       # hold bio limit fixed, compare targets
    g = plot_within(long, "bio_limit", value)
    g.savefig(f"compare_target_{value.replace(' ', '_')}.png", dpi=150, bbox_inches="tight")

plt.show()

# %%
columns = eu_emissions.iloc[:,0:5]
data = eu_emissions.iloc[:,5:].values
data = np.vstack(data).T
eu_scenarios = scmdata.ScmRun(
    data=data,
    index=np.arange(1750, 2101),
    columns=columns
)

# %%
for vdf in eu_scenarios.groupby("variable"):
    ax = vdf.convert_unit(vdf.get_unique_meta("unit")[-1]).lineplot(
        style="variable", legend=True, time_axis="year"
    ) 
    ax.legend(loc="center left", bbox_to_anchor=(1.05, 0.5))
    ax.set_xlim(2000,2100)
    plt.show()

# %%
for vdf in irish_scenarios.groupby("variable"):
    ax = vdf.convert_unit(vdf.get_unique_meta("unit")[-1]).lineplot(
        style="variable", legend=True, time_axis="year"
    )
    ax.legend(loc="center left", bbox_to_anchor=(1.05, 0.5))
    plt.show()
