"""Zippto Night Owl dashboard (M5).  Run:  streamlit run app.py
Reads outputs/fact_orders.csv.gz (cleaned delivered orders, produced by the notebook)."""
import pandas as pd, plotly.express as px, streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide", page_icon="🦉")

@st.cache_data
def load():
    d = pd.read_csv("outputs/fact_orders.csv.gz", parse_dates=["ts", "date"])
    d["segment"] = d.night.map({True: "Night", False: "Day"})
    return d

df = load()
st.title("🦉 Zippto Night Owl — night vs day economics")
st.caption("Cleaned, delivered orders · IST · margin = 22% × (GMV − discount) + fee − rider − packaging − allocated night-store cost")

with st.sidebar:
    st.header("Filters")
    scope = st.radio("Period", ["Since launch (wk 9–16)", "All 16 weeks"])
    city = st.multiselect("City", sorted(df.city.unique()), default=sorted(df.city.unique()))
    band = st.multiselect("Hour band", list(df.hour_band.unique()), default=list(df.hour_band.unique()))
    wk = st.slider("Week", 1, 16, (9, 16) if scope.startswith("Since") else (1, 16))
    grp = st.multiselect("Experiment group", sorted(df.experiment_group.unique()), default=sorted(df.experiment_group.unique()))

f = df[df.city.isin(city) & df.hour_band.isin(band) & df.week.between(*wk) & df.experiment_group.isin(grp)]
if scope.startswith("Since"):
    f = f[f.post]
if f.empty:
    st.warning("No orders for this filter."); st.stop()

cust = f.groupby("customer_id").size()
k = st.columns(6)
k[0].metric("Orders", f"{len(f):,}")
k[1].metric("GMV", f"₹{f.gmv.sum()/1e6:,.2f} M")
k[2].metric("AOV", f"₹{f.gmv.mean():,.0f}")
k[3].metric("Margin / order", f"₹{f.cm.mean():,.1f}")
k[4].metric("Repeat rate (≥2 orders)", f"{(cust >= 2).mean()*100:,.1f}%")
k[5].metric("On-time %", f"{f.on_time.mean()*100:,.1f}%")

c1, c2 = st.columns(2)
w = f.groupby(["week", "segment"]).agg(orders=("order_id", "size"), cm=("cm", "mean")).reset_index()
c1.plotly_chart(px.bar(w, x="week", y="orders", color="segment", color_discrete_map={"Night": "#4c3fb1", "Day": "#f2a33a"}, title="Orders by week"), width="stretch")
c2.plotly_chart(px.line(w, x="week", y="cm", color="segment", markers=True, color_discrete_map={"Night": "#4c3fb1", "Day": "#f2a33a"}, title="Margin per order (₹) by week"), width="stretch")

st.subheader("Drill-down")
level = st.radio("Break down by", ["city", "hour_band", "store_id", "experiment_group", "week"], horizontal=True)
t = f.groupby(level).agg(orders=("order_id", "size"), GMV=("gmv", "sum"), AOV=("gmv", "mean"), margin_per_order=("cm", "mean"),
                         total_margin=("cm", "sum"), on_time_pct=("on_time", lambda x: x.mean()*100), refund_rate_pct=("refund", lambda x: 0)).reset_index()
t["refund_rate_pct"] = (f.groupby(level).refund.sum() / f.groupby(level).gmv.sum() * 100).values
st.dataframe(t.round(2), width="stretch")
st.plotly_chart(px.bar(t, x=level, y="margin_per_order", color="margin_per_order", color_continuous_scale="RdYlGn", title=f"Margin per order by {level}"), width="stretch")
with st.expander("Order-level sample"):
    st.dataframe(f.sort_values("ts").head(500), width="stretch")
