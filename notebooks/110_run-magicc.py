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
# # MAGICC
# ### run the emissions scenarios in the climate model to produce temperatures


# %%
# Docs on MAGICC and link to download can be found at:
# https://magicc.org/

# Model description is provided by Meinshausen et al. 2011 (https://acp.copernicus.org/articles/11/1417/2011/)

# %%
import json
import os
import warnings

import dotenv
import logging
import matplotlib.pyplot as plt
import openscm_runner.run
import scmdata
import seaborn as sns
import tqdm.autonotebook as tqdman
from openscm_runner.adapters import MAGICC7

from config import EMISSIONS_TO_RUN, MAGICC_RESULTS

# %%
# for probabilistic ensemble

SCENARIO_BATCH_SIZE = 40
N_CFGS_TO_RUN = 5
# SCENARIO_BATCH_SIZE = 20
# N_CFGS_TO_RUN = 20
# SCENARIO_BATCH_SIZE = 8
# N_CFGS_TO_RUN = 600

# %%
warnings.simplefilter("ignore", category=FutureWarning)

# %%
dotenv.load_dotenv()

# %%
os.environ["MAGICC_CONFIG_FILE"]

# %%
os.environ["MAGICC_EXECUTABLE_7"]

# %%
os.environ.get("DYLD_LIBRARY_PATH", None)

# %%
MAGICC7.get_version()

# %%
input_emissions = scmdata.ScmRun(EMISSIONS_TO_RUN)
input_emissions.timeseries()

# %%
input_emissions

# %%
with open(os.environ["MAGICC_CONFIG_FILE"]) as fh:
    cfgs_raw = json.load(fh)

base_cfgs = [
    {
        "run_id": c["paraset_id"],
        **{k.lower(): v for k, v in c["nml_allcfgs"].items()},
    }
    for c in cfgs_raw["configurations"]
]


# %%
startyear = 1750
common_cfg = {
    "startyear": startyear,
    "endyear": 2100,
    "co2_switchfromconc2emis_year": startyear,
    "ch4_switchfromconc2emis_year": startyear,
    "n2o_switchfromconc2emis_year": startyear,
    "fgas_switchfromconc2emis_year": startyear,
    "mhalo_switchfromconc2emis_year": startyear,
    "ch4_incl_ch4ox": 1,
    "ch4_lastbudgetyear": 1800,
    "ch4_budget_avgyears": 10,
    "ch4_feed_yrstart": 1800,
    "n2o_lastbudgetyear": 1800,
    "n2o_budget_avgyears": 10,
    "n2o_feed_yrstart": 1800,
    "out_dynamic_vars": [
        "DAT_SURFACE_TEMP",
        "DAT_CO2_CONC",
        "DAT_CH4_CONC",
        "DAT_N2O_CONC",
    ],
    "out_ascii_binary": "BINARY",
    "out_binary_format": 2,
}

# %%
run_config = [
    {
        **common_cfg,
        **base_cfg,
    }
    for base_cfg in base_cfgs[:N_CFGS_TO_RUN]
]
len(run_config)

# %% [markdown]
# Run the scenarios in batches

# %%
len(input_emissions.get_unique_meta("scenario"))

# %%
scenario_batches = []
tmp = []
for i, sdf in enumerate(input_emissions.groupby("scenario")):
    if i > 0 and i % SCENARIO_BATCH_SIZE == 0:
        scenario_batches.append(scmdata.run_append(tmp))
        tmp = []

    tmp.append(sdf)
else:
    scenario_batches.append(scmdata.run_append(tmp))

# %%
for b in scenario_batches:
    print(len(b.get_unique_meta("scenario")))

# %%
magicc_res_raw = []
for scenario_batch in tqdman.tqdm(scenario_batches, desc="Scenario batch"):
    tmp = openscm_runner.run.run(
        climate_models_cfgs={
            "MAGICC7": run_config,
        },
        scenarios=scenario_batch,
        output_variables=(
            # "Emissions|CO2|MAGICC Fossil and Industrial",
            # "Emissions|CO2|MAGICC AFOLU",
            # "Emissions|CH4",
            # "Emissions|N2O",
            # "Atmospheric Concentrations|CO2",
            # "Atmospheric Concentrations|CH4",
            # "Atmospheric Concentrations|N2O",
            # "Effective Radiative Forcing",
            # "Effective Radiative Forcing|CO2",
            # "Effective Radiative Forcing|CH4",
            # "Effective Radiative Forcing|N2O",
            "Surface Air Temperature Change",
        ),
    )
    magicc_res_raw.append(tmp)

magicc_res_raw = scmdata.run_append(magicc_res_raw)

# %%
magicc_res_raw

# %%
import warnings

# Filter out all warnings
warnings.filterwarnings("ignore", category=Warning)

# %%
magicc_res = magicc_res_raw.filter(region="World")
for vdf in magicc_res.groupby("variable"):
    ax, _ = vdf.convert_unit(vdf.get_unique_meta("unit")[-1]).plumeplot(
        quantile_over="run_id",
    )
    # sns.move_legend(ax, loc="center left", bbox_to_anchor=(1.05, 0.5))
    ax.legend().remove()
    plt.show()

# %%
MAGICC_RESULTS.parent.mkdir(parents=True, exist_ok=True)
magicc_res.to_csv(MAGICC_RESULTS)
