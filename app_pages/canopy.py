# Title: canopy_structure.py

import streamlit as st
import laspy
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from scipy.ndimage import gaussian_filter
from skimage.feature import peak_local_max
from skimage.segmentation import find_boundaries
from sklearn.cluster import KMeans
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

st.title("Canopy Structure")

st.markdown("""
    While point clouds provide a three-dimensional representation 
    of forest structure, __canopy height models__ (CHMs) provide a 
    two-dimensional representation of the upper canopy surface. 
    These models allow us to explore horizontal patterns in canopy 
    height, canopy cover, gap formation, and the __arrangement 
    of individual tree crowns__.
    
    ### Explore site canopy heights and tree crown segmnettaion below.
""")

left, right = st.columns([0.85, 4], gap="medium")


#--------------------------------------------------
# Load point clouds
#--------------------------------------------------

forest_files = {
    "Bartlett Experimental Forest": "data/BART_cropped.laz",
    "Talladega National Forest": "data/TALL_cropped.laz",
    "Ordway Swisher Biological Station": "data/OSBS_cropped.laz"
}

forest_names = list(forest_files.keys())


@st.cache_data
def load_point_cloud(filepath):

    las = laspy.read(filepath)

    x = np.asarray(las.x)
    y = np.asarray(las.y)
    z = np.asarray(las.z)

    mask = (
        np.isfinite(x) &
        np.isfinite(y) &
        np.isfinite(z)
    )

    return x[mask], y[mask], z[mask]


#--------------------------------------------------
# Select forest type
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
        key=list("forest_selector")
    )

    if forest is None:
        forest = 0

    forest = forest_names[forest]


#--------------------------------------------------
# CHM and clustering parameters
#--------------------------------------------------

with right:

    st.subheader(forest)

    col1, col2, col3 = st.columns(3)

    with col1:

        resolution = st.slider(
            "CHM Resolution (m)",
            min_value=0.25,
            max_value=2.0,
            value=0.5,
            step=0.25
        )

    with col2:

        smoothing = st.slider(
            "CHM Smoothing (m)",
            min_value=0.0,
            max_value=2.0,
            value=0.5,
            step=0.25
        )

    with col3:

        min_height = st.slider(
            "Minimum Canopy Height (m)",
            min_value=1.0,
            max_value=15.0,
            value=2.0,
            step=1.0
        )

    cluster_mode = st.radio(
        "K-means Initialization:",
        ["Detected Treetops", "Manual K"],
        horizontal=True
    )

    if cluster_mode == "Detected Treetops":

        window_size = st.slider(
            "Treetop Window Size (m)",
            min_value=1.0,
            max_value=10.0,
            value=3.0,
            step=0.5
        )

        n_clusters = None

    else:

        n_clusters = st.slider(
            "Number of Clusters (K)",
            min_value=1,
            max_value=200,
            value=30,
            step=1
        )

        window_size = None


#--------------------------------------------------
# Generate canopy height model
#--------------------------------------------------

@st.cache_data
def create_chm(filepath, resolution):

    x, y, z = load_point_cloud(filepath)

    # Set coordinates relative to plot origin
    x = x - x.min()
    y = y - y.min()

    # Get raster dimensions
    ncols = int(np.floor(x.max() / resolution)) + 1
    nrows = int(np.floor(y.max() / resolution)) + 1

    # Convert coordinates to raster indices
    cols = np.floor(x / resolution).astype(int)
    rows = np.floor(y / resolution).astype(int)

    # Initialize raster
    chm = np.full((nrows, ncols), -np.inf)

    # Set negative heights to zero
    z = np.maximum(z, 0)

    # Get maximum height within each cell
    np.maximum.at(chm, (rows, cols), z)

    # Set empty cells to NA
    chm[chm == -np.inf] = np.nan

    # Get cell center coordinates
    x_coords = (np.arange(ncols) + 0.5) * resolution
    y_coords = (np.arange(nrows) + 0.5) * resolution

    return chm, x_coords, y_coords


#--------------------------------------------------
# Smooth canopy height model
#--------------------------------------------------

