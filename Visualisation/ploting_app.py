import streamlit as st
import pypsa
import pandas as pd
import plotly.express as px
import tempfile
import shutil
import os

# App title and sidebar for inputs
st.title("PyPSA UK Grid Model Dashboard")
st.sidebar.header("Customization Options")

# Upload or load network
uploaded_file = st.sidebar.file_uploader("Upload Solved Network (NetCDF)", type=["nc"])
network = None
if uploaded_file:
    try:
        # Save uploaded file to a temporary path
        with tempfile.NamedTemporaryFile(suffix=".nc", delete=False) as tmp_file:
            shutil.copyfileobj(uploaded_file, tmp_file)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())  # Ensure data is written to disk
        network = pypsa.Network(tmp_file.name)
        st.success("Network loaded from upload.")
        os.unlink(tmp_file.name)  # Clean up temp file after loading
    except Exception as e:
        st.error(f"Error loading network from upload: {e}")
else:
    default_path = st.sidebar.text_input("Or Enter Network Path", "solved_network.nc")
    if default_path:
        try:
            network = pypsa.Network(default_path)
            st.success(f"Network loaded from '{default_path}'.")
        except Exception as e:
            st.error(f"Error loading network from path: {e}")

if network is None:
    st.info("Please upload a network file or enter a valid path to proceed.")
    st.stop()

# Get dispatch data
df = network.generators_t.p

# Interactive filters
all_carriers = network.generators.carrier.unique().tolist()
selected_carriers = st.sidebar.multiselect("Select Carriers (Types)", all_carriers, default=all_carriers)

all_regions = network.buses.index.unique().tolist()  # Buses as regions
selected_regions = st.sidebar.multiselect("Select Regions (Buses)", all_regions, default=all_regions)

group_by = st.sidebar.radio("Group/Stack By", ["Carrier (Type)", "Region"])
time_range = st.sidebar.slider("Time Range (Snapshots)", 0, len(df.index) - 1, (0, len(df.index) - 1))

# Filter generators by regions and carriers
selected_gens = network.generators.index.tolist()
if selected_regions:
    selected_gens = [g for g in selected_gens if network.generators.at[g, "bus"] in selected_regions]
if selected_carriers:
    selected_gens = [g for g in selected_gens if network.generators.at[g, "carrier"] in selected_carriers]

df_filtered = df[selected_gens]

if df_filtered.empty:
    st.warning("No generators match the selected regions/carriers—showing empty plot.")

# Slice time
df_filtered = df_filtered.iloc[time_range[0]:time_range[1] + 1]

# Aggregate based on grouping
if group_by == "Region":
    df_aggregated = df_filtered.groupby([network.generators.at[gen, "bus"] for gen in df_filtered.columns], axis=1).sum()
    title = "Dispatch Stacked by Region"
else:
    df_aggregated = df_filtered.groupby(network.generators.carrier, axis=1).sum()
    title = "Dispatch Stacked by Carrier"

# Generate and display plot
if not df_aggregated.empty:
    fig = px.area(df_aggregated, x=df_aggregated.index, y=df_aggregated.columns,
                  title=title,
                  labels={"value": "Power (MW)", "variable": "Group", "index": "Time"})
    fig.update_layout(yaxis_title="Power (MW)", xaxis_title="Time", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No data to plot—adjust filters.")

# Additional features
if st.sidebar.checkbox("Show Raw Dispatch Table"):
    st.dataframe(df_aggregated)