"""Streamlit dashboard for the Digital File Fragment Reconstruction Engine.

Run from the repository root:
    streamlit run dashboard/app.py
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import contract
import registry

st.set_page_config(
    page_title="Fragment Reconstruction Engine",
    page_icon="🧩",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Digital File Fragment Reconstruction Engine")
st.caption("A visual workspace for reconstructing shuffled digital fragments and comparing optimization algorithms.")

with st.sidebar:
    st.header("Experiment settings")
    source_mode = st.radio("Instance source", ["Upload a file", "Generate a synthetic instance"])
    n = st.slider("Number of fragments", min_value=3, max_value=18, value=8)
    overlap_size = st.slider("Overlap size (bytes)", min_value=8, max_value=128, value=16, step=8)
    seed = st.number_input("Random seed", min_value=0, max_value=1_000_000, value=42, step=1)
    noise = st.slider("Synthetic overlap noise", min_value=0.0, max_value=1.0, value=0.0, step=0.05)
    run_clicked = st.button("Run reconstruction", type="primary", use_container_width=True)

uploaded = None
if source_mode == "Upload a file":
    uploaded = st.file_uploader("Choose a text, image, PDF, or other binary file", type=None)
    if uploaded is not None:
        st.caption(f"Selected: {uploaded.name} · {uploaded.size:,} bytes")

st.info(
    "The engine compares algorithms on a shared overlap matrix. "
    "For uploaded files, the original fragment order is known to the experiment harness "
    "for evaluation, but it is not supplied to the solvers."
)

def build_instance() -> dict[str, Any]:
    file_bytes = uploaded.getvalue() if source_mode == "Upload a file" and uploaded else None
    return registry.load_instance(
        file_bytes=file_bytes,
        num_fragments=int(n),
        overlap_size=int(overlap_size),
        seed=int(seed),
        noise=float(noise),
    )

def run_experiment(instance: dict[str, Any]) -> tuple[pd.DataFrame, dict[str, bytes], dict[str, Any]]:
    fragments = instance["fragments"]
    W = instance["W"]
    true_order = instance.get("true_order")
    rows: list[dict[str, Any]] = []
    outputs: dict[str, bytes] = {}
    details: dict[str, Any] = {}

    for entry in registry.get_algorithms():
        result = contract.run_algo(
            entry["solve"], fragments, W,
            true_order=true_order,
            algo_name=entry["label"],
            is_demo=entry["is_demo"],
        )
        row = {
            "Algorithm": result["algorithm"],
            "Runtime (s)": result["time_sec"],
            "Peak memory (KB)": result["peak_memory_kb"],
            "Total overlap (bytes)": result["total_overlap"],
            "Nodes explored": result["nodes_explored"],
            "Accuracy": result["accuracy"],
            "Exact match": result["exact_match"],
            "Demo": result["is_demo"],
            "Skipped": result["skipped"],
            "Skip reason": result["skip_reason"],
        }
        rows.append(row)
        details[result["algorithm"]] = result
        if not result["skipped"] and result["order"] is not None:
            outputs[result["algorithm"]] = contract.merge_fragments(
                fragments, result["order"], W=W
            )
    return pd.DataFrame(rows), outputs, details

if run_clicked:
    if source_mode == "Upload a file" and uploaded is None:
        st.warning("Upload a file first, or switch to a synthetic instance.")
    else:
        try:
            with st.spinner("Building overlap matrix and running available algorithms..."):
                instance = build_instance()
                results_df, outputs, details = run_experiment(instance)
            st.session_state["instance"] = instance
            st.session_state["results_df"] = results_df
            st.session_state["outputs"] = outputs
            st.session_state["details"] = details
            st.session_state["source_name"] = uploaded.name if uploaded else "Synthetic instance"
        except Exception as exc:
            st.error(f"Experiment failed: {exc}")
            st.exception(exc)

if "results_df" not in st.session_state:
    st.subheader("Start an experiment")
    st.write(
        "Choose a file or generate a controlled synthetic instance in the sidebar, "
        "then select **Run reconstruction**. The dashboard will display runtime, memory, "
        "overlap quality, reconstruction accuracy, and downloadable output."
    )
    st.stop()

df = st.session_state["results_df"]
instance = st.session_state["instance"]
details = st.session_state["details"]
outputs = st.session_state["outputs"]

demo_names = df.loc[df["Demo"] == True, "Algorithm"].tolist()
if demo_names:
    st.warning(
        "Demo stand-ins are active for: " + ", ".join(demo_names) +
        ". These rows are placeholders, not results from the corresponding algorithms. "
        "Merge the real teammate implementations before using them for conclusions."
    )
if instance.get("is_demo"):
    st.warning(f"Synthetic/demo instance used: {instance.get('demo_reason', 'fallback')}.")

st.subheader("Experiment overview")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Fragments", len(instance["fragments"]))
c2.metric("Input size", f"{sum(len(x) for x in instance['fragments']):,} B")
c3.metric("Algorithms listed", len(df))
c4.metric("Successful outputs", len(outputs))

st.subheader("Algorithm comparison")
display_df = df.copy()
for col in ["Runtime (s)", "Peak memory (KB)", "Accuracy"]:
    display_df[col] = display_df[col].map(lambda x: round(x, 5) if pd.notna(x) else None)
st.dataframe(display_df, use_container_width=True, hide_index=True)

valid = df[df["Skipped"] == False].copy()
if not valid.empty:
    left, right = st.columns(2)
    with left:
        st.markdown("**Runtime comparison**")
        st.bar_chart(valid.set_index("Algorithm")[["Runtime (s)"]])
    with right:
        st.markdown("**Total overlap comparison**")
        st.bar_chart(valid.set_index("Algorithm")[["Total overlap (bytes)"]])

    left2, right2 = st.columns(2)
    with left2:
        st.markdown("**Peak memory usage**")
        st.bar_chart(valid.set_index("Algorithm")[["Peak memory (KB)"]])
    with right2:
        accuracy_df = valid.dropna(subset=["Accuracy"])
        if not accuracy_df.empty:
            st.markdown("**Position accuracy**")
            st.bar_chart(accuracy_df.set_index("Algorithm")[["Accuracy"]])

st.subheader("Fragment overlap matrix")
matrix = pd.DataFrame(instance["W"], index=[f"F{i}" for i in range(len(instance["W"]))],
                      columns=[f"F{i}" for i in range(len(instance["W"]))])
st.dataframe(matrix.style.background_gradient(cmap="Blues"), use_container_width=True)

st.subheader("Reconstructed files")
if not outputs:
    st.info("No algorithm produced a downloadable reconstruction for this run.")
else:
    for algo_name, payload in outputs.items():
        safe_name = "".join(ch.lower() if ch.isalnum() else "_" for ch in algo_name).strip("_")
        with st.expander(algo_name):
            result = details[algo_name]
            st.write(f"Recovered order: `{result['order']}`")
            st.write(f"Total consecutive overlap: **{result['total_overlap']} bytes**")
            st.download_button(
                label=f"Download reconstruction from {algo_name}",
                data=payload,
                file_name=f"reconstructed_{safe_name}.bin",
                mime="application/octet-stream",
                key=f"download_{safe_name}",
            )

st.subheader("Export experiment results")
csv_bytes = df.to_csv(index=False).encode("utf-8")
st.download_button("Download results as CSV", csv_bytes, "experiment_results.csv",
                   "text/csv", use_container_width=False)

with st.expander("How to interpret the metrics"):
    st.markdown("""
- **Runtime:** wall-clock time measured by the shared `contract.run_algo` wrapper.
- **Peak memory:** peak traced Python memory during the solver call, in KB.
- **Total overlap:** sum of the selected directed overlaps along the returned path.
- **Accuracy:** fraction of fragment positions matching the known generated order. It is an evaluation-only measure.
- **Exact match:** whether the returned permutation equals the known original order.
- **Nodes explored:** algorithm-reported count. Interpret this according to each solver's definition.
- **Demo:** indicates that the registry supplied a placeholder solver because the real module was unavailable.
""")
