import pypsa
import pandas as pd
import numpy as np  # For generating varying load profile

# Create an empty network
network = pypsa.Network()

# Define hourly snapshots for a month (e.g., January 2025, 31 days = 744 hours)
start_date = "2025-01-01"
num_hours = 31 * 24
network.snapshots = pd.date_range(start_date, periods=num_hours, freq="h")

# Add 4 buses representing UK regions
regions = ["Scotland", "North England", "Midlands", "South England"]
for region in regions:
    network.add("Bus", region)

# Assign approximate coordinates (longitude as x, latitude as y) for spatial plotting
network.buses.at["Scotland", "x"] = -4
network.buses.at["Scotland", "y"] = 57
network.buses.at["North England", "x"] = -2
network.buses.at["North England", "y"] = 54
network.buses.at["Midlands", "x"] = -1.5
network.buses.at["Midlands", "y"] = 52.5
network.buses.at["South England", "x"] = -1
network.buses.at["South England", "y"] = 51

# Add transmission lines connecting the regions (simple chain topology)
# Scotland -- North England -- Midlands -- South England
# Set nominal capacity (s_nom) to 50 MW for constraints, reactance (x) for power flow
network.add("Line", "Scotland-North", bus0="Scotland", bus1="North England", s_nom=50, x=0.1)
network.add("Line", "North-Midlands", bus0="North England", bus1="Midlands", s_nom=50, x=0.1)
network.add("Line", "Midlands-South", bus0="Midlands", bus1="South England", s_nom=50, x=0.1)

# Add cheap and expensive generators to each bus (varied capacities for realism)
# e.g., More cheap (renewable-like) in North/Scotland, more expensive in South
for region in regions:
    cheap_capacity = 50 if region in ["Scotland", "North England"] else 25  # Higher cheap in north
    expensive_capacity = 25 if region in ["Scotland", "North England"] else 50  # Higher expensive in south
    network.add("Generator", f"Cheap {region}", bus=region, p_nom=cheap_capacity,  # Max capacity in MW
                marginal_cost=10)  # €10/MWh
    network.add("Generator", f"Expensive {region}", bus=region, p_nom=expensive_capacity,  # Max capacity in MW
                marginal_cost=50)  # €50/MWh

# Add loads to each bus
for region in regions:
    network.add("Load", f"Load {region}", bus=region)

# Create varying load profiles for each region: base scaled per region + sine variation
# Total base ~100 MW, distributed unevenly (higher in South/Midlands)
base_loads = {"Scotland": 15, "North England": 20, "Midlands": 30, "South England": 35}  # Sum to 100 MW base
hours = np.arange(num_hours)
variation = 50 * np.sin(2 * np.pi * hours / 24) / 4  # Scale variation down per bus
load_data = {}
for region in regions:
    load_series = base_loads[region] + variation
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