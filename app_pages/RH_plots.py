import streamlit as st
import laspy
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from streamlit_extras.card_selector import *

st.set_page_config(layout="wide")

st.markdown(
    """
    <style>
    h1, h2, h3, p, label {
        -webkit-text-stroke: 0.5px #333333;
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.title("Forest Relative Heights")

st.markdown(
    """
__Relative height__ (RHn) is defined as the distance between the elevations of detected ground return and the n% accumulated waveform energy, where n ranges from 1 to 100 (Duncanson et al., 2020).

Three analogous RH metrics are calculated directly from the distribution of height-normalized discrete LiDAR returns:

- RH25: Height below which 25% of returns occur.

- RH50: Height below which 50% of returns occur.

- RH98: Height below which 98% of returns occur.

This gives us an estimate of the heights in which a volume of vegetation fall below. 

__Explore each sites relative height distributions below__
"""
)

left, right = st.columns([0.85, 4], gap="medium")

#-------------------------
# load point clouds
#-------------------------

# Map forest types to LAZ files
forest_files = {
    "Bartlett Experimental Forest": "data/BART_cropped.laz",
    "Talladega National Forest": "data/TALL_cropped.laz",
    "Ordway Swisher Biological Station": "data/OSBS_cropped.laz"
}

forest_names = list(forest_files.keys())

# Load and cache point cloud heights
@st.cache_data
def load_heights(filepath):
    las = laspy.read(filepath)
    z = np.asarray(las.z)
    return z[np.isfinite(z)]

forest_heights = {
    name: load_heights(filepath)
    for name, filepath in forest_files.items()
}

#-------------------------
# select forest type
#-------------------------

with left:
    
    st.markdown("<label style='font-size: 15px;'>Select Forest Site:</h1>", unsafe_allow_html=True)
    
    forest = card_selector(
    [
        dict(
            icon='↟˖˚𖤣𖥧↟',
            title="Bartlett Experimental Forest",
            description="Old growth deciduous forest."
        ),
        dict(
            icon='↟𖠰˚☀︎˖',
            title="Talladega National Forest",
            description="Mixed pine forest."
        ),
        dict(
            icon='˖˚ʚ ⸙₊',
            title="Ordway Swisher Biological Station",
            description="Longleaf pine savannah."
        )
    ],
    key = list("forest_selector")
    )

    # Default to first forest
    if forest is None:
        forest = 0

    forest = forest_names[forest]

#-------------------------
# height range slider
#-------------------------

# Get min and max heights across all forests
zmin = float(np.floor(min(z.min() for z in forest_heights.values())))
zmax = float(np.ceil(max(z.max() for z in forest_heights.values())))

with right:

    st.subheader(forest)

    height_range = st.slider(
        "Height Range (m)",
        min_value=zmin,
        max_value=zmax,
        value=(zmin, zmax),
        step=1.0
    )

    st.caption("RH metrics are calculated using returns within the selected height range.")

#-------------------------
# calculate return density
#-------------------------

# Get heights for selected forest
heights = forest_heights[forest]

# Filter by selected height range
heights = heights[
    (heights >= height_range[0]) &
    (heights <= height_range[1])
]

if len(heights) > 0:

    # Bin returns into 0.5 m intervals
    counts, edges = np.histogram(
        heights,
        bins=np.arange(zmin, zmax + 0.5, 0.5)
    )

    bin_centers = (edges[:-1] + edges[1:]) / 2

    # Calculate relative frequency of returns
    density = counts / counts.sum()

    # Only display bins within selected height range
    bin_mask = (
        (edges[1:] > height_range[0]) &
        (edges[:-1] <= height_range[1])
    )

    bin_centers = bin_centers[bin_mask]
    density = density[bin_mask]

    # Calculate RH metrics
    rh_values = {
        "RH25": np.percentile(heights, 25),
        "RH50": np.percentile(heights, 50),
        "RH98": np.percentile(heights, 98)
    }

else:

    density = np.array([])
    bin_centers = np.array([])

    rh_values = {
        "RH25": np.nan,
        "RH50": np.nan,
        "RH98": np.nan
    }

#-------------------------
# create RH plots
#-------------------------

rh_figures = []

for metric, rh in rh_values.items():

    fig_rh = go.Figure()

    # Plot vertical return density
    fig_rh.add_trace(
        go.Scatter(
            x=density,
            y=bin_centers,
            mode="lines",
            line=dict(color="black", width=1.5),
            showlegend=False
        )
    )

    # Add RH value
    if np.isfinite(rh):

        fig_rh.add_hline(
            y=rh,
            line_color="red",
            line_dash="dash",
            annotation_text=f"{metric}: {rh:.2f} m",
            annotation_position="top right",
            annotation_font=dict(color="red", size=13)
        )

    else:

        fig_rh.add_annotation(
            text="No returns in selected range",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False
        )

    # Figure layout
    fig_rh.update_layout(
        title=metric,
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(family="Arial", size=14, color="black"),
        xaxis_title="Relative Return Frequency",
        yaxis_title="Height (m)",
        height=500,
        margin=dict(l=50, r=20, t=45, b=50),
        showlegend=False
    )

    # Set axis limits
    fig_rh.update_yaxes(
        range=[zmin, zmax],
        showgrid=True,
        gridcolor="#E5E5E5",
        showline=True,
        linecolor="black",
        zeroline=False
    )

    fig_rh.update_xaxes(
        range=[0, max(density.max() * 1.15, 0.01)] if len(density) > 0 else [0, 1],
        showgrid=False,
        showline=True,
        linecolor="black",
        zeroline=False
    )

    rh_figures.append(fig_rh)

#-------------------------
# display RH plots
#-------------------------

with right:

    col1, col2, col3 = st.columns(3)

    for i, col in enumerate([col1, col2, col3]):

        with col:

            st.plotly_chart(
                rh_figures[i],
                use_container_width=True,
                theme=None,
                key=f"rh_profile_{i}"
            )

#-------------------------
# compare RH across forests
#-------------------------

rh_results = []

for forest_name, heights in forest_heights.items():

    # Filter by selected height range
    heights = heights[
        (heights >= height_range[0]) &
        (heights <= height_range[1])
    ]

    # Calculate RH metrics
    if len(heights) == 0:

        rh25 = rh50 = rh98 = np.nan

    else:

        rh25, rh50, rh98 = np.percentile(
            heights, [25, 50, 98]
        )

    rh_results.append({
        "Forest": forest_name,
        "RH25 (m)": rh25,
        "RH50 (m)": rh50,
        "RH98 (m)": rh98
    })

rh_df = pd.DataFrame(rh_results)

#-------------------------
# display comparison table
#-------------------------

with right:

    st.subheader("Forest Structure Comparison")

    st.dataframe(
        rh_df.style.format({
            "RH25 (m)": "{:.2f}",
            "RH50 (m)": "{:.2f}",
            "RH98 (m)": "{:.2f}"
        }, na_rep="—"),
        use_container_width=True,
        hide_index=True
    )

st.subheader("Limitations and Considerations")

st.markdown("""
RH is a metric typically derived from full waveform data. The calculation of 
RH metrics using discretized data can potentially induce error depending on the 
LiDAR sensors specification; differences in scan angle, point density, and return 
classification can influence the vertical distribution of LiDAR returns. Users 
should use caution when interpreting the results of this data. """)
