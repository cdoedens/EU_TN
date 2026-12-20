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
import scmdata
import pandas as pd
from config import EU_MAGICC_EMISSIONS

# %%
eu_emissions = pd.read_csv(EU_MAGICC_EMISSIONS)

# %%

# %%
# columns = {"scenario": [], "variable": [], "unit": []}
# for scen_data, scen_name in full_ire_ems:
#     for tmp_data, metadata in scen_data:
#         data.append(tmp_data)
#         columns["scenario"].append(scen_name)
#         columns["variable"].append(metadata["variable"])
#         columns["unit"].append(metadata["unit"])
columns = eu_emissions.iloc[:,0:5]
data = eu_emissions.iloc[:,5:].values
data = np.vstack(data).T
# columns = {
#     "model": "CPD",
#     "region": "World",
#     **columns,
# }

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
    plt.show()


# %%
# Converts values and units used in the Wheatley historical data "allgas_irl.csv" into units used by MAGICC
def convert_units(row):
    if row["units"] == "Pg C/yr":
        return pd.Series([row["value"] * 1_000_000 * (44.01 / 12.011), "kt CO2/yr"])
    elif row["units"] == "Tg N":
        return pd.Series([row["value"] * 1_000 * (44.013 / 28.0134), "kt N2O/yr"])
    elif row["units"] == "Tg CH4":
        return pd.Series([row["value"] * 1_000, "kt CH4/yr"])
    else:
        return pd.Series([row["value"], row["units"]])


# Linearly interpolates the missing values between emissions years
def interpolate_zeros(lst):
    n = len(lst)
    indices = [i for i, x in enumerate(lst) if x == 0]
    for index in indices:
        left = right = index
        while left > 0 and lst[left] == 0:
            left -= 1
        while right < n and lst[right] == 0:
            right += 1
        if left < 0 or right >= n or lst[left] == 0 or lst[right] == 0:
            continue
        lst[index] = lst[left] + (lst[right] - lst[left]) * (index - left) / (
            right - left
        )
    return lst


# %%
# historical irish emissions

ire_historical[["value", "units"]] = ire_historical.apply(
    convert_units, axis=1
)  # apply the unit conversion from above
ire_historical = ire_historical.sort_values(
    by="year", ascending=True
)  # order emissions by "year" so data can be pulled out and used in correct order

# %%
start_year = 1745

# %%
# future irish emissions pathways
# https://epmg.netlify.app/TIM-Carbon-Budget-August_2024/results/overview/emissions-and-cost?scen1=bau-wem-fx&scen2=mitigation_cb2024-350mt&diff=false
ire_future = pd.read_csv("../data/irish_emissions/CCAC-scens.csv")

# %%
ire_future["2020"]

# %%
full_ire_ems = []  # to store full time series of emissions

for scenario_name in ire_future.Scenario.unique():
    scenario = ire_future[ire_future["Scenario"] == scenario_name]

    co2_f = (
        ire_historical[ire_historical["gas"] == "co2"].value.to_list()
        + [
            float(val)
            for val in scenario[scenario["Gas"] == "CO2_Fossil"].iloc[0, 2:].to_list()
        ]
        + [0] * 400
    )

    co2_A = (
        ire_historical[ire_historical["gas"] == "lulucf"].value.to_list()
        + [
            float(val)
            for val in scenario[scenario["Gas"] == "CO2_AFOLU"].iloc[0, 2:].to_list()
        ]
        + [0] * 400
    )

    ch4 = (
        ire_historical[ire_historical["gas"] == "ch4"].value.to_list()
        + [
            float(val)
            for val in scenario[scenario["Gas"] == "CH4"].iloc[0, 2:].to_list()
        ]
        + [0] * 400
    )
    n2o = (
        ire_historical[ire_historical["gas"] == "n2o"].value.to_list()
        + [
            float(val)
            for val in scenario[scenario["Gas"] == "N2O"].iloc[0, 2:].to_list()
        ]
        + [0] * 400
    )

    scen = (
        (mag, {"variable": v, "unit": u})
        for mag, v, u in (
            (co2_f, "Emissions|CO2|MAGICC Fossil and Industrial", "kt CO2/yr"),
            (co2_A, "Emissions|CO2|MAGICC AFOLU", "kt CO2/yr"),
            (ch4, "Emissions|CH4", "kt CH4/yr"),
            (n2o, "Emissions|N2O", "kt N2O/yr"),
        )
    )
    full_ire_ems.append((scen, scenario_name))

# %%
# Clean and prepare the data from the scenarios that have just been made, so that it can be passed into and read by MAGICC
data = []
columns = {"scenario": [], "variable": [], "unit": []}
for scen_data, scen_name in full_ire_ems:
    for tmp_data, metadata in scen_data:
        data.append(tmp_data)
        columns["scenario"].append(scen_name)
        columns["variable"].append(metadata["variable"])
        columns["unit"].append(metadata["unit"])

data = np.vstack(data).T
columns = {
    "model": "CPD",
    "region": "World",
    **columns,
}

irish_scenarios = scmdata.ScmRun(
    data=data,
    index=np.arange(start_year, 2501),
    columns=columns,
)

# %%
for vdf in irish_scenarios.groupby("variable"):
    ax = vdf.convert_unit(vdf.get_unique_meta("unit")[-1]).lineplot(
        style="variable", legend=True, time_axis="year"
    )
    ax.legend(loc="center left", bbox_to_anchor=(1.05, 0.5))
    plt.show()

# %%
NATIONAL_EMISSIONS.parent.mkdir(parents=True, exist_ok=True)
irish_scenarios.to_csv(NATIONAL_EMISSIONS)
