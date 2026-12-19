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
import os

import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import scmdata
import xarray as xr

from fair import FAIR
from fair.io import read_properties
from fair.interface import fill, initialise
from fair.earth_params import seconds_per_year

from config import NATIONAL_EMISSIONS

# %%
df_methane = pd.read_csv("../data/FAIR-v1.5/config/CH4_lifetime.csv", index_col=0)
df_configs = pd.read_csv(
    "../data/FAIR-v1.5/config/calibrated_constrained_parameters.csv", index_col=0
)
df_landuse = pd.read_csv("../data/FAIR-v1.5/config/landuse_scale_factor.csv", index_col=0)
df_lapsi = pd.read_csv("../data/FAIR-v1.5/config/lapsi_scale_factor.csv", index_col=0)

# %%
progress = os.getenv("PROGRESS", "False").lower() in ("true", "1", "t")
constraint_set = os.getenv("CONSTRAINT_SET")
cal_v = os.getenv("CALIBRATION_VERSION")
fair_v = os.getenv("FAIR_VERSION")

# %%
# code from: https://github.com/chrisroadmap/fair-calibrate/blob/main/input/fair-2.1.3/v1.4/all-2022/constraining/05_constrained-ssp-projections.py
# data from: https://zenodo.org/records/10566813


def run_fair(emissions=False):
    f = FAIR(ch4_method="thornhill2021")

    f.define_time(1750, 2200, 1)

    # Define SSP scenarios
    scenarios = ["ssp119", "ssp126"]
    f.define_scenarios(scenarios)

    valid_all = df_configs.index
    f.define_configs(valid_all)
    species, properties = read_properties()
    species.remove("Halon-1202")
    species.remove("NOx aviation")
    species.remove("Contrails")
    f.define_species(species, properties)
    f.allocate()

    # # run with harmonized emissions
    # da_emissions = xr.load_dataarray(
    #     f"../../../../../output/fair-{fair_v}/v{cal_v}/{constraint_set}/emissions/"
    #     "ssps_harmonized_1750-2499.nc"
    # )

    # da = da_emissions.loc[dict(config="unspecified")][:550, ...]
    # fe = da.expand_dims(dim=["config"], axis=(2))
    # f.emissions = fe.drop("config") * np.ones((1, 1, output_ensemble_size, 1))

    f.fill_from_rcmip()

    # climate response
    fill(
        f.climate_configs["ocean_heat_capacity"],
        df_configs.loc[:, "clim_c1":"clim_c3"].values,
    )
    fill(
        f.climate_configs["ocean_heat_transfer"],
        df_configs.loc[:, "clim_kappa1":"clim_kappa3"].values,
    )  # not massively robust, since relies on kappa1, kappa2, kappa3 being in adjacent cols
    fill(
        f.climate_configs["deep_ocean_efficacy"],
        df_configs["clim_epsilon"].values.squeeze(),
    )
    fill(
        f.climate_configs["gamma_autocorrelation"],
        df_configs["clim_gamma"].values.squeeze(),
    )
    fill(f.climate_configs["sigma_eta"], df_configs["clim_sigma_eta"].values.squeeze())
    fill(f.climate_configs["sigma_xi"], df_configs["clim_sigma_xi"].values.squeeze())
    fill(f.climate_configs["seed"], df_configs["seed"])
    fill(f.climate_configs["stochastic_run"], True)
    fill(f.climate_configs["use_seed"], True)
    fill(f.climate_configs["forcing_4co2"], df_configs["clim_F_4xCO2"])

    # species level
    f.fill_species_configs()

    # carbon cycle
    fill(
        f.species_configs["iirf_0"], df_configs["cc_r0"].values.squeeze(), specie="CO2"
    )
    fill(
        f.species_configs["iirf_airborne"],
        df_configs["cc_rA"].values.squeeze(),
        specie="CO2",
    )
    fill(
        f.species_configs["iirf_uptake"],
        df_configs["cc_rU"].values.squeeze(),
        specie="CO2",
    )
    fill(
        f.species_configs["iirf_temperature"],
        df_configs["cc_rT"].values.squeeze(),
        specie="CO2",
    )

    # aerosol indirect
    fill(f.species_configs["aci_scale"], df_configs["aci_beta"].values.squeeze())
    fill(
        f.species_configs["aci_shape"],
        df_configs["aci_shape_so2"].values.squeeze(),
        specie="Sulfur",
    )
    fill(
        f.species_configs["aci_shape"],
        df_configs["aci_shape_bc"].values.squeeze(),
        specie="BC",
    )
    fill(
        f.species_configs["aci_shape"],
        df_configs["aci_shape_oc"].values.squeeze(),
        specie="OC",
    )

    # methane lifetime baseline and sensitivity
    fill(
        f.species_configs["unperturbed_lifetime"],
        df_methane.loc["historical_best", "base"],
        specie="CH4",
    )
    fill(
        f.species_configs["ch4_lifetime_chemical_sensitivity"],
        df_methane.loc["historical_best", "CH4"],
        specie="CH4",
    )
    fill(
        f.species_configs["ch4_lifetime_chemical_sensitivity"],
        df_methane.loc["historical_best", "N2O"],
        specie="N2O",
    )
    fill(
        f.species_configs["ch4_lifetime_chemical_sensitivity"],
        df_methane.loc["historical_best", "VOC"],
        specie="VOC",
    )
    fill(
        f.species_configs["ch4_lifetime_chemical_sensitivity"],
        df_methane.loc["historical_best", "NOx"],
        specie="NOx",
    )
    fill(
        f.species_configs["ch4_lifetime_chemical_sensitivity"],
        df_methane.loc["historical_best", "HC"],
        specie="Equivalent effective stratospheric chlorine",
    )
    fill(
        f.species_configs["lifetime_temperature_sensitivity"],
        df_methane.loc["historical_best", "temp"],
    )

    # correct land use  and LAPSI scale factor terms
    fill(
        f.species_configs["land_use_cumulative_emissions_to_forcing"],
        df_landuse.loc["historical_best", "CO2_AFOLU"],
        specie="CO2 AFOLU",
    )
    fill(
        f.species_configs["lapsi_radiative_efficiency"],
        df_lapsi.loc["historical_best", "BC"],
        specie="BC",
    )

    # emissions adjustments for N2O and CH4 (we don't want to make these defaults as people
    # might wanna run pulse expts with these gases)
    fill(f.species_configs["baseline_emissions"], 38.246272, specie="CH4")
    fill(f.species_configs["baseline_emissions"], 0.92661989, specie="N2O")
    fill(f.species_configs["baseline_emissions"], 19.41683292, specie="NOx")
    fill(f.species_configs["baseline_emissions"], 2.293964929, specie="Sulfur")
    fill(f.species_configs["baseline_emissions"], 348.4549732, specie="CO")
    fill(f.species_configs["baseline_emissions"], 60.62284009, specie="VOC")
    fill(f.species_configs["baseline_emissions"], 2.096765609, specie="BC")
    fill(f.species_configs["baseline_emissions"], 15.44571911, specie="OC")
    fill(f.species_configs["baseline_emissions"], 6.656462698, specie="NH3")
    fill(f.species_configs["baseline_emissions"], 0.92661989, specie="N2O")
    fill(f.species_configs["baseline_emissions"], 0.02129917, specie="CCl4")
    fill(f.species_configs["baseline_emissions"], 202.7251231, specie="CHCl3")
    fill(f.species_configs["baseline_emissions"], 211.0095537, specie="CH2Cl2")
    fill(f.species_configs["baseline_emissions"], 4544.519056, specie="CH3Cl")
    fill(f.species_configs["baseline_emissions"], 111.4920237, specie="CH3Br")
    fill(f.species_configs["baseline_emissions"], 0.008146006, specie="Halon-1211")
    fill(f.species_configs["baseline_emissions"], 0.000010554155, specie="SO2F2")
    fill(f.species_configs["baseline_emissions"], 0, specie="CF4")

    # aerosol direct
    for specie in [
        "BC",
        "CH4",
        "N2O",
        "NH3",
        "NOx",
        "OC",
        "Sulfur",
        "VOC",
        "Equivalent effective stratospheric chlorine",
    ]:
        fill(
            f.species_configs["erfari_radiative_efficiency"],
            df_configs[f"ari_{specie}"],
            specie=specie,
        )

    # forcing scaling
    for specie in [
        "CO2",
        "CH4",
        "N2O",
        "Stratospheric water vapour",
        "Light absorbing particles on snow and ice",
        "Land use",
    ]:
        fill(
            f.species_configs["forcing_scale"],
            df_configs[f"fscale_{specie}"].values.squeeze(),
            specie=specie,
        )

    for specie in [
        "CFC-11",
        "CFC-12",
        "CFC-113",
        "CFC-114",
        "CFC-115",
        "HCFC-22",
        "HCFC-141b",
        "HCFC-142b",
        "CCl4",
        "CHCl3",
        "CH2Cl2",
        "CH3Cl",
        "CH3CCl3",
        "CH3Br",
        "Halon-1211",
        "Halon-1301",
        "Halon-2402",
        "CF4",
        "C2F6",
        "C3F8",
        "c-C4F8",
        "C4F10",
        "C5F12",
        "C6F14",
        "C7F16",
        "C8F18",
        "NF3",
        "SF6",
        "SO2F2",
        "HFC-125",
        "HFC-134a",
        "HFC-143a",
        "HFC-152a",
        "HFC-227ea",
        "HFC-23",
        "HFC-236fa",
        "HFC-245fa",
        "HFC-32",
        "HFC-365mfc",
        "HFC-4310mee",
    ]:
        fill(
            f.species_configs["forcing_scale"],
            df_configs["fscale_minorGHG"].values.squeeze(),
            specie=specie,
        )

    # ozone
    for specie in [
        "CH4",
        "N2O",
        "Equivalent effective stratospheric chlorine",
        "CO",
        "VOC",
        "NOx",
    ]:
        fill(
            f.species_configs["ozone_radiative_efficiency"],
            df_configs[f"o3_{specie}"],
            specie=specie,
        )

    # tune down volcanic efficacy
    fill(f.species_configs["forcing_efficacy"], 0.6, specie="Volcanic")

    # initial condition of CO2 concentration (but not baseline for forcing calculations)
    fill(
        f.species_configs["baseline_concentration"],
        df_configs["cc_co2_concentration_1750"].values.squeeze(),
        specie="CO2",
    )

    # initial conditions
    initialise(f.concentration, f.species_configs["baseline_concentration"])
    initialise(f.forcing, 0)
    initialise(f.temperature, 0)
    initialise(f.cumulative_emissions, 0)
    initialise(f.airborne_emissions, 0)

    if emissions:
        for specie in emissions:
            for i, year in enumerate(range(1750, 2201)): # this is definitely not optimal, but just simple easy code
                f.emissions.loc[
                    dict(
                        scenario="ssp119",
                        specie=specie,
                        timepoints=slice(year, year+1),
                    )
                ] -= emissions[specie][i]
                f.emissions.loc[
                    dict(
                        scenario="ssp126",
                        specie=specie,
                        timepoints=slice(year, year+1),
                    )
                ] -= emissions[specie][i]


    f.run(progress=progress)
    return f

