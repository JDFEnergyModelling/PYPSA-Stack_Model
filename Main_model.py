import pypsa
import pandas as pd  # For nicer output printing (optional)

# Create an empty network
network = pypsa.Network()

# Add a single bus
network.add("Bus", "My single bus")

# Add a cheap generator (e.g., wind-like, low cost)
network.add("Generator", "Cheap Generator",
            bus="My single bus",
            p_nom=100,  # Max capacity: 100 MW
            marginal_cost=10)  # €10/MWh

# Add an expensive generator (e.g., gas peaker, high cost)
network.add("Generator", "Expensive Generator",
            bus="My single bus",
            p_nom=100,  # Max capacity: 100 MW
            marginal_cost=50)  # €50/MWh

# Add a fixed load
network.add("Load", "My load",
            bus="My single bus",
            p_set=150)  # Fixed demand: 150 MW (will require both generators)

# Run linear optimal power flow (economic dispatch optimization)
network.optimize(solver_name="highs")  # Uses HiGHS solver

# Print results
print("Objective (total cost):", network.objective)
print("\nGenerator dispatch:")
print(network.generators_t.p)  # Dispatch levels for each generator generator