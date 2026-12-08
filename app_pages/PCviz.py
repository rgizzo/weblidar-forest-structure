import streamlit as st
import laspy
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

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

st.title("LiDAR Point Cloud Visualizer")

st.markdown(
    """
__Discrete point cloud LiDAR__ is one of the most widely available methods for characterizing three-dimensional 
forest structure. LiDAR sensors emit laser pulses that interact with vegetation and other surfaces, 
recording the location and intensity of reflected energy. The resulting point cloud provides information
about the vertical and horizontal arrangement of vegetation, from the forest floor to the upper canopy.
Let's examine height normalized (ground elevation = 0) point clouds from each site. Each point cloud is 50 x 50 m. 

### Explore each site's LiDAR point cloud below by adjusting the displayed height return and coloring the returns by their height, classification, or RGB values. 
"""
)

left, right = st.columns([0.65, 3.5], gap="medium")

#--------------------------------------------------
# Map forest sites to LAZ files
#--------------------------------------------------

forest_files = {
    "Bartlett Experimental Forest": "data/BART_cropped.laz",
    "Talladega National Forest": "data/TALL_cropped.laz",
    "Ordway Swisher Biological Station": "data/OSBS_cropped.laz"
}

forest_names = list(forest_files.keys())

class_colors = {
    1: "#646464",  # Unclassified
    2: "#8B4513",  # Ground
    5: "#006400",  # High vegetation
    7: "#B22222"   # Low noise
}

class_names = {
    1: "Unclassified",
    2: "Ground",
    5: "High Vegetation",
    7: "Low Noise"
}

# Forest colors
forest_colors = {
    "Bartlett Experimental Forest": "#52734D",
    "Talladega National Forest": "#B58B55",
    "Ordway Swisher Biological Station": "#8A9A5B"
}

#--------------------------------------------------
# Forest selection
#--------------------------------------------------

with left:

    st.markdown(
        "<label style='font-size: 15px;'>Select Forest Site:</label>",
        unsafe_allow_html=True
    )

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
        key="forest_selector"
    )

    def load_point_cloud(filepath):
        return laspy.read(filepath)

    if forest is None:
        forest = 0

    forest = forest_names[forest]

    las = load_point_cloud(forest_files[forest])

    # Extract coordinates
    x = np.asarray(las.x)
    y = np.asarray(las.y)
    z = np.asarray(las.z)

    classification = np.asarray(las.classification)

    # RGB
    red = np.asarray(las.red)
    green = np.asarray(las.green)
    blue = np.asarray(las.blue)

    color_mode = st.radio(
        "Select Point Cloud Color:",
        ["RGB", "Classification", "Height"],
        horizontal=False
    )

#--------------------------------------------------
# Point cloud visualization
#--------------------------------------------------

