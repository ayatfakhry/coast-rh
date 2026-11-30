"""Coast RH dashboard (Streamlit).

Run from the repository root:  pip install -r requirements-dashboard.txt && streamlit run dashboard/app.py
Every number comes from the result files through dashboard/data.py; the refinement tab runs src/coastrh/posthoc.py live.
"""
from pathlib import Path
import sys

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: E402
from coastrh import posthoc as ph  # noqa: E402

DEPTH, INK, MAGENTA, SHOAL = "#2c6e96", "#1c2a35", "#a8336f", "#d3e6ee"
OFF = 0.5
st.set_page_config(page_title="Coast RH", layout="wide")


def source(*items):
    st.caption("Source: " + "; ".join(dict.fromkeys(f"`{i['source']}` → `{i['path']}`" for i in items)))


A, H = data.arcs(), data.headline()
df = pd.DataFrame(dict(date=[A["dates"][i] for i in A["d"]], t=A["t"], band=[data.BANDS[f] for f in A["f"]], f=A["f"],
                       rh=A["rh"], gps=A["pred"], noaa=A["truth"]))
df["err"] = df.gps - df.noaa
df["hour"] = df.t / 3600
ev = df[df.date != A["calibration_day"]].copy()

st.title("Reading the tide from reflected GPS signals")
ci = H["ci"]["value"]
st.markdown(f"SC02 GPS station and NOAA gauge 9449880, Friday Harbor. Over {H['days']['value']} days, water levels from "
            f"{H['n']['value']:,} reflected-signal arcs tracked NOAA's measured tide to **{H['rmse']['value']:.3f} m RMSE** "
            f"(95% day-block interval {ci[0]:.3f} to {ci[1]:.3f} m), with one vertical offset set on {A['calibration_day']}.")
c = st.columns(4)
c[0].metric("RMSE", f"{H['rmse']['value']:.3f} m")
c[1].metric("Bias, GPS minus NOAA", f"{H['bias']['value']:.3f} m")
c[2].metric("Correlation", f"{H['corr']['value']:.3f}")
c[3].metric("Every 30 s instead of 15 s", f"{H['rmse30']['value']:.3f} m")
source(H["rmse"], H["ci"], H["bias"], H["corr"], H["rmse30"])

tabs = st.tabs(["27 days", "One day", "Accuracy", "Pipeline", "Checks", "Refinements", "Limits"])

with tabs[0]:
    days = sorted(ev.date.unique())
    ev["x"] = ev.date.map({d: i for i, d in enumerate(days)}) + ev.t / 86400
    ev["off"] = ev.err.abs() > OFF
    base = alt.Chart(ev.sort_values("x"))
    noaa = base.mark_area(color=SHOAL, opacity=1).encode(x=alt.X("x:Q", title="day of the evaluation (19 Jan = 0)"),
                                                         y=alt.Y("noaa:Q", title="water level (m)", scale=alt.Scale(domain=[-2.6, 2.2])), y2=alt.datum(-2.6),
                                                         detail="date:N")
    pts = base.mark_circle(size=10, color=DEPTH, opacity=0.7).encode(x="x:Q", y="gps:Q", tooltip=["date", "band", "gps", "noaa"])
    bad = alt.Chart(ev[ev.off]).mark_point(color=MAGENTA, size=40, filled=False).encode(x="x:Q", y="gps:Q", tooltip=["date", "band", "gps", "noaa"])
    st.altair_chart((noaa + pts + bad).properties(height=340), width="stretch")
    st.caption(f"Shaded: NOAA measured level at the arc times. Dots: GPS arcs. Rings: arcs more than {OFF} m off.")
    daily = ev.groupby("date").err.apply(lambda e: float(np.sqrt(np.mean(e ** 2)))).reset_index(name="rmse")
    st.altair_chart(alt.Chart(daily).mark_bar(color=DEPTH).encode(x=alt.X("date:N", title=None), y=alt.Y("rmse:Q", title="daily RMSE (m)"),
                                                                  tooltip=["date", alt.Tooltip("rmse:Q", format=".3f")]).properties(height=180), width="stretch")
    source({"source": A["source"], "path": "pred_m, truth_m"})

