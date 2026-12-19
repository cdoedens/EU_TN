# %%
"""
Configuration shared across notebooks
"""

# %%
from __future__ import annotations

# %%
from pathlib import Path

# %%
RUN_ID = "0001"
"""
ID for this run.

The paths are set up so that, if you increment the run ID,
basically everything has to be done from scratch.
This might not be the desired behaviour, but it serves
as a method for doing multiple runs with different
configuration, which can then be tweaked.
"""
DATA_DIR = Path(__file__).parent.parent / "data" / RUN_ID

# %%
FIG_DIR = Path(__file__).parent.parent / "figures" / RUN_ID

# %%
# Both of the below datasets must be explicitly downloaded and added to the directory

# TN-IE emissions come from the paper:
# Wheatley, J. (2023). Temperature neutrality and Irish methane policy. Climate Policy, 23(10), 1229–1242.
# https://doi.org/10.1080/14693062.2023.2191921
TN_IE_EMISSIONS = (
    Path(__file__).parent.parent / "data" / "irish_emissions" / "allgas_irl.csv"
)

# Historical emissions for low-income countries:
# Gütschow, J.; Jeﬀery, L.; Gieseke, R. (2019): The PRIMAP-hist national historical emissions time
# series v2.0 (1850-2016). GFZ Data Services.https://doi.org/10.5880/PIK.2019.001
PRIMAP_EMISSIONS = (
    Path(__file__).parent.parent
    / "data"
    / "PRIMAP-hist_v2.0_11-Dec-2018"
    / "PRIMAP-hist_v2.0_11-Dec-2018.csv"
)

# %%
# Nicholls ZRJ, Meinshausen M, Lewis J, Gieseke R, Dommenget D, Dorheim K, et al. Reduced Complexity Model Intercomparison
# Project Phase 1: introduction and evaluation of global-mean temperature response.
# Geosci Model Dev. 2020 Oct 31;13(11):5175–90.
RCMIP_EMISSIONS_FNAME = "rcmip-emissions-annual-means-v5-1-0.csv"
RCMIP_EMISSIONS_RAW_DIR = DATA_DIR / "raw" / "rcmip"
RCMIP_EMISSIONS_URL = "https://rcmip-protocols-au.s3-ap-southeast-2.amazonaws.com/v5.1.0/rcmip-emissions-annual-means-v5-1-0.csv"
RCMIP_EMISSIONS_FILE_HASH = (
    "2af9f90c42f9baa813199a902cdd83513fff157a0f96e1d1e6c48b58ffb8b0c1"
)

# %%
RCMIP_SCENARIO_EMISSIONS_CLEAN = (
    DATA_DIR
    / "interim"
    / "rcmip"
    / "clean_scenario_rcmip-emissions-annual-means-v5-1-0.csv"
)

# %%
# other baseline scenarios can be added here
BASELINE_SCENARIOS = [
    "ssp245",
]
BASELINE_ATTRIBUTION_SCENARIO_SEPARATOR = "___"

# %%
NATIONAL_EMISSIONS = (
    DATA_DIR / "interim" / "national-emissions" / "national-emissions.csv"
)
EMISSIONS_TO_RUN = DATA_DIR / "interim" / "emissions-to-run" / "emissions-to-run.csv"
MAGICC_RESULTS = DATA_DIR / "interim" / "magicc-output" / "magicc-results.csv"
DELTAS = DATA_DIR / "interim" / "deltas-data" / "deltas.csv"
TEMPERATURE_CONTRIBUTIONS = (
    DATA_DIR / "interim" / "deltas-data" / "temperature-contributions.csv"
)