# %%
ire_ems_df = pd.read_csv(NATIONAL_EMISSIONS)

# %%
ire_ems_df

# %%
co2f.iloc[0, 10:461]

# %%
f.forcing_sum

# %%
fair_temps = []
fair_forcings = []
for scen in ire_ems_df['scenario'].unique():
    emissions = {}
    df = ire_ems_df.loc[ire_ems_df['scenario'] == scen]
    
    co2f = df.loc[df['variable'] == 'Emissions|CO2|MAGICC Fossil and Industrial']
    emissions['CO2 FFI'] = co2f.iloc[0, 10:461].values / 1_000_000

    co2A = df.loc[df['variable'] == 'Emissions|CO2|MAGICC AFOLU']
    emissions['CO2 AFOLU'] = co2A.iloc[0, 10:461].values / 1_000_000

    ch4 = df.loc[df['variable'] == 'Emissions|CH4']
    emissions['CH4'] = ch4.iloc[0, 10:461].values / 1_000

    n2o = df.loc[df['variable'] == 'Emissions|N2O']
    emissions['N2O'] = n2o.iloc[0, 10:461].values / 1_000

    # Temperature delta
    f_base = run_fair()
    f = run_fair(emissions=emissions)

    temp_base = f_base.temperature.loc[
        dict(layer=0, timebounds=slice(2020, 2100))
    ].mean(dim="config")
    temp = f.temperature.loc[
        dict(layer=0, timebounds=slice(2020, 2100))
    ].mean(dim="config")
    delta = temp_base - temp

    df = delta.to_pandas().T
    df["eval_scen"] = scen
    df = df.set_index(["eval_scen"], append=True)
    fair_temps.append(df)

    # Forcing delta
    f_base = run_fair()
    f = run_fair(emissions=emissions)

    temp_base = f_base.temperature.loc[
        dict(layer=0, timebounds=slice(2020, 2100))
    ].mean(dim="config")
    temp = f.temperature.loc[
        dict(layer=0, timebounds=slice(2020, 2100))
    ].mean(dim="config")
    delta = temp_base - temp

    df = delta.to_pandas().T
    df["eval_scen"] = scen
    df = df.set_index(["eval_scen"], append=True)
    fair_temps.append(df)

