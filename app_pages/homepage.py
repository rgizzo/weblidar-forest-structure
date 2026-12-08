import streamlit as st
import streamlit as st
import leafmap.foliumap as leafmap
import geopandas as gpd
from streamlit_folium import st_folium
import folium
from folium.plugins import MarkerCluster

st.set_page_config(layout="wide")
st.markdown("<h1 style='font-size: 35px;'> Seeing the Trees for the Forest: Visualizing Forest Structure with LiDAR </h1>", 
            unsafe_allow_html=True)

st.sidebar.success("Select a tab above.")

st.markdown("#### ↟𖠰˚☀︎˖˚ᨒ↟˖˚𖠰˚𓋼𖤣𖥧˖˚𓋼𓍊↟𖠰˚☀︎↟˖˚𖤣𖥧↟˖↟𖠰˚☀︎˖",
            text_alignment="left")

st.markdown(
    """
    Forest structure is a fundamental characteristic of plant communities and plays an essential 
    role in ecosystem functions (Ehbrecht et al., 2021). Forest structure primarily refers to the 
    three-dimensional (3-D) arrangement of vegetation in a forest, extending from the forest floor 
    to the top of the canopy (Oliver and Larson, 1996). Light detection and ranging (LiDAR) technologies
    provide a powerful tool for retrieving forest structure measurements across multiple dimensions 
    (Coops et al., 2021). However, processing and visualizing these data can require specialized 
    software and substantial computational resources.
    
    _Seeing the Trees for the Forest_ is an 
    accessible interface for exploring forest structure 
    without requiring users to directly manipulate raw LiDAR datasets. 
    This allows users to investigate the question: **How do LiDAR-derived 
    measurements of vertical forest structure vary across ecosystems 
    with different vegetation types and climatic conditions?** 
    
    ### Let's explore our example sites
    This app provides three example locations for analysis. 
    The three sites are operated by National Ecological Observatory Network. 
    
    **Scroll and click on site icons to learn more.**
"""
)

@st.cache_data
def load_layer(path: str):
  gdf = gpd.read_file(path).to_crs(epsg=4326)
  return gdf.to_json()

@st.cache_data
def load_gdf(path: str):
  return gpd.read_file(path).to_crs(epsg=4326)


bounds_json = load_layer("data/bounds.shp")
gdf = load_gdf("data/locs.shp")
centroids = load_layer("data/centroids.shp")

# Initialize the map and add the selected basemap
m = leafmap.Map(center=[39.2904, -76.6122], zoom=5)

m.add_tile_layer(
    url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    name="Esri World Imagery",
    attribution="Esri",
)

# Let the user pick from leafmap's built-in XYZ/QGIS-equivalent basemaps
basemap_options = ["Esri World Imagery", "OpenStreetMap", "OpenTopoMap"]
selected_basemap = st.selectbox("Select a Basemap", basemap_options)

m.add_basemap(selected_basemap)
show_layer = st.checkbox("Site Boundaries", value=True)

if show_layer:
  folium.GeoJson(
      bounds_json,
      name="Site Boundaries",
      style_function=lambda _: {
          "fillColor": "#3388ff00",
          "color": "#00FAFA",
          "weight": 3,
          "fillOpacity": 0.35,
      },
  ).add_to(m)
  
cluster = MarkerCluster().add_to(m)

for _, row in gdf.iterrows():
  html_content = f"""
    <div style="width: 220px; font-family: sans-serif;">
        <h4 style="margin-bottom: 5px;">{row['siteName']}</h4>
        <p style="font-size: 13px; margin: 0;">{row['Descrip']}</p>
    </div>
    """
  folium.Marker(
      location=[row.geometry.y, row.geometry.x],
      tooltip=row["siteID"],  # Shows on hover
      popup=folium.Popup(html_content, max_width=250),  # Shows on click
  ).add_to(m)

# Render in Streamlit
m.to_streamlit(height=600)
