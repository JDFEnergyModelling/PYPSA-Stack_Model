import pypsa
import pandas as pd
import numpy as np  # For generating varying load and renewable profiles

# Create an empty network
network = pypsa.Network()

# Define hourly snapshots for a month (e.g., January 2025, 31 days = 744 hours)
start_date = "2025-01-01"
num_hours = 365 * 24
network.snapshots = pd.date_range(start_date, periods=num_hours, freq="h")

# Add 6 buses representing expanded UK regions (more representative zonal division)
regions = ["Scotland", "North England", "Midlands", "Wales", "South West England", "South East England"]
for region in regions:
    network.add("Bus", region)

# Assign approximate coordinates (longitude as x, latitude as y) for spatial plotting
network.buses.at["Scotland", "x"] = -4
network.buses.at["Scotland", "y"] = 57
network.buses.at["North England", "x"] = -2
network.buses.at["North England", "y"] = 55
network.buses.at["Midlands", "x"] = -1.5
network.buses.at["Midlands", "y"] = 52.5
network.buses.at["Wales", "x"] = -3.5
network.buses.at["Wales", "y"] = 52
network.buses.at["South West England", "x"] = -3
network.buses.at["South West England", "y"] = 51
network.buses.at["South East England", "x"] = 0
network.buses.at["South East England", "y"] = 51

# Add transmission lines with meshed topology (more realistic than chain; capacities in MW ~GW scale)
# Approximate capacities based on ESO boundaries (e.g., Scotland-North ~6 GW)
network.add("Line", "Scotland-North", bus0="Scotland", bus1="North England", s_nom=6000, x=0.1)
network.add("Line", "North-Midlands", bus0="North England", bus1="Midlands", s_nom=5000, x=0.1)
network.add("Line", "Midlands-South East", bus0="Midlands", bus1="South East England", s_nom=5000, x=0.1)
network.add("Line", "North-Wales", bus0="North England", bus1="Wales", s_nom=3000, x=0.1)
network.add("Line", "Wales-Midlands", bus0="Wales", bus1="Midlands", s_nom=3000, x=0.1)
network.add("Line", "Wales-South West", bus0="Wales", bus1="South West England", s_nom=4000, x=0.1)
network.add("Line", "South West-South East", bus0="South West England", bus1="South East England", s_nom=5000, x=0.1)

# Define generator types and marginal costs (realistic values in €/MWh)
gen_types = {
    "wind": {"marginal_cost": 0, "carrier": "wind"},
    "solar": {"marginal_cost": 0, "carrier": "solar"},
    "hydro": {"marginal_cost": 5, "carrier": "hydro"},
    "nuclear": {"marginal_cost": 10, "carrier": "nuclear"},
    "biomass": {"marginal_cost": 30, "carrier": "biomass"},
    "gas": {"marginal_cost": 60, "carrier": "gas"}
}

# Add multiple generators per bus with varied capacities (MW ~GW scale, based on UK 2024/2025 data distribution)
# e.g., Higher wind in North/Scotland, solar in South, nuclear site-specific
region_gens = {
    "Scotland": {"wind": 10000, "hydro": 2000, "gas": 3000},
    "North England": {"wind": 5000, "biomass": 4000, "gas": 8000},
    "Midlands": {"wind": 2000, "solar": 3000, "nuclear": 2000, "gas": 6000},
    "Wales": {"wind": 3000, "solar": 1000, "hydro": 500, "gas": 2000},
    "South West England": {"wind": 2000, "solar": 4000, "nuclear": 3000, "gas": 4000},
    "South East England": {"wind": 5000, "solar": 5000, "gas": 10000}
}

for region, gens in region_gens.items():
    for gen_type, capacity in gens.items():
        network.add("Generator", f"{gen_type.capitalize()} {region}",
                    bus=region,
                    p_nom=capacity,
                    marginal_cost=gen_types[gen_type]["marginal_cost"],
                    carrier=gen_types[gen_type]["carrier"])

# Add time-varying availability (p_max_pu) for wind and solar (capacity factors 0-1, sine-based with region-specific phase)
hours = np.arange(num_hours)
renewable_gens = [g for g in network.generators.index if "Wind" in g or "Solar" in g]
p_max_pu_data = {}
for gen in renewable_gens:
    # Region-specific phase shift for realism (e.g., wind peaks differ North vs South)
    phase = np.pi / 2 if "Scotland" in gen or "North" in gen else 0  # Northern regions phase-shifted
    if "Wind" in gen:
        # Wind: higher variability, average ~0.4-0.6
        cf_series = 0.5 + 0.4 * np.sin(2 * np.pi * hours / 48 + phase)  # 2-day cycle
    else:  # Solar
        # Solar: daily peaks, lower in winter (January)
        cf_series = 0.2 + 0.3 * np.abs(np.sin(2 * np.pi * hours / 24 + phase))  # Scaled down for winter
    p_max_pu_data[gen] = np.clip(cf_series, 0, 1)

network.generators_t.p_max_pu = pd.DataFrame(p_max_pu_data, index=network.snapshots)

# Add loads to each bus
for region in regions:
    network.add("Load", f"Load {region}", bus=region)

# Create varying load profiles: base scaled per region + sine variation (total base ~25 GW, higher in South East)
base_loads = {"Scotland": 3000, "North England": 5000, "Midlands": 5000, "Wales": 2000,
              "South West England": 3000, "South East England": 10000}  # MW, sum ~25 GW
variation = 10000 * np.sin(2 * np.pi * hours / 24) / 4  # Scaled variation (~2500 MW peak total)
load_data = {}
for region in regions:
    load_series = base_loads[region] + (variation * base_loads[region] / sum(base_loads.values()))  # Proportional variation
    load_data[f"Load {region}"] = load_series

# Set the time series for loads
network.loads_t.p_set = pd.DataFrame(load_data, index=network.snapshots)

# Run multi-period optimization (economic dispatch over all snapshots, including transmission)
status, condition = network.optimize(solver_name="highs")
if status != "ok":
    raise RuntimeError(f"Optimization failed: {condition}")

# Print results (optional, for verification during build)
print("Objective (total cost over the month):", network.objective)
print("\nTotal generation over the month (MWh):")
print(network.generators_t.p.sum())  # Sum dispatch across time for each generator

# Save the solved network to NetCDF file
network.export_to_netcdf("solved_network.nc")
print("Solved network saved to 'solved_network.nc'.")