temp_df = pd.concat(fair_temps)

# %% [markdown]
# # Synthetic Scenarios

# %%
test_df = ire_ems_df.copy()
for col in range(311, test_df.shape[1]):
    test_df.iloc[:, col] = test_df.iloc[:,310]

tn2 = test_df.loc[test_df['scenario'] == 'TN compliant 1.5C world'].copy()
tn3 = tn2.copy()
tn4 = tn2.copy()
tn5 = tn2.copy()
tn6 = tn2.copy()
tn7 = tn2.copy()
tn8 = tn2.copy()

tn2.scenario = 'TN2'
tn3.scenario = 'TN3'
tn4.scenario = 'TN4'
tn5.scenario = 'TN5'
tn6.scenario = 'TN6'
tn7.scenario = 'TN7'
tn8.scenario = 'TN8'

for col in range(281, test_df.shape[1]):
    tn2.loc[tn2['variable'] == 'Emissions|CH4', tn2.columns[col]] = tn2.loc[tn2['variable'] == 'Emissions|CH4'].iloc[:, 280] * 1.2
    tn3.loc[tn3['variable'] == 'Emissions|CH4', tn3.columns[col]] = tn3.loc[tn3['variable'] == 'Emissions|CH4'].iloc[:, 280] * 1.1
    tn4.loc[tn4['variable'] == 'Emissions|CH4', tn4.columns[col]] = tn4.loc[tn4['variable'] == 'Emissions|CH4'].iloc[:, 280] * 0.9
    tn5.loc[tn5['variable'] == 'Emissions|CH4', tn5.columns[col]] = tn5.loc[tn5['variable'] == 'Emissions|CH4'].iloc[:, 280] * 0.8
    tn6.loc[tn3['variable'] == 'Emissions|CH4', tn6.columns[col]] = tn6.loc[tn6['variable'] == 'Emissions|CH4'].iloc[:, 280] * 0.7
    tn7.loc[tn4['variable'] == 'Emissions|CH4', tn7.columns[col]] = tn7.loc[tn7['variable'] == 'Emissions|CH4'].iloc[:, 280] * 0.6
    tn8.loc[tn5['variable'] == 'Emissions|CH4', tn8.columns[col]] = tn8.loc[tn8['variable'] == 'Emissions|CH4'].iloc[:, 280] * 0.5

