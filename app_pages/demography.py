# Title: Forest Composition & Demography
# Author: TRG

import streamlit as st
import pandas as pd
import geopandas as gpd
import plotly.express as px
import plotly.graph_objects as go
import leafmap.foliumap as leafmap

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

st.title("Forest Composition & Demography")

st.markdown("""
    While LiDAR provides information about the physical arrangement 
    of vegetation, field-based vegetation inventories provide insight 
    into the taxonomic composition and demographic characteristics 
    of forest communities. Together, these measurements provide a 
    more comprehensive understanding of forest ecosystems.

    ### Explore vegetation structure and composition across the three forest sites using field measurements collected by the National Ecological Observatory Network (NEON) in 2025.
""")


#--------------------------------------------------
# Load vegetation data
#--------------------------------------------------

@st.cache_data
def load_data():

    veg = pd.read_csv(
        "data/processed/vegetation/vegetation_2025.csv"
    )

    plots = pd.read_csv(
        "data/processed/vegetation/plot_locations_2025.csv"
    )

    bounds = gpd.read_file("data/bounds.shp").to_crs(4326)

    return veg, plots, bounds


veg, plots, bounds = load_data()


#--------------------------------------------------
# Forest selection
#--------------------------------------------------

forest_names = ["BART", "TALL", "OSBS"]

left, right = st.columns([0.85, 4], gap="medium")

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

    site = forest_names[forest]


#--------------------------------------------------
# Subset vegetation data
#--------------------------------------------------

site_veg = veg[veg["siteID"] == site].copy()

site_plots = plots[plots["siteID"] == site].copy()

site_bounds = bounds[bounds["ID"] == site].copy()


#--------------------------------------------------
# Plot layout
#--------------------------------------------------

