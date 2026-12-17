
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

st.set_page_config(
    page_title="Earthquake Monitoring",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 Global Earthquake Monitoring Dashboard")
st.caption(
    "Pipeline: USGS API → PySpark (Google Colab) → "
    "Supabase PostgreSQL → Streamlit Cloud"
)


# Database Connection
@st.cache_resource
def get_engine():
    cfg = st.secrets["database"]

    url = URL.create(
        drivername="postgresql+psycopg2",
        username=cfg["postgres.svvgykfjrkvxxuunuetz"],
        password=cfg["k9nwYOd8mUuwZJf6"],
        host=cfg["aws-1-eu-west-1.pooler.supabase.com"],
        port=int(cfg["5432"]),
        database=cfg["postgres"],
        query={"sslmode": "require"},
    )

    return create_engine(url, pool_pre_ping=True)


# Load Data
@st.cache_data(ttl=60)
def load_data():
    engine = get_engine()

    with engine.connect() as conn:
        df_clean = pd.read_sql(
            text("""
                SELECT *
                FROM public.earthquakes_clean
                ORDER BY event_time DESC
            """),
            conn
        )

        df_summary = pd.read_sql(
            text("""
                SELECT *
                FROM public.earthquakes_summary
                ORDER BY total_events DESC
            """),
            conn
        )

    return df_clean, df_summary


# Refresh Data
if st.button("🔄 Refresh Data from Supabase"):
    st.cache_data.clear()

df_clean, df_summary = load_data()


# Filter Sidebar
st.sidebar.header("Filter Data")

min_mag = st.sidebar.slider(
    "Minimum Magnitude",
    min_value=0.0,
    max_value=8.0,
    value=2.0,
    step=0.5
)

search_place = st.sidebar.text_input(
    "Search Location (e.g., Alaska, Japan)"
)

filtered = df_clean[
    df_clean["magnitude"] >= min_mag
].copy()

if search_place:
    filtered = filtered[
        filtered["place"].str.contains(
            search_place,
            case=False,
            na=False,
            regex=False
        )
    ]


# KPI Metrics
c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Events",
    len(filtered)
)

c2.metric(
    "Average Magnitude",
    f"{filtered['magnitude'].mean():.2f}"
    if not filtered.empty else "0.00"
)

c3.metric(
    "Max Magnitude",
    f"{filtered['magnitude'].max():.2f}"
    if not filtered.empty else "0.00"
)

c4.metric(
    "Tsunami Alerts",
    int(filtered["tsunami"].fillna(0).sum())
    if not filtered.empty else 0
)


# Charts and Map
col_left, col_right = st.columns([1, 1.3])

with col_left:
    st.subheader("Events by Magnitude Category")

    if not df_summary.empty:
        fig_bar = px.bar(
            df_summary,
            x="magnitude_category",
            y="total_events",
            color="magnitude_category",
            text="total_events",
            labels={
                "magnitude_category": "Magnitude Category",
                "total_events": "Total Events"
            }
        )

        st.plotly_chart(
            fig_bar,
            use_container_width=True
        )
    else:
        st.info("No summary data available.")


with col_right:
    st.subheader("Earthquake Epicenter Map")

    if not filtered.empty:
        map_data = filtered.dropna(
            subset=["latitude", "longitude"]
        ).rename(
            columns={
                "latitude": "lat",
                "longitude": "lon"
            }
        )

        if not map_data.empty:
            st.map(map_data)
        else:
            st.info("No valid coordinates available.")
    else:
        st.info("No earthquake events match the filters.")


# Data Table
st.subheader("Cleaned Earthquake Records")

st.dataframe(
    filtered,
    use_container_width=True,
    hide_index=True
)
