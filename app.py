import streamlit as st

page = st.navigation(
    [
        st.Page("app_pages/homepage.py", title="Homepage"),
        st.Page("app_pages/demography.py", title="Forest Composition 𖤣𖥧↟"),
        st.Page("app_pages/PCviz.py", title="Point Cloud Visualizer ˖˚ᨒ"),
        st.Page("app_pages/RH_plots.py", title="Relative Height ↟𖠰"),
        st.Page("app_pages/canopy.py", title="Top of Canopy Metrics ☀︎˖"),
        st.Page("app_pages/meta.py", title="References & Acknowledgements")
    ]
)
page.run()