def smooth_chm(chm, smoothing, resolution):

    if smoothing == 0:
        return chm.copy()

    # Convert smoothing distance to pixels
    sigma = smoothing / resolution

    valid = np.isfinite(chm)

    # Smooth CHM while accounting for missing cells
    values = gaussian_filter(
        np.where(valid, chm, 0),
        sigma=sigma
    )

    weights = gaussian_filter(
        valid.astype(float),
        sigma=sigma
    )

    chm_smooth = np.divide(
        values,
        weights,
        out=np.full_like(values, np.nan),
        where=weights > 0
    )

    chm_smooth[~valid] = np.nan

    return chm_smooth


#--------------------------------------------------
# Detect treetops
#--------------------------------------------------

def detect_treetops(chm, min_height, window_size, resolution):

    # Convert window diameter to pixel radius
    radius = max(
        1,
        int(np.ceil(window_size / (2 * resolution)))
    )

    # Create circular search window
    yy, xx = np.ogrid[-radius:radius+1, -radius:radius+1]

    footprint = (
        xx**2 + yy**2 <= radius**2
    )

    chm_valid = np.nan_to_num(
        chm,
        nan=-np.inf
    )

    # Detect local maxima
    treetops = peak_local_max(
        chm_valid,
        min_distance=radius,
        footprint=footprint,
        threshold_abs=min_height,
        exclude_border=False
    )

    return treetops


#--------------------------------------------------
# K-means clustering
#--------------------------------------------------

def segment_trees(
    chm,
    min_height,
    resolution,
    cluster_mode,
    window_size,
    n_clusters
):

    # Identify canopy cells
    mask = (
        np.isfinite(chm) &
        (chm >= min_height)
    )

    rows, cols = np.where(mask)

    # Initialize segmentation raster
    segments = np.zeros(chm.shape, dtype=int)

    # Check for empty canopy
    if len(rows) == 0:

        return (
            segments,
            np.empty((0, 2)),
            np.empty((0, 2), dtype=int)
        )

    # Get spatial coordinates of canopy cells
    X = np.column_stack((
        (cols + 0.5) * resolution,
        (rows + 0.5) * resolution
    ))

    # Initialize K-means using detected treetops
    if cluster_mode == "Detected Treetops":

        treetops = detect_treetops(
            chm,
            min_height,
            window_size,
            resolution
        )

        n_clusters = len(treetops)

        if n_clusters == 0:

            return (
                segments,
                np.empty((0, 2)),
                treetops
            )

        # Convert treetop locations to spatial coordinates
        initial_centers = np.column_stack((
            (treetops[:, 1] + 0.5) * resolution,
            (treetops[:, 0] + 0.5) * resolution
        ))

        model = KMeans(
            n_clusters=n_clusters,
            init=initial_centers,
            n_init=1,
            random_state=42
        )

    # Initialize K-means using manually selected K
    else:

        treetops = np.empty((0, 2), dtype=int)

        n_clusters = min(n_clusters, len(X))

        model = KMeans(
            n_clusters=n_clusters,
            init="k-means++",
            n_init=10,
            random_state=42
        )

    # Fit K-means model
    labels = model.fit_predict(X)

    # Assign cluster labels to raster cells
    segments[rows, cols] = labels + 1

    # Get final cluster centroids
    centers = model.cluster_centers_

    return segments, centers, treetops


#--------------------------------------------------
# Process selected forest
#--------------------------------------------------

@st.cache_data
def process_forest(
    filepath,
    resolution,
    smoothing,
    min_height,
    cluster_mode,
    window_size,
    n_clusters
):

    chm, x_coords, y_coords = create_chm(
        filepath,
        resolution
    )

    chm_smooth = smooth_chm(
        chm,
        smoothing,
        resolution
    )

    segments, centers, treetops = segment_trees(
        chm_smooth,
        min_height,
        resolution,
        cluster_mode,
        window_size,
        n_clusters
    )

    return (
        chm,
        chm_smooth,
        x_coords,
        y_coords,
        segments,
        centers,
        treetops
    )


(
    chm,
    chm_smooth,
    x_coords,
    y_coords,
    segments,
    centers,
    treetops
) = process_forest(
    forest_files[forest],
    resolution,
    smoothing,
    min_height,
    cluster_mode,
    window_size,
    n_clusters
)