tn_df = pd.concat([tn2, tn3, tn4, tn5, tn6, tn7, tn8], ignore_index=True)

test_df = test_df[(test_df['scenario'] != 'BAU (LUR)') & (test_df['scenario'] != 'Net zero AFOLU (livestock protein, LUR)')].reset_index()

# %%
test_df.loc[test_df['variable'] == 'Emissions|CH4'].iloc[:,280:]

# %%
tn_df

# %%
fair_temps = []
fair_forcings = []
for scen in tn_df['scenario'].unique():
    emissions = {}
    df = tn_df.loc[tn_df['scenario'] == scen]
    TN = test_df.loc[test_df['scenario'] == 'TN compliant 1.5C world']
    
    co2f = TN.loc[TN['variable'] == 'Emissions|CO2|MAGICC Fossil and Industrial']
    emissions['CO2 FFI'] = co2f.iloc[0, 10:461].values / 1_000_000

    co2A = TN.loc[TN['variable'] == 'Emissions|CO2|MAGICC AFOLU']
    emissions['CO2 AFOLU'] = co2A.iloc[0, 10:461].values / 1_000_000

    ch4 = df.loc[df['variable'] == 'Emissions|CH4']
    emissions['CH4'] = ch4.iloc[0, 10:461].values / 1_000

    n2o = df.loc[df['variable'] == 'Emissions|N2O']
    emissions['N2O'] = n2o.iloc[0, 10:461].values / 1_000

    # RUN FAIR
    f_base = run_fair()
    f = run_fair(emissions=emissions)
    
    # Temperature delta
    temp_base = f_base.temperature.loc[
        dict(layer=0, timebounds=slice(2020, 2100))
    ].mean(dim="config")
    temp = f.temperature.loc[
        dict(layer=0, timebounds=slice(2020, 2100))
    ].mean(dim="config")
    delta = temp_base - temp

    df = delta.to_pandas().T
    df["eval_scen"] = scen
    df = df.set_index(["eval_scen"], append=True)
    fair_temps.append(df)

    # Forcing delta
    force_base = f_base.forcing_sum.loc[
        dict(timebounds=slice(2020, 2100))
    ].mean(dim="config")
    force = f.forcing_sum.loc[
        dict(timebounds=slice(2020, 2100))
    ].mean(dim="config")
    delta = force_base - force

    df = delta.to_pandas().T
    df["eval_scen"] = scen
    df = df.set_index(["eval_scen"], append=True)
    fair_forcings.append(df)

temp_df = pd.concat(fair_temps)
forcing_df = pd.concat(fair_forcings)

# %%
fig, ax = plt.subplots(nrows=1, ncols=2, figsize=(16,8))
for i, ssp in enumerate(['ssp119', 'ssp126']):
    for scen in tn_df['scenario'].unique():
        ax[i].plot(temp_df.loc[(ssp, scen)], label=scen)
    ax[i].legend()
    ax[i].set_title(ssp)
    ax[i].grid(True)
    ax[i].set_ylim(0.0025, 0.0035)

# %%
fig, ax = plt.subplots(nrows=1, ncols=2, figsize=(16,8))
for i, ssp in enumerate(['ssp119', 'ssp126']):
    for scen in tn_df['scenario'].unique():
        ax[i].plot(forcing_df.loc[(ssp, scen)], label=scen)
    ax[i].legend()
    ax[i].set_title(ssp)
    ax[i].grid(True)
    ax[i].set_ylim(0.004, 0.006)

# %%
