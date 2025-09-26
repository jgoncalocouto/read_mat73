# app.py
from __future__ import annotations
import tempfile
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from matloader_v73 import read_mat_v73, get_debug_log

st.set_page_config(page_title="MATLAB .mat Viewer (v7.3 only)", layout="wide")
st.title("MATLAB .mat Viewer — v7.3 only")
st.caption("Upload MATLAB -v7.3 (HDF5) .mat files. Reads #refs#/d varNames + data, auto-detects time, shows preview + plot.")

with st.sidebar:
    uploaded = st.file_uploader("Upload a .mat file (-v7.3 only)", type=["mat"])
    st.caption("Increase size: `.streamlit/config.toml`\n\n[server]\nmaxUploadSize = 1024")

def _tempfile_from_bytes(b: bytes) -> str:
    tf = tempfile.NamedTemporaryFile(delete=False, suffix=".mat")
    tf.write(b); tf.flush(); tf.close(); return tf.name

@st.cache_data(show_spinner=True)
def load_dataframe(bytes_data: bytes):
    path = _tempfile_from_bytes(bytes_data)
    df, meta = read_mat_v73(path)
    if isinstance(df.index, (pd.DatetimeIndex, pd.TimedeltaIndex)):
        df = df[~df.index.duplicated(keep="first")].sort_index()
    return df, meta, get_debug_log(clear=True)

if uploaded:
    try:
        df, meta, log = load_dataframe(uploaded.getvalue())
        st.success(f"Parsed as: {meta.get('kind')} — shape {df.shape}")
        st.info(f"Details: {meta}")
        st.write("### Preview")
        st.dataframe(df.head(200), use_container_width=True)

        numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        if numeric_cols:
            col = st.selectbox("Select column to plot", numeric_cols, index=0)
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=df.index, y=df[col], mode="lines", name=col))
            fig.update_layout(
                title=f"{col} over time",
                xaxis_title=df.index.name or "Time",
                yaxis_title=col,
                hovermode="x unified",
                margin=dict(l=40, r=20, t=50, b=40),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("No numeric columns to plot.")

        with st.expander("🛠 Debug log"):
            st.json(log if log else [{"event": "no_debug"}])

    except Exception as e:
        st.error(str(e))
        with st.expander("🛠 Debug log", expanded=True):
            st.json(get_debug_log(clear=True) or [{"event": "no_debug"}])
else:
    st.info("➡️ Upload a `-v7.3` `.mat` file to begin.")