#--------------------------------------------------
# Create canopy height plot
#--------------------------------------------------

fig_chm = go.Figure()

fig_chm.add_trace(
    go.Heatmap(
        z=chm,
        x=x_coords,
        y=y_coords,
        colorscale="Viridis",
        zmin=0,
        zmax=np.nanmax(chm),
        colorbar=dict(
            title="Height (m)",
            thickness=15
        ),
        hovertemplate=(
            "X: %{x:.2f} m<br>"
            "Y: %{y:.2f} m<br>"
            "Height: %{z:.2f} m"
            "<extra></extra>"
        )
    )
)

fig_chm.update_layout(
    title="Canopy Height Model",
    template="plotly_white",
    paper_bgcolor="white",
    plot_bgcolor="white",
    font=dict(family="Arial", size=14, color="black"),
    xaxis_title="Distance (m)",
    yaxis_title="Distance (m)",
    height=550,
    margin=dict(l=50, r=20, t=45, b=50)
)

fig_chm.update_yaxes(
    scaleanchor="x",
    scaleratio=1,
    showgrid=False
)

fig_chm.update_xaxes(showgrid=False)


#--------------------------------------------------
# Create K-means segmentation plot
#--------------------------------------------------

fig_seg = go.Figure()

# Plot canopy height model
fig_seg.add_trace(
    go.Heatmap(
        z=chm,
        x=x_coords,
        y=y_coords,
        colorscale="Viridis",
        zmin=0,
        zmax=np.nanmax(chm),
        showscale=False,
        hovertemplate=(
            "Height: %{z:.2f} m"
            "<extra></extra>"
        )
    )
)

# Get cluster boundaries
boundaries = find_boundaries(
    segments,
    mode="inner"
)

boundary_plot = np.where(
    boundaries & (segments > 0),
    1.0,
    np.nan
)

# Overlay cluster boundaries
fig_seg.add_trace(
    go.Heatmap(
        z=boundary_plot,
        x=x_coords,
        y=y_coords,
        colorscale=[
            [0, "white"],
            [1, "white"]
        ],
        zmin=0,
        zmax=1,
        showscale=False,
        hoverinfo="skip"
    )
)

# Overlay detected treetops
if len(treetops) > 0:

    fig_seg.add_trace(
        go.Scatter(
            x=x_coords[treetops[:, 1]],
            y=y_coords[treetops[:, 0]],
            mode="markers",
            name="Initial Treetops",
            marker=dict(
                color="red",
                size=6,
                symbol="circle"
            )
        )
    )

# Overlay final K-means centroids
if len(centers) > 0:

    fig_seg.add_trace(
        go.Scatter(
            x=centers[:, 0],
            y=centers[:, 1],
            mode="markers",
            name="Cluster Centroids",
            marker=dict(
                color="white",
                size=8,
                symbol="x",
                line=dict(color="black", width=1)
            )
        )
    )

fig_seg.update_layout(
    title="K-means Canopy Segmentation",
    template="plotly_white",
    paper_bgcolor="white",
    plot_bgcolor="white",
    font=dict(family="Arial", size=14, color="black"),
    xaxis_title="Distance (m)",
    yaxis_title="Distance (m)",
    height=550,
    margin=dict(l=50, r=20, t=45, b=50),
    legend=dict(
        orientation="h",
        x=0,
        y=-0.2
    )
)

fig_seg.update_yaxes(
    scaleanchor="x",
    scaleratio=1,
    showgrid=False
)

fig_seg.update_xaxes(showgrid=False)


#--------------------------------------------------
# Display canopy plots
#--------------------------------------------------

