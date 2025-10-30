import streamlit as st
import pandas as pd
import networkx as nx
from io import StringIO
from collections import defaultdict

st.set_page_config(page_title="ICS Network Segmentation Visualizer", layout="wide")
st.title("🔌 ICS Network Segmentation Visualizer — Purdue Model")

st.write("""Upload a CSV of network connections (Source, Destination, Protocol, Level_Source, Level_Dest).
The app maps devices to Purdue levels (L0–L5), highlights non-adjacent connections as segmentation violations,
visualizes the topology, and produces a violations report.""")

# --- Sample CSV helper ---
SAMPLE_CSV = "network_connections_sample.csv"

# --- File upload ---
uploaded = st.file_uploader("Upload network connections CSV", type=["csv"])
if uploaded:
    df = pd.read_csv(uploaded)
else:
    st.info("No file uploaded — using sample dataset. You can upload your own CSV file.")
    df = pd.read_csv(SAMPLE_CSV)

expected_cols = {"Source","Destination","Protocol","Level_Source","Level_Dest"}
if not expected_cols.issubset(set(df.columns)):
    st.error(f"CSV missing required columns. Required: {expected_cols}")
    st.stop()

# Normalize levels (ensure 'L0' style)
df['Level_Source'] = df['Level_Source'].astype(str).str.upper().str.strip()
df['Level_Dest'] = df['Level_Dest'].astype(str).str.upper().str.strip()

# Allowed adjacency map (Purdue adjacency: allowed between same or adjacent levels)
level_order = ["L0","L1","L2","L3","L4","L5"]
level_index = {l:i for i,l in enumerate(level_order)}

def is_adjacent(l1,l2):
    if l1 not in level_index or l2 not in level_index:
        return False
    return abs(level_index[l1] - level_index[l2]) <= 1  # same or adjacent allowed

# Detect violations
df['Is_Violation'] = df.apply(lambda r: not is_adjacent(r['Level_Source'], r['Level_Dest']), axis=1)

# Summary metrics
total_nodes = len(set(df['Source']).union(set(df['Destination'])))
total_links = len(df)
total_violations = df['Is_Violation'].sum()

# Sidebar filters
st.sidebar.header("Filters")
levels = st.sidebar.multiselect("Filter by Purdue Level (show connections where Source or Dest is in levels)",
                                options=level_order, default=level_order)
protocols = st.sidebar.multiselect("Filter by Protocol", options=sorted(df['Protocol'].dropna().unique()), default=sorted(df['Protocol'].dropna().unique()))
show_only_violations = st.sidebar.checkbox("Show only violations", value=False)

# Apply filters
filtered = df[df['Protocol'].isin(protocols)]
filtered = filtered[filtered.apply(lambda r: (r['Level_Source'] in levels) or (r['Level_Dest'] in levels), axis=1)]
if show_only_violations:
    filtered = filtered[filtered['Is_Violation']]

# Dashboard summary
st.subheader("Summary")
col1,col2,col3 = st.columns(3)
col1.metric("Total Nodes", total_nodes)
col2.metric("Total Links", total_links)
col3.metric("Total Violations", int(total_violations))

st.subheader("Filtered Results")
st.write(f"Showing {len(filtered)} connections after filters.")
st.dataframe(filtered.reset_index(drop=True), use_container_width=True)

# Build graph (group nodes by Purdue level visually)
G = nx.DiGraph()
for _, r in filtered.iterrows():
    src = f"{r['Source']}\n({r['Level_Source']})"
    dst = f"{r['Destination']}\n({r['Level_Dest']})"
    G.add_node(src, level=r['Level_Source'])
    G.add_node(dst, level=r['Level_Dest'])
    G.add_edge(src, dst, protocol=r['Protocol'], violation=bool(r['Is_Violation']))

# Create Graphviz DOT manually for cleaner layout by level
levels_in_graph = {n:data['level'] for n,data in G.nodes(data=True)}
level_bins = defaultdict(list)
for n,l in levels_in_graph.items():
    level_bins[l].append(n)

dot_lines = ["digraph G {", "rankdir=LR;", "node [shape=box, style=filled, fillcolor=white];"]

# define subgraphs by Purdue level to align nodes
for lvl in level_order:
    nodes = level_bins.get(lvl, [])
    if not nodes: continue
    dot_lines.append(f"subgraph cluster_{lvl} {{ label = \"{lvl}\";")
    for n in nodes:
        safe = n.replace('"','\\"')
        dot_lines.append(f'"{safe}";')
    dot_lines.append("}")

# edges with coloring
for u,v,data in G.edges(data=True):
    u_safe = u.replace('"','\\"')
    v_safe = v.replace('"','\\"')
    color = "red" if data.get('violation') else "green"
    label = data.get('protocol','')
    dot_lines.append(f'"{u_safe}" -> "{v_safe}" [color={color}, label=\"{label}\"];')

dot_lines.append("}")
dot = "\n".join(dot_lines)

st.subheader("Topology Visualization")
st.write("Green links = compliant (same/adjacent Purdue levels). Red links = segmentation violations (non-adjacent levels).")
st.graphviz_chart(dot)

# Violations export
violations_df = filtered[filtered['Is_Violation']]
if not violations_df.empty:
    csv = violations_df.to_csv(index=False)
    st.download_button("Export Violations CSV", csv, file_name="segmentation_violations.csv", mime="text/csv")
else:
    st.info("No violations in the current filtered view.")

st.markdown("---")
st.caption("Notes: Adjacency rule used: same level or +/-1 level allowed. Adjust logic as needed for your environment.")