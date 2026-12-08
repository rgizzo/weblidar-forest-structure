
import streamlit as st

st.markdown(
    """
 ## __Acknowledgements__
    This material is based in part upon work supported by the National Ecological Observatory Network (NEON), 
    a program sponsored by the U.S. National Science Foundation (NSF) and operated under cooperative agreement by Battelle.
"""
)

st.markdown(
    """
## __Data Sources__

### LiDAR

Airborne discrete-return LiDAR data were obtained from the National Ecological Observatory Network (NEON) using the Discrete Return LiDAR Point Cloud data product (DP1.30003.001). The application uses approximately 50 × 50 m subsets from three NEON sites:

| Site | Location | Forest type | Year of Acquisition |
|---|---|---|---|
| BART | Bartlett Experimental Forest, New Hampshire | Old growth deciduous forest | 2025 |
| TALL | Talladega National Forest, Alabama | Mixed pine forest | 2025 |
| OSBS | Ordway-Swisher Biological Station, Florida | Longleaf pine savanna | 2025 |

The processed, height-normalized LAZ files used by the application are included in the `data/` directory.

Original data: [NEON Discrete Return LiDAR Point Cloud (DP1.30003.001)](https://data.neonscience.org/data-products/DP1.30003.001).

### Vegetation Inventories

Field-based vegetation measurements were obtained from the NEON Vegetation Structure data product (DP1.10098.001) for the same three sites. All available sampling months from 2025 were downloaded using the NEON API and consolidated into a single dataset containing taxonomic information, growth form, vegetation status, stem diameter, and plant height.

The processed vegetation inventory and sampling plot locations are included as CSV files in the `data/processed/vegetation/` directory.

Original data: [NEON Vegetation Structure (DP1.10098.001)](https://data.neonscience.org/data-products/DP1.10098.001).

"""
)

st.markdown(
    """
 ## __References__ 
Coops, N.C., Tompalski, P., Goodbody, T.R.H., Queinnec, M., Luther, J.E., Bolton, D.K., White, J.C., Wulder, M.A., Lier, O.R. van, Hermosilla, T., 2021. Modelling lidar-derived estimates of forest attributes over space and time: A review of approaches and future trends. Remote Sensing of Environment 260, 112477. https://doi.org/10.1016/j.rse.2021.112477

Duncanson, L., Neuenschwander, A., Hancock, S., Thomas, N., Fatoyinbo, T., Simard, M., Silva, C.A., Armston, J., Luthcke, S.B., Hofton, M., Kellner, J.R., Dubayah, R., 2020. Biomass estimation from simulated GEDI, ICESat-2 and NISAR across environmental gradients in Sonoma County, California. Remote Sensing of Environment 242, 111779. https://doi.org/10.1016/j.rse.2020.111779

Ehbrecht, M., Seidel, D., Annighöfer, P., Kreft, H., Köhler, M., Zemp, D.C., Puettmann, K., Nilus, R., Babweteera, F., Willim, K., Stiers, M., Soto, D., Boehmer, H.J., Fisichelli, N., Burnett, M., Juday, G., Stephens, S.L., Ammer, C., 2021. Global patterns and climatic controls of forest structural complexity. Nat Commun 12, 519. https://doi.org/10.1038/s41467-020-20767-z

Lefsky, M.A., Cohen, W.B., Parker, G.G., Harding, D.J., 2002. Lidar Remote Sensing for Ecosystem Studies: Lidar, an emerging remote sensing technology that directly measures the three-dimensional distribution of plant canopies, can accurately estimate vegetation structural attributes and should be of particular interest to forest, landscape, and global ecologists. BioScience 52, 19–30. https://doi.org/10.1641/0006-3568(2002)052%255B0019:LRSFES%255D2.0.CO;2 Oliver, C.D., Larson, B., 1996. Forest stand dynamics. New York.
"""
)