with right:

    col1, col2 = st.columns(2)

    with col1:

        st.plotly_chart(
            fig_chm,
            use_container_width=True,
            theme=None,
            key="canopy_height_model"
        )

        st.caption("""
            A canopy height model is generated by dividing a 
            height-normalized LiDAR point cloud into a regular grid 
            and extracting the maximum return height within each 
            grid cell. Finer spatial resolutions preserve smaller 
            structural features, while coarser resolutions 
            generalize the canopy surface.
        """)

    with col2:

        st.plotly_chart(
            fig_seg,
            use_container_width=True,
            theme=None,
            key="tree_segmentation"
        )

        st.caption("""
            K-means is an unsupervised machine learning algorithm 
            that partitions observations into clusters by minimizing 
            the squared distances between observations and their 
            respective cluster centroids. Here, K-means is applied 
            to the spatial coordinates of canopy pixels to approximate 
            individual tree crowns. Detected treetops can be used 
            to initialize cluster centroids, or the number of 
            clusters can be specified manually.
        """)

        st.caption("""
            Red points represent initial treetop locations when 
            treetop initialization is selected, white crosses 
            represent final K-means centroids, and white boundaries 
            represent canopy clusters.
        """)


#--------------------------------------------------
# Compare canopy structure
#--------------------------------------------------

canopy_results = []

for forest_name, filepath in forest_files.items():

    (
        site_chm,
        site_smooth,
        _,
        _,
        site_segments,
        site_centers,
        site_treetops
    ) = process_forest(
        filepath,
        resolution,
        smoothing,
        min_height,
        cluster_mode,
        window_size,
        n_clusters
    )

    # Identify valid CHM cells
    valid = np.isfinite(site_chm)

    # Identify canopy cells
    canopy_mask = (
        valid &
        (site_chm >= min_height)
    )

    # Calculate mean canopy height
    if canopy_mask.sum() > 0:

        mean_height = np.mean(
            site_chm[canopy_mask]
        )

    else:

        mean_height = np.nan

    # Calculate maximum canopy height
    max_height = np.nanmax(site_chm)

    # Calculate canopy cover
    canopy_cover = (
        canopy_mask.sum() / valid.sum()
    ) * 100 if valid.sum() > 0 else np.nan

    # Count canopy clusters
    cluster_count = len(
        np.unique(site_segments[site_segments > 0])
    )

    # Calculate cluster areas
    crown_areas = np.bincount(
        site_segments.ravel()
    )[1:] * resolution**2

    crown_areas = crown_areas[crown_areas > 0]

    if len(crown_areas) > 0:

        mean_crown_area = np.mean(crown_areas)

    else:

        mean_crown_area = np.nan

    canopy_results.append({
        "Forest": forest_name,
        "Mean CH (m)": mean_height,
        "Max CH (m)": max_height,
        "Canopy Cover (%)": canopy_cover,
        "Canopy Clusters": cluster_count,
        "Mean Cluster Area (m²)": mean_crown_area
    })

canopy_df = pd.DataFrame(canopy_results)


#--------------------------------------------------
# Display comparison table
#--------------------------------------------------

with right:

    st.subheader("Canopy Structure Comparison")

    st.dataframe(
        canopy_df.style.format({
            "Mean CH (m)": "{:.2f}",
            "Max CH (m)": "{:.2f}",
            "Canopy Cover (%)": "{:.1f}",
            "Canopy Clusters": "{:.0f}",
            "Mean Cluster Area (m²)": "{:.2f}"
        }, na_rep="—"),
        use_container_width=True,
        hide_index=True
    )

    st.caption("""
        Mean canopy height is calculated using cells that meet the 
        selected minimum canopy height threshold. Canopy cover is 
        calculated as the percentage of valid CHM cells meeting 
        this threshold. Maximum canopy height is calculated from 
        the original CHM, while canopy cluster count and mean 
        cluster area are derived from the K-means segmentation.
        Height and cover metrics are calculated from the original 
        CHM, while segmentation uses the smoothed CHM.
    """)


#--------------------------------------------------
# Limitations and considerations
#--------------------------------------------------

st.subheader("Limitations and Considerations")

st.markdown("""
    Canopy height models represent the uppermost detected surfaces 
    and do not capture the internal structure of the canopy. Spatial 
    resolution, smoothing, minimum canopy height, and treetop 
    detection parameters influence the resulting canopy segmentation.

    K-means clustering partitions canopy pixels based on spatial 
    proximity rather than biological crown boundaries. Consequently, 
    the resulting clusters represent approximations of individual 
    tree crowns rather than definitive tree delineations and have 
    not been validated against field observations.
""")