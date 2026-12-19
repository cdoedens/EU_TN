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
# # Calculate national contributions


# %%
import matplotlib.pyplot as plt
import scmdata
import seaborn as sns
import tqdm.autonotebook as tqdman
import datetime as dt
import numpy as np
from matplotlib.ticker import FuncFormatter
import pandas as pd

from config import (
    MAGICC_RESULTS,
    BASELINE_ATTRIBUTION_SCENARIO_SEPARATOR,
    DELTAS,
)

# %%
magicc_output = scmdata.ScmRun(MAGICC_RESULTS)

# %%
baselines = []
for sdf in tqdman.tqdm(magicc_output.groupby("scenario"), desc="scenarios"):
    scenario = sdf.get_unique_meta("scenario", True)
    if BASELINE_ATTRIBUTION_SCENARIO_SEPARATOR not in scenario:
        baselines.append(sdf)

baselines = scmdata.run_append(baselines)

# %%
# Subtract the scenario WITHOUT national emissions from the baseline scenario WITH the national emissions.
# The difference is the attributable contribution to climate change for that scenario
# For more details see Trudinger & Enting (2005), Part 5. Residual Attribution Method.
# https://link.springer.com/article/10.1007/s10584-005-6012-2
deltas = []
for sdf in tqdman.tqdm(magicc_output.groupby("scenario"), desc="scenarios"):
    scenario = sdf.get_unique_meta("scenario", True)
    if BASELINE_ATTRIBUTION_SCENARIO_SEPARATOR not in scenario:
        continue
    baseline_scenario, attribution_scenario = scenario.split(
        BASELINE_ATTRIBUTION_SCENARIO_SEPARATOR
    )
    baseline_scenario_output = magicc_output.filter(scenario=baseline_scenario)
    delta = baseline_scenario_output.subtract(
        sdf,
        op_cols={
            "scenario": attribution_scenario,
            "model": "delta",
        },
    )
    delta["baseline"] = baseline_scenario

    deltas.append(delta)

deltas = scmdata.run_append(deltas)

# %%
deltas["scenario"].unique()

# %%
DELTAS.parent.mkdir(parents=True, exist_ok=True)
deltas.to_csv(DELTAS)