with tabs[1]:
    worst = daily.sort_values("rmse").date.iloc[-1]
    c1, c2 = st.columns([1, 2])
    day = c1.selectbox("Day", days, index=days.index(worst))
    bands = c2.multiselect("GPS bands", ["L1", "L2", "L5"], default=["L1", "L2", "L5"])
    z = df[(df.date == day)]
    zb = z[z.band.isin(bands)]
    e = zb.err.to_numpy()
    st.markdown(f"Arcs **{len(zb)}** · RMSE **{np.sqrt(np.mean(e ** 2)):.3f} m** · bias **{np.mean(e):.3f} m**" if len(zb) else "No arcs for this choice.")
    line = alt.Chart(z.sort_values("t")).mark_line(color=INK).encode(x=alt.X("hour:Q", title="UTC (h)", scale=alt.Scale(domain=[0, 24])), y=alt.Y("noaa:Q", title="water level (m)"))
    dots = alt.Chart(zb).mark_circle(size=50).encode(x="hour:Q", y="gps:Q", color=alt.Color("band:N", scale=alt.Scale(domain=["L1", "L2", "L5"], range=[DEPTH, "#5aa3c9", INK])),
                                                     tooltip=["band", alt.Tooltip("hour:Q", format=".2f"), alt.Tooltip("gps:Q", format=".3f"), alt.Tooltip("noaa:Q", format=".3f")])
    st.altair_chart((line + dots).properties(height=320), width="stretch")
    st.altair_chart(alt.Chart(zb).mark_bar(size=3).encode(x=alt.X("hour:Q", scale=alt.Scale(domain=[0, 24]), title="UTC (h)"), y=alt.Y("err:Q", title="GPS minus NOAA (m)"),
                                                          color=alt.condition(f"abs(datum.err) > {OFF}", alt.value(MAGENTA), alt.value(DEPTH))).properties(height=140), width="stretch")

with tabs[2]:
    c1, c2 = st.columns(2)
    sc = alt.Chart(ev).mark_circle(size=12, opacity=0.5).encode(x=alt.X("noaa:Q", title="NOAA water level (m)"), y=alt.Y("gps:Q", title="GPS water level (m)"),
                                                               color=alt.condition(f"abs(datum.err) > {OFF}", alt.value(MAGENTA), alt.value(DEPTH)))
    ref = alt.Chart(pd.DataFrame({"v": [-2.8, 2.6]})).mark_line(color=INK).encode(x="v:Q", y="v:Q")
    c1.altair_chart((sc + ref).properties(height=380), width="stretch")
    hist = alt.Chart(ev).mark_bar(color=DEPTH).encode(x=alt.X("err:Q", bin=alt.Bin(step=0.05), title="GPS minus NOAA (m)"),
                                                     y=alt.Y("count():Q", scale=alt.Scale(type="symlog"), title="arcs (symlog scale)"))
    c2.altair_chart(hist.properties(height=380), width="stretch")
    st.markdown("**By GPS band, with the one pooled offset**")
    st.dataframe(pd.DataFrame(H["bands"]["value"]).T.rename(columns={"n": "arcs"}).round(3), width="stretch")
    source(H["bands"])

with tabs[3]:
    q = data.qc_totals()
    v = q["value"]
    steps, left = [("Satellite track segments, all bands", v["tracks"])], v["tracks"]
    for k, label in (("too_short", "At least 20 samples inside the sea-facing sector"), ("span", "At least 6 degrees of elevation"),
                     ("duration", "At most one hour long"), ("spectral_qc", "Clear spectral peak away from the search edges: accepted")):
        left -= v[k]
        steps.append((label, left))
    f = pd.DataFrame(steps, columns=["step", "remaining"])
    st.altair_chart(alt.Chart(f).mark_bar(color=DEPTH).encode(y=alt.Y("step:N", sort=None, title=None), x=alt.X("remaining:Q", title="track segments remaining"),
                                                              tooltip=["step", "remaining"]).properties(height=220), width="stretch")
    source(q)

