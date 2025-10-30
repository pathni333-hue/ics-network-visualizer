
# ICS Network Segmentation Visualizer

This Streamlit app visualizes network connections and highlights Purdue model segmentation violations.
Features:
- Upload CSV of connections (Source, Destination, Protocol, Level_Source, Level_Dest)
- Filters by Purdue level and protocol, option to show only violations
- Graphviz visualization with compliant links in green and violations in red
- Export violations to CSV

## Run locally
pip install -r requirements.txt
streamlit run app.py

## Deploy on Streamlit Cloud
1. Push to GitHub
2. Create a new app on Streamlit Cloud and point to app.py