with right:

    # Determine point colors
    if color_mode == "RGB":

        rgb = np.column_stack((red, green, blue))

        # Convert 16-bit RGB to 8-bit
        if rgb.max() > 255:
            rgb = (rgb / 257).astype(np.uint8)
        else:
            rgb = rgb.astype(np.uint8)

        colors = [
            f"rgb({r},{g},{b})"
            for r, g, b in rgb
        ]

        marker = dict(
            size=1.5,
            color=colors,
            opacity=0.8
        )

    elif color_mode == "Classification":

        colors = [
            class_colors.get(int(c), "#808080")
            for c in classification
        ]

        marker = dict(
            size=1.5,
            color=colors,
            opacity=0.8
        )

    else:

        marker = dict(
            size=1.5,
            color=z,
            colorscale="Viridis",
            opacity=0.8,
            colorbar=dict(title="Height (m)")
        )

    # Height range slider
    height_range = st.slider(
        "Height Range (m)",
        min_value=float(np.floor(z.min())),
        max_value=float(np.ceil(z.max())),
        value=(
            float(np.floor(z.min())),
            float(np.ceil(z.max()))
        ),
        step=1.0
    )

    # Filter points by height
    height_mask = (
        (z >= height_range[0]) &
        (z <= height_range[1])
    )

    marker["color"] = np.asarray(
        marker["color"]
    )[height_mask]

    # Create figure
    fig = go.Figure()

    fig.add_trace(
        go.Scatter3d(
            x=x[height_mask],
            y=y[height_mask],
            z=z[height_mask],
            mode="markers",
            marker=marker,
            showlegend=False
        )
    )

    fig.update_layout(
        title=f"{forest} LiDAR Point Cloud",
        scene=dict(
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            zaxis=dict(visible=False),
            aspectmode="data"
        ),
        height=650,
        margin=dict(l=0, r=130, t=40, b=0),
        showlegend=False
    )

    # Static classification legend
    if color_mode == "Classification":

        for i, (class_id, name) in enumerate(class_names.items()):

            fig.add_annotation(
                x=0.85,
                y=0.95 - i * 0.06,
                xref="paper",
                yref="paper",
                text=(
                    f"<span style='color:{class_colors[class_id]}'>"
                    f"●</span> {name}"
                ),
                showarrow=False,
                xanchor="left",
                font=dict(size=13)
            )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

#--------------------------------------------------
# Load comparative point cloud attributes
#--------------------------------------------------

@st.cache_data
def load_attributes(filepath):

    las = laspy.read(filepath)

    return pd.DataFrame({
        "height": np.asarray(las.z),
        "classification": np.asarray(las.classification),
        "intensity": np.asarray(las.intensity),
        "return_number": np.asarray(las.return_number)
    })


attributes = []

for forest_name, filepath in forest_files.items():

    df = load_attributes(filepath).copy()
    df["forest"] = forest_name

    attributes.append(df)

attributes = pd.concat(
    attributes,
    ignore_index=True
)

attributes["class_name"] = (
    attributes["classification"]
    .map(class_names)
    .fillna(attributes["classification"].astype(str))
)

#--------------------------------------------------
# Comparative point cloud characteristics
#--------------------------------------------------

st.markdown(
    """
### **Compare point cloud characteristics across forest sites**

The distributions below describe the relative frequency of
LiDAR return heights, classifications, intensities, and
return numbers across the three forest sites.
"""
)

col1, col2 = st.columns(2)

#--------------------------------------------------
# Height distribution
#--------------------------------------------------

