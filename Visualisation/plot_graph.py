import pypsa
import plotly.express as px
import pandas as pd
from argparse import ArgumentParser

# Parse command-line arguments for customization
parser = ArgumentParser(description="Visualize stacked generator dispatch from a solved PyPSA network.")
parser.add_argument("--network_path", type=str, default="solved_network.nc", help="Path to the solved NetCDF network file.")
parser.add_argument("--carriers", type=str, nargs="*", help="List of generator carriers to include (e.g., wind solar gas). If none, all are used.")
parser.add_argument("--group_by_region", action="store_true", help="Group and stack by region instead of by carrier (default: by carrier).")
parser.add_argument("--output_html", type=str, default="dispatch_plot.html", help="Output HTML file for the interactive plot.")
args = parser.parse_args()

# Load the solved network
network = pypsa.Network(args.network_path)
print(f"Solved network loaded from '{args.network_path}'.")

# Get generator dispatch time series
df = network.generators_t.p

# Customization: Filter by selected carriers if provided
if args.carriers:
    selected_generators = network.generators[network.generators.carrier.isin(args.carriers)].index
    df = df[selected_generators]
    print(f"Filtered to carriers: {args.carriers}")
else:
    print("Using all generators/carriers.")

# Aggregation to reduce crowding
if args.group_by_region:
    # Group by region (extract region from generator name, assuming format like "Wind North")
    def get_region(gen_name):
        return " ".join(gen_name.split()[:-1]) if " " in gen_name else gen_name  # Customize based on naming convention
    df_aggregated = df.groupby([get_region(gen) for gen in df.columns], axis=1).sum()
    title = "Generator Dispatch Variation Over the Month (Stacked by Region)"
    print("Aggregated and stacked by region.")
else:
    # Default: Group by carrier/type
    df_aggregated = df.groupby(network.generators.carrier, axis=1).sum()
    title = "Generator Dispatch Variation Over the Month (Stacked by Carrier)"
    print("Aggregated and stacked by carrier.")

# Create interactive stacked area plot
fig = px.area(df_aggregated, x=df_aggregated.index, y=df_aggregated.columns,
              title=title,
              labels={"value": "Power (MW)", "variable": "Group (Carrier or Region)", "index": "Time"})
fig.update_layout(yaxis_title="Power (MW)", xaxis_title="Time",
                  hovermode="x unified")  # Unified hover for easier reading

# Save to HTML (interactive, opens in browser)
fig.write_html(args.output_html, auto_open=True)
print(f"Interactive stacked plot saved to '{args.output_html}'. Open in a web browser to view.")