with tabs[4]:
    C = data.checks()
    n, g = C["native"]["value"], C["geometry"]["value"]
    rows = pd.DataFrame([("This pipeline, frozen", H["rmse"]["value"], H["n"]["value"]), ("Adjacent-day orbits", g["padded"]["rmse"], g["padded"]["n"]),
                         ("Plus transmit time and Earth rotation", g["padded_lighttime_rotation"]["rmse"], g["padded_lighttime_rotation"]["n"]),
                         (f"gnssrefl {n['version']}, raw to result", n["rmse"], n["n"])], columns=["implementation", "rmse_m", "arcs"])
    st.altair_chart(alt.Chart(rows).mark_bar(color=DEPTH).encode(y=alt.Y("implementation:N", sort=None, title=None), x=alt.X("rmse_m:Q", title="RMSE against NOAA (m)"),
                                                                 tooltip=["implementation", alt.Tooltip("rmse_m:Q", format=".4f"), "arcs"]).properties(height=200), width="stretch")
    p, sp = C["parser"]["value"], C["spectral"]["value"]
    st.dataframe(pd.DataFrame([
        ("RINEX values vs georinex " + p["version"], f"{p['fields']:,} fields, max difference {p['max_diff']}"),
        (f"Spectral peak vs gnssrefl, same {sp['n']} arcs", f"largest difference {sp['max'] * 1000:.1f} mm"),
        ("gnssrefl full run, arcs matched", f"{n['matched']:,} of {n['n']:,}"),
        ("Matched reflector heights, median difference", f"{n['med'] * 1000:.0f} mm (95%: {n['p95'] * 1000:.0f} mm)")], columns=["check", "result"]),
        hide_index=True, width="stretch")
    source(C["native"], C["geometry"], C["parser"], C["spectral"])

with tabs[5]:
    st.warning("Added after the frozen evaluation. No tide-gauge data is used to accept or reject an arc, but the result was "
               "known, so these are ideas to test on a new period. The frozen result does not change.")
    c1, c2, c3 = st.columns(3)
    per = c1.checkbox("One offset per GPS band (from 15 January only)")
    on = c2.checkbox("Robust screening")
    k = c3.slider("k", 2.0, 5.0, data.posthoc()["params"]["main_k"], 0.5, disabled=not on)
    rows = [dict(date=d, utc_seconds=t, frequency=f, RH_m=r, pred_m=p, truth_m=y) for d, t, f, r, p, y in
            zip(df.date, df.t, df.f, df.rh, df.gps, df.noaa)]
    cal = [r for r in rows if r["date"] == A["calibration_day"]]
    evr = [r for r in rows if r["date"] != A["calibration_day"]]
    if per:
        evr = ph.with_offsets(evr, ph.frequency_offsets(cal))
    if on:
        evr = ph.screen(evr, k)
    e = np.array([r["pred_m"] - r["truth_m"] for r in evr])
    c = st.columns(4)
    c[0].metric("RMSE", f"{np.sqrt(np.mean(e ** 2)):.3f} m")
    c[1].metric("Arcs kept", f"{len(e):,} of {len(ev):,}")
    c[2].metric("Largest error", f"{np.abs(e).max():.3f} m")
    c[3].metric("Bias", f"{e.mean():.3f} m")
    P = data.posthoc()
    bk = pd.DataFrame([dict(k=float(kk), rmse=v["rmse_m"], arcs=v["n"]) for kk, v in P["by_k"]["value"].items()])
    st.altair_chart(alt.Chart(bk).mark_line(point=True, color=DEPTH).encode(x="k:Q", y=alt.Y("rmse:Q", title="RMSE after screening (m)", scale=alt.Scale(zero=False)),
                                                                            tooltip=["k", alt.Tooltip("rmse:Q", format=".3f"), "arcs"]).properties(height=220), width="stretch")
    source(P["by_k"], P["perfreq"], P["combined"])

with tabs[6]:
    for para in data.limits():
        st.markdown(para)
    st.markdown(f"Code, protocol and every result file: {data.REPO}")