with col1:

    fig = go.Figure()

    # Common height bins across all sites
    bins = np.arange(
        np.floor(attributes["height"].min()),
        np.ceil(attributes["height"].max()) + 0.5,
        0.5
    )

    bin_centers = (bins[:-1] + bins[1:]) / 2

    for forest_name in forest_names:

        heights = attributes.loc[
            attributes["forest"] == forest_name,
            "height"
        ]

        counts, edges = np.histogram(
            heights,
            bins=bins
        )

        density = counts / counts.sum() * 100

        fig.add_trace(
            go.Scatter(
                x=bin_centers,
                y=density,
                mode="lines",
                name=forest_name,
                line=dict(
                    color=forest_colors[forest_name],
                    width=2
                )
            )
        )

    fig.update_layout(
        title="Return Height Distribution",
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        height=400,
        xaxis_title="Height (m)",
        yaxis_title="Returns (%)",
        legend=dict(
            orientation="h",
            y=-0.25
        ),
        font=dict(
            family="Arial",
            size=14,
            color="black"
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None
    )
    
    st.caption("The distribution of return heights describes the vertical arrangement of surfaces within a forest. Differences in these distributions can reveal variation in canopy volume, understory development, and succession.")

#--------------------------------------------------
# Classification distribution
#--------------------------------------------------

with col2:

    classes = (
        attributes.groupby(["forest", "class_name"])
        .size()
        .reset_index(name="count")
    )

    classes["percent"] = (
        classes["count"] /
        classes.groupby("forest")["count"].transform("sum")
        * 100
    )

    fig = px.bar(
        classes,
        x="class_name",
        y="percent",
        color="forest",
        barmode="group",
        color_discrete_map=forest_colors,
        category_orders={
            "forest": forest_names,
            "class_name": [
                "Unclassified",
                "Ground",
                "High Vegetation",
                "Low Noise"
            ]
        },
        title="Point Classification Distribution"
    )

    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        height=400,
        xaxis_title="Classification",
        yaxis_title="Returns (%)",
        legend_title=None,
        legend=dict(
            orientation="h",
            y=-0.25
        ),
        font=dict(
            family="Arial",
            size=14,
            color="black"
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None
    )
    
    st.caption("LiDAR returns are classified according to the surface the pulse is returned from. The proportion of ground and vegetation returns can provide insight into canopy openness and amount of understory vegetation, as well as the ability of the lasers pulse to penetrate vegetation.")

col1, col2 = st.columns(2)

#--------------------------------------------------
# Intensity distribution
#--------------------------------------------------

with col1:

    fig = go.Figure()

    # Common intensity bins across all sites
    bins = np.linspace(
        attributes["intensity"].min(),
        attributes["intensity"].max(),
        51
    )

    bin_centers = (bins[:-1] + bins[1:]) / 2

    for forest_name in forest_names:

        intensity = attributes.loc[
            attributes["forest"] == forest_name,
            "intensity"
        ]

        counts, edges = np.histogram(
            intensity,
            bins=bins
        )

        density = counts / counts.sum() * 100

        fig.add_trace(
            go.Scatter(
                x=bin_centers,
                y=density,
                mode="lines",
                name=forest_name,
                line=dict(
                    color=forest_colors[forest_name],
                    width=2
                )
            )
        )

    fig.update_layout(
        title="Return Intensity Distribution",
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        height=400,
        xaxis_title="Return Intensity",
        yaxis_title="Returns (%)",
        legend=dict(
            orientation="h",
            y=-0.25
        ),
        font=dict(
            family="Arial",
            size=14,
            color="black"
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None
    )
    
    st.caption("Intensity describes the strength of the reflected laser signal recorded by the sensor. Return intensity is influenced by surface reflectance, vegetation characteristics, sensor configuration, and acquisition geometry.")

#--------------------------------------------------
# Return number distribution
#--------------------------------------------------

with col2:

    returns = (
        attributes.groupby(["forest", "return_number"])
        .size()
        .reset_index(name="count")
    )

    returns["percent"] = (
        returns["count"] /
        returns.groupby("forest")["count"].transform("sum")
        * 100
    )

    fig = px.bar(
        returns,
        x="return_number",
        y="percent",
        color="forest",
        barmode="group",
        color_discrete_map=forest_colors,
        category_orders={
            "forest": forest_names
        },
        title="Return Number Distribution"
    )

    fig.update_xaxes(
        type="category",
        categoryorder="category ascending"
    )

    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        height=400,
        xaxis_title="Return Number",
        yaxis_title="Returns (%)",
        legend_title=None,
        legend=dict(
            orientation="h",
            y=-0.25
        ),
        font=dict(
            family="Arial",
            size=14,
            color="black"
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None
    )
    
    st.caption("A single laser pulse can produce multiple returns as it encounters surfaces at different heights. The return number indicates the sequence in which these reflections are recorded. The relative frequency of subsequent returns can provide insight into laser penetration")

#--------------------------------------------------
# Limitations and considerations
#--------------------------------------------------

st.subheader("Limitations and Considerations")

st.markdown("""
    The ability of airborne LiDAR to characterize forest structure is 
               influenced by point density, acquisition geometry, and canopy occlusion. 
               Dense upper canopies may limit the detection of understory vegetation 
               and ground surfaces. Additionally, return intensity and classification 
               may vary with sensor characteristics, acquisition conditions, 
               and processing methods. """)
