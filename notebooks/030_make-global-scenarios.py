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
# # Create global scenarios
# ### The emissions scenarios that are put into MAGICC

# %%
import matplotlib.pyplot as plt
import scmdata
import tqdm.autonotebook as tqdman
import datetime as dt
import pandas as pd

from config import (
    EU_MAGICC_EMISSIONS,
    BASELINE_ATTRIBUTION_SCENARIO_SEPARATOR,
    BASELINE_SCENARIOS,
    EMISSIONS_TO_RUN,
    RCMIP_SCENARIO_EMISSIONS_CLEAN,
)

# %%
eu_emissions = scmdata.ScmRun(EU_MAGICC_EMISSIONS)

# %%
# The EU data splits methane into sub-categories (e.g. "Emissions|CH4|Biogenic",
# "Emissions|CH4|Fossil"), but the global scenarios only have "Emissions|CH4".
# Sum the parts so the EU methane lines up with (and is subtracted from) the
# global total, rather than being silently dropped.
eu_ts = eu_emissions.timeseries()
is_ch4_part = eu_ts.index.get_level_values("variable").str.startswith("Emissions|CH4|")
if is_ch4_part.any():
    group_levels = [n for n in eu_ts.index.names if n != "variable"]
    ch4_total = eu_ts[is_ch4_part].groupby(group_levels).sum(min_count=1)
    ch4_total["variable"] = "Emissions|CH4"
    ch4_total = ch4_total.set_index("variable", append=True).reorder_levels(
        eu_ts.index.names
    )
    eu_emissions = scmdata.ScmRun(pd.concat([eu_ts[~is_ch4_part], ch4_total]))

eu_emissions.get_unique_meta("variable")

# %%
RCMIP_SCENARIO_EMISSIONS_CLEAN

# %%
# Some of the data is in 10 year time steps, so this interpolates
# the data linearly so we have annual resolution

baseline_scenario_emissions = scmdata.ScmRun(RCMIP_SCENARIO_EMISSIONS_CLEAN)
baseline_df = baseline_scenario_emissions.timeseries()
inter_baseline_df = baseline_df.interpolate(method="linear", axis=1)
baseline_scenario_emissions_interpolated = scmdata.ScmRun(inter_baseline_df)


# %%
"""
Subtracts EU emissions from global emissions, as per the "all-but-one" approach for emissions attribution.
For more details see Trudinger & Enting (2005), Part 5. Residual Attribution Method.
https://link.springer.com/article/10.1007/s10584-005-6012-2
"""
to_run = []
for baseline_scenario in tqdman.tqdm(BASELINE_SCENARIOS, desc="baseline scenarios"):
    baseline_emissions = baseline_scenario_emissions_interpolated.filter(
        scenario=baseline_scenario
    )

    to_run.append(baseline_emissions)

    for eu_scenario in tqdman.tqdm(
        eu_emissions.groupby("scenario"),
        desc="attribution scenarios",
        leave=False,
    ):
        eu_vars = set(eu_scenario.get_unique_meta("variable"))
        baseline_vars = set(baseline_emissions.get_unique_meta("variable"))
        unmatched = eu_vars - baseline_vars
        assert not unmatched, (
            f"EU variables with no matching global variable (would be dropped): {unmatched}"
        )
        # one timeseries per variable, otherwise the subtraction is ambiguous
        assert eu_scenario.shape[0] == len(eu_vars), eu_scenario.meta

        unchanged_vars = list(baseline_vars - eu_vars)

        to_update = baseline_emissions.filter(variable=unchanged_vars, keep=False)

        baseline_scenario = to_update.get_unique_meta("scenario", True)
        assert BASELINE_ATTRIBUTION_SCENARIO_SEPARATOR not in baseline_scenario

        eu_scenario_name = eu_scenario.get_unique_meta("scenario", True)
        assert BASELINE_ATTRIBUTION_SCENARIO_SEPARATOR not in eu_scenario_name

        new_scenario = f"{baseline_scenario}{BASELINE_ATTRIBUTION_SCENARIO_SEPARATOR}{eu_scenario_name}"
        new_model = "delta"
        delta_emissions = to_update.subtract(
            eu_scenario,
            op_cols={
                "scenario": new_scenario,
                "model": "delta",
            },
        )
        assert set(delta_emissions.get_unique_meta("variable")) == eu_vars, (
            delta_emissions.get_unique_meta("variable")
        )

        unchanged = baseline_emissions.filter(variable=unchanged_vars).copy()
        unchanged["scenario"] = new_scenario
        unchanged["model"] = new_model

        delta_scenario = scmdata.run_append([unchanged, delta_emissions])
        # assert (
        #     len(delta_scenario.get_unique_meta("variable")) == 52
        # ), delta_scenario.get_unique_meta("variable")

        to_run.append(delta_scenario)

to_run = scmdata.run_append(to_run)

# %%
for vdf in to_run.filter(variable=["*CO2*", "*CH4*", "*N2O*"]).groupby("variable"):
    ax = vdf.convert_unit(vdf.get_unique_meta("unit")[-1]).lineplot(
        style="variable", legend=True, time_axis="year"
    )
    ax.legend(loc="center left", bbox_to_anchor=(1.05, 0.5))
    plt.xlim(2020, 2100)
    plt.show()

# %%
to_run = to_run.filter(year=range(1750, 2100))

# %%
EMISSIONS_TO_RUN.parent.mkdir(parents=True, exist_ok=True)
to_run.to_csv(EMISSIONS_TO_RUN)
