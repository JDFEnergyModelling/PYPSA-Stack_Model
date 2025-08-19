import pypsa
import plotly.express as px  # For interactive plotting
import matplotlib.pyplot as plt  # For network visualization
import folium  # For interactive map visualization

# Load the solved network from NetCDF file
network = pypsa.Network("solved_network.nc")
print("Solved network loaded from 'solved_network.nc'.")

# Plot the generator dispatch variation over time using Plotly (stacked area for better visualization)
df = network.generators_t.p
fig = px.area(df, x=df.index, y=df.columns, title="Generator Dispatch Variation Over the Month (4-Region UK Model)",
              labels={"value": "Power (MW)", "variable": "Generator", "index": "Time"})
fig.update_layout(yaxis_title="Power (MW)", xaxis_title="Time")
fig.show()

# Matplotlib visualization of network with flows (using average flows over all snapshots)
avg_flows = network.lines_t.p0.mean()  # Mean flow per line (signed for direction)
fig, ax = plt.subplots(figsize=(8, 8))
network.plot(
    ax=ax,
    geomap=False,  # Use simple planar plot (no map background)
    bus_sizes=0.05,  # Fixed bus size for visibility
    bus_colors="blue",  # Optional: Color buses
    line_widths=2,  # Fixed line width
    flow=avg_flows / 5,  # Scale flows for arrow visibility (adjust divisor as needed)
    title="Network Visualization with Average Line Flows (Arrows Indicate Direction and Magnitude)"
)
plt.show()

# Interactive Folium map visualization with flows
# Create a base map centered on the UK
m = folium.Map(location=[54, -2], zoom_start=5, tiles="CartoDB positron")  # Light map style for better visibility

# Add markers for buses (regions)
for bus in network.buses.index:
    lat = network.buses.at[bus, "y"]
    lon = network.buses.at[bus, "x"]
    # Optional: Calculate average load or generation for popup info
    avg_load = network.loads_t.p_set[f"Load {bus}"].mean() if f"Load {bus}" in network.loads_t.p_set else 0
    avg_gen = network.generators_t.p[[g for g in network.generators.index if g.endswith(bus)]].sum(axis=1).mean()
    popup_text = f"{bus}<br>Avg Load: {avg_load:.2f} MW<br>Avg Gen: {avg_gen:.2f} MW"
    folium.Marker(
        location=[lat, lon],
        popup=popup_text,
        tooltip=bus,
        icon=folium.Icon(color="blue", icon="info-sign")
    ).add_to(m)

# Add lines with flows (PolyLines colored by direction, width by magnitude, tooltip with flow value)
for line in network.lines.index:
    bus0 = network.lines.at[line, "bus0"]
    bus1 = network.lines.at[line, "bus1"]
    lat0, lon0 = network.buses.at[bus0, "y"], network.buses.at[bus0, "x"]
    lat1, lon1 = network.buses.at[bus1, "y"], network.buses.at[bus1, "x"]
    flow = avg_flows[line]  # Average flow (signed)
    magnitude = abs(flow)
    color = "green" if flow > 0 else "red" if flow < 0 else "gray"  # Green: bus0 -> bus1, Red: bus1 -> bus0
    weight = max(2, min(10, magnitude / 10))  # Scale width between 2-10 based on magnitude (adjust as needed)
    direction = f"{bus0} -> {bus1}" if flow > 0 else f"{bus1} -> {bus0}" if flow < 0 else "No Flow"
    tooltip = f"Line: {line}<br>Avg Flow: {flow:.2f} MW ({direction})<br>Capacity: {network.lines.at[line, 's_nom']:.2f} MW"
    folium.PolyLine(
        locations=[[lat0, lon0], [lat1, lon1]],
        color=color,
        weight=weight,
        opacity=0.8,
        tooltip=tooltip
    ).add_to(m)

# Save the map to an HTML file (open in browser for interactivity)
m.save("network_map_folium.html")
print("Folium map saved to 'network_map_folium.html'. Open in a web browser to view.")