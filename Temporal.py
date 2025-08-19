import pypsa
import pandas as pd
import numpy as np  # For generating varying load profile
import plotly.express as px  # For interactive plotting (install via: pip install plotly)

# Create an empty network
network = pypsa.Network()

# Define hourly snapshots for a month (e.g., January 2025, 31 days = 744 hours)
start_date = "2025-01-01"
num_hours = 31 * 24
network.snapshots = pd.date_range(start_date, periods=num_hours, freq="h")

# Add a single bus
network.add("Bus", "My single bus")

# Add a cheap generator
network.add("Generator", "Cheap Generator",
            bus="My single bus",
            p_nom=100,  # Max capacity: 100 MW
            marginal_cost=10)  # €10/MWh

# Add an expensive generator
network.add("Generator", "Expensive Generator",
            bus="My single bus",
            p_nom=100,  # Max capacity: 100 MW
            marginal_cost=50)  # €50/MWh

# Add the load with time-varying p_set
network.add("Load", "My load",
            bus="My single bus")

# Create a varying load profile: base 100 MW + 50 MW daily sine wave variation
hours = np.arange(num_hours)
variation = 50 * np.sin(2 * np.pi * hours / 24)  # Daily cycle
load_series = 100 + variation

# Set the time series for the load (DataFrame with snapshots as index, load name as column)
network.loads_t.p_set = pd.DataFrame({"My load": load_series}, index=network.snapshots)

# Run multi-period optimization (economic dispatch over all snapshots)
network.optimize(solver_name="highs")

# Print results
print("Objective (total cost over the month):", network.objective)
print("\nTotal generation over the month (MWh):")
print(network.generators_t.p.sum())  # Sum dispatch across time for each generator

# Plot the generator dispatch variation over time using Plotly (stacked area for better visualization)
df = network.generators_t.p
fig = px.area(df, x=df.index, y=df.columns,
              title="Generator Dispatch Variation Over the Month",
              labels={"value": "Power (MW)", "variable": "Generator", "index": "Time"})
fig.update_layout(yaxis_title="Power (MW)", xaxis_title="Time")
fig.show()