with right:

    map_col, summary_col = st.columns([1.5, 1])

    with map_col:

        st.subheader("Vegetation Sampling Locations")

        m = leafmap.Map(
            center=[
                site_plots["decimalLatitude"].mean(),
                site_plots["decimalLongitude"].mean()
            ],
            zoom=12
        )

        m.add_tile_layer(
            url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            name="Esri World Imagery",
            attribution="Esri"
        )

        # Add site boundary
        m.add_gdf(
            site_bounds,
            layer_name="Site Boundary",
            style={
                "color": "white",
                "weight": 2,
                "fillOpacity": 0
            }
        )

        # Add vegetation sampling locations
        m.add_points_from_xy(
            site_plots,
            x="decimalLongitude",
            y="decimalLatitude",
            popup=["plotID"],
            layer_name="Sampling Plots"
        )

        m.to_streamlit(height=350)

        st.caption("""
            Points represent NEON vegetation sampling plots included 
            in the 2025 inventory. Select a point to view its plot 
            identifier, or use the adjacent dropdown menu to explore 
            vegetation measurements from an individual plot.
        """)

    #--------------------------------------------------
    # Filter vegetation data
    #--------------------------------------------------

    with summary_col:

        st.subheader("Vegetation Inventory")

        selected_plot = st.selectbox(
            "Sampling plot",
            ["All plots"] +
            sorted(site_veg["plotID"].unique().tolist())
        )

        status = st.selectbox(
            "Vegetation status",
            ["Living vegetation", "All vegetation"]
        )

        df = site_veg.copy()

        if selected_plot != "All plots":

            df = df[df["plotID"] == selected_plot]

        if status == "Living vegetation":

            df = df[
                df["plantStatus"].str.startswith(
                    "Live", na=False
                )
            ]

        # Individual-level dataframe
        individuals = df.drop_duplicates("individualID")

        c1, c2 = st.columns(2)

        c1.metric(
            "Individuals",
            individuals["individualID"].nunique()
        )

        c2.metric(
            "Recorded taxa",
            individuals["taxonID"].nunique()
        )

        c1.metric(
            "Sampling plots",
            df["plotID"].nunique()
        )

        c2.metric(
            "Stem records",
            len(df)
        )

    #--------------------------------------------------
    # Species composition
    #--------------------------------------------------

    st.subheader("Forest Composition")

    st.markdown("""
        Composition describes the taxonomic diveristy, abundance, and 
        growth forms of vegetation within each site.
    """)

    col1, col2 = st.columns(2)

    with col1:

        species = (
            individuals["scientificName"]
            .value_counts()
            .head(10)
            .reset_index()
        )

        species.columns = ["Species", "Individuals"]

        fig = px.bar(
            species,
            x="Individuals",
            y="Species",
            orientation="h",
            title="Most Abundant Taxa",
            color_discrete_sequence=["#52734D"]
        )

        fig.update_yaxes(autorange="reversed")

        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="white",
            plot_bgcolor="white",
            height=350,
            font=dict(
                family="Arial",
                size=14,
                color="black"
            ),
            yaxis_title=None
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            theme=None
        )

        st.caption("""
            The ten most abundant recorded taxa within the selected 
            sampling plots. This provides insight on the taxonomic diversity of each site.
        """)

    #--------------------------------------------------
    # Growth form composition
    #--------------------------------------------------

    with col2:

        growth = (
            individuals["growthForm"]
            .value_counts()
            .reset_index()
        )

        growth.columns = ["Growth Form", "Individuals"]

        fig = px.bar(
            growth,
            x="Individuals",
            y="Growth Form",
            orientation="h",
            title="Growth Form Composition",
            color_discrete_sequence=["#8A9A5B"]
        )

        fig.update_yaxes(autorange="reversed")

        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="white",
            plot_bgcolor="white",
            height=350,
            font=dict(
                family="Arial",
                size=14,
                color="black"
            ),
            yaxis_title=None
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            theme=None
        )

        st.caption("""
            Growth forms describe the physical characteristics and 
            growth habits of vegetation. Differences in growth form 
            composition reflect variation in the age and composiiton of the sites.
        """)

    #--------------------------------------------------
    # Vegetation structure
    #--------------------------------------------------

    st.subheader("Vegetation Structure")

    st.markdown("""
        Field measurements of vegetation height and stem diameter 
        provide information about the size structure of the sites to complement 
        LiDAR-derived measurements.
    """)

    col1, col2 = st.columns(2)

    with col1:

        diameter = df[df["stemDiameter"] > 0]

        fig = px.histogram(
            diameter,
            x="stemDiameter",
            nbins=25,
            title="Stem Diameter Distribution",
            color_discrete_sequence=["#52734D"]
        )

        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="white",
            plot_bgcolor="white",
            height=350,
            xaxis_title="Stem Diameter (cm)",
            yaxis_title="Stem Count",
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

        st.caption("""
            Stem diameter distributions provide insight into the 
            size and age of vegetation within a forest. These 
            distributions can reflect differences in recruitment, 
            growth, mortality, and disturbance history.
        """)

    #--------------------------------------------------
    # Vegetation height distribution
    #--------------------------------------------------

    with col2:

        heights = df.groupby(
            "individualID", as_index=False
        )["height"].max()

        heights = heights[heights["height"] > 0]

        fig = px.histogram(
            heights,
            x="height",
            nbins=25,
            title="Vegetation Height Distribution",
            color_discrete_sequence=["#8A9A5B"]
        )

        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="white",
            plot_bgcolor="white",
            height=350,
            xaxis_title="Height (m)",
            yaxis_title="Individual Count",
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

        st.caption("""
            Vegetation height distributions describe variation in 
            individual plant stature. These measurements represent maximum recorded heights for individual 
            plants. 
        """)



#--------------------------------------------------
# Limitations and considerations
#--------------------------------------------------

st.subheader("Limitations and Considerations")

st.markdown("""
    Vegetation inventories represent a subset of the forest community 
    and are influenced by sampling design, measurement protocols, 
    and minimum vegetation size thresholds. Sampling areas may also 
    differ between vegetation growth forms.

    Additionally, the vegetation sampling plots are not spatially 
    coincident with the LiDAR subsets presented in this application. 
    These measurements provide complementary ecological context 
    rather than direct validation of LiDAR-derived forest structure 
    metrics.
""")