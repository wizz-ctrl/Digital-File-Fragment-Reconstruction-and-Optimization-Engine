"""Streamlit dashboard for the Digital File Fragment Reconstruction Engine.

Run from the repository root:
    python -m streamlit run dashboard/app.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import contract
import registry


st.set_page_config(
    page_title="Fragment Reconstruction Engine",
    page_icon="FR",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Digital File Fragment Reconstruction Engine")
st.caption(
    "A visual workspace for reconstructing shuffled digital fragments "
    "and comparing optimization algorithms."
)

with st.sidebar:
    st.header("Experiment settings")
    source_mode = st.radio(
        "Instance source",
        ["Upload a file", "Generate a synthetic instance"],
    )
    n = st.slider("Number of fragments", min_value=3, max_value=18, value=8)
    overlap_size = st.slider(
        "Overlap size (bytes)", min_value=8, max_value=128, value=16, step=8
    )
    seed = st.number_input(
        "Random seed", min_value=0, max_value=1_000_000, value=42, step=1
    )
    noise = st.slider(
        "Synthetic overlap noise",
        min_value=0.0,
        max_value=1.0,
        value=0.0,
        step=0.05,
    )
    run_clicked = st.button(
        "Run reconstruction", type="primary", use_container_width=True
    )

uploaded = None
if source_mode == "Upload a file":
    uploaded = st.file_uploader(
        "Choose a text, image, PDF, or other binary file", type=None
    )
    if uploaded is not None:
        st.caption(f"Selected: {uploaded.name} · {uploaded.size:,} bytes")

st.info(
    "The engine compares algorithms on a shared overlap matrix. "
    "For uploaded files, the original fragment order is known to the experiment "
    "harness for evaluation, but it is not supplied to the solvers."
)


def build_instance() -> dict[str, Any]:
    file_bytes = (
        uploaded.getvalue()
        if source_mode == "Upload a file" and uploaded
        else None
    )
    return registry.load_instance(
        file_bytes=file_bytes,
        num_fragments=int(n),
        overlap_size=int(overlap_size),
        seed=int(seed),
        noise=float(noise),
    )


def run_experiment(
    instance: dict[str, Any],
) -> tuple[pd.DataFrame, dict[str, bytes], dict[str, Any]]:
    fragments = instance["fragments"]
    W = instance["W"]
    true_order = instance.get("true_order")
    rows: list[dict[str, Any]] = []
    outputs: dict[str, bytes] = {}
    details: dict[str, Any] = {}

    for entry in registry.get_algorithms():
        result = contract.run_algo(
            entry["solve"],
            fragments,
            W,
            true_order=true_order,
            algo_name=entry["label"],
            is_demo=entry["is_demo"],
        )
        rows.append(
            {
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
        )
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
            with st.spinner(
                "Building overlap matrix and running available algorithms..."
            ):
                instance = build_instance()
                results_df, outputs, details = run_experiment(instance)
            st.session_state["instance"] = instance
            st.session_state["results_df"] = results_df
            st.session_state["outputs"] = outputs
            st.session_state["details"] = details
            st.session_state["source_name"] = (
                uploaded.name if uploaded else "Synthetic instance"
            )
        except Exception as exc:
            st.error(f"Experiment failed: {exc}")
            st.exception(exc)

if "results_df" not in st.session_state:
    st.subheader("Start an experiment")
    st.write(
        "Choose a file or generate a controlled synthetic instance in the sidebar, "
        "then select **Run reconstruction**. The dashboard will display runtime, "
        "memory, overlap quality, reconstruction accuracy, and downloadable output."
    )
    st.stop()

df = st.session_state["results_df"]
instance = st.session_state["instance"]
details = st.session_state["details"]
outputs = st.session_state["outputs"]
fragments = instance["fragments"]
W = instance["W"]
fragment_count = len(fragments)
fragment_labels = [f"F{i}" for i in range(fragment_count)]

demo_names = df.loc[df["Demo"] == True, "Algorithm"].tolist()
if demo_names:
    st.warning(
        "Demo stand-ins are active for: "
        + ", ".join(demo_names)
        + ". These rows are placeholders, not results from the corresponding "
        "algorithms. Merge the real teammate implementations before using them "
        "for conclusions."
    )
if instance.get("is_demo"):
    st.warning(
        f"Synthetic/demo instance used: {instance.get('demo_reason', 'fallback')}."
    )

st.subheader("Experiment overview")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Fragments", fragment_count)
c2.metric("Input size", f"{sum(len(x) for x in fragments):,} B")
c3.metric("Algorithms listed", len(df))
c4.metric("Successful outputs", len(outputs))

st.subheader("Algorithm comparison")
display_df = df.copy()
for col in ["Runtime (s)", "Peak memory (KB)", "Accuracy"]:
    display_df[col] = display_df[col].map(
        lambda value: round(value, 5) if pd.notna(value) else None
    )
st.dataframe(display_df, use_container_width=True, hide_index=True)

valid = df[df["Skipped"] == False].copy()
successful_names = [
    name
    for name in details
    if name in outputs and details[name].get("order") is not None
]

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


# ---------------------------------------------------------------------------
# Directed overlap graph
# ---------------------------------------------------------------------------
st.subheader("Directed overlap graph")
if not successful_names:
    st.info("A successful algorithm result is required to highlight a path.")
else:
    graph_algo = st.selectbox(
        "Algorithm whose path should be highlighted",
        successful_names,
        key="graph_algorithm",
    )
    all_positive_weights = [
        int(W[i][j])
        for i in range(fragment_count)
        for j in range(fragment_count)
        if i != j and int(W[i][j]) > 0
    ]
    max_weight = max(all_positive_weights, default=1)
    graph_threshold = st.slider(
        "Minimum overlap to display (bytes)",
        min_value=0,
        max_value=max_weight,
        value=0,
        step=1,
        key="graph_min_overlap",
        help="Edges below this overlap value are hidden.",
    )

    chosen_edges = {
        (int(i), int(j))
        for i, j in details[graph_algo].get("edges_used", [])
    }
    visible_edges = [
        (i, j, int(W[i][j]))
        for i in range(fragment_count)
        for j in range(fragment_count)
        if i != j and int(W[i][j]) > 0 and int(W[i][j]) >= graph_threshold
    ]

    fig, ax = plt.subplots(figsize=(11, 8))
    angles = [
        (math.pi / 2) - (2 * math.pi * i / fragment_count)
        for i in range(fragment_count)
    ]
    positions = {
        i: (math.cos(angles[i]), math.sin(angles[i]))
        for i in range(fragment_count)
    }

    for i, j, weight in visible_edges:
        is_chosen = (i, j) in chosen_edges
        x1, y1 = positions[i]
        x2, y2 = positions[j]
        # Opposite directions between a pair are curved in opposite directions
        # so both directed edges remain visible.
        curve = 0.16 if i < j else -0.16
        edge = FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            arrowstyle="-|>",
            mutation_scale=12 if is_chosen else 9,
            connectionstyle=f"arc3,rad={curve}",
            linewidth=0.8 + 3.2 * (weight / max_weight),
            color="#1565C0" if is_chosen else "#D3D3D3",
            alpha=1.0 if is_chosen else 0.8,
            zorder=2 if is_chosen else 1,
            shrinkA=16,
            shrinkB=16,
        )
        ax.add_patch(edge)
        if is_chosen:
            midpoint_x = (x1 + x2) / 2
            midpoint_y = (y1 + y2) / 2
            ax.text(
                midpoint_x,
                midpoint_y,
                str(weight),
                fontsize=8,
                color="#0D47A1",
                ha="center",
                va="center",
                bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.8},
                zorder=4,
            )

    for i, (x, y) in positions.items():
        ax.scatter(
            [x],
            [y],
            s=700,
            color="#FFF3CD",
            edgecolors="#5D4037",
            linewidths=1.2,
            zorder=5,
        )
        ax.text(
            x,
            y,
            fragment_labels[i],
            ha="center",
            va="center",
            fontsize=9,
            fontweight="bold",
            zorder=6,
        )

    ax.set_title(
        f"Overlap graph, highlighted path: {graph_algo}",
        fontsize=13,
        pad=18,
    )
    ax.text(
        0.02,
        0.02,
        "Blue: selected algorithm path    Grey: other directed overlaps",
        transform=ax.transAxes,
        fontsize=9,
    )
    ax.set_xlim(-1.35, 1.35)
    ax.set_ylim(-1.25, 1.25)
    ax.set_aspect("equal")
    ax.axis("off")
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

    hidden_path_edges = [
        edge for edge in chosen_edges
        if int(W[edge[0]][edge[1]]) < graph_threshold
    ]
    st.caption(
        f"Showing {len(visible_edges)} directed edges. "
        f"The selected path contains {len(chosen_edges)} edges."
    )
    if hidden_path_edges:
        st.warning(
            f"{len(hidden_path_edges)} selected-path edge(s) are hidden by the "
            "current minimum-overlap threshold."
        )


# ---------------------------------------------------------------------------
# Overlap matrix heatmap
# ---------------------------------------------------------------------------
st.subheader("Overlap matrix heatmap")
st.caption("Rows represent the source fragment (From), columns represent the destination fragment (To).")

matrix_values = [[int(value) for value in row] for row in W]
fig, ax = plt.subplots(figsize=(max(7, fragment_count * 0.55), max(5, fragment_count * 0.45)))
heatmap = ax.imshow(matrix_values, cmap="Blues", aspect="auto")
ax.set_xticks(range(fragment_count), labels=fragment_labels)
ax.set_yticks(range(fragment_count), labels=fragment_labels)
ax.set_xlabel("To fragment")
ax.set_ylabel("From fragment")
ax.set_title("Directed overlap weights (bytes)")
fig.colorbar(heatmap, ax=ax, label="Overlap (bytes)")
for i in range(fragment_count):
    for j in range(fragment_count):
        ax.text(
            j,
            i,
            str(matrix_values[i][j]),
            ha="center",
            va="center",
            fontsize=8,
            color="white" if matrix_values[i][j] > max(max(row) for row in matrix_values) * 0.55 else "black",
        )
fig.tight_layout()
st.pyplot(fig, use_container_width=True)
plt.close(fig)


# ---------------------------------------------------------------------------
# Step replay
# ---------------------------------------------------------------------------
st.subheader("Reconstruction step replay")
if not successful_names:
    st.info("No successful reconstruction is available to replay.")
else:
    replay_algo = st.selectbox(
        "Choose an algorithm to replay",
        successful_names,
        key="replay_algorithm",
    )
    replay_result = details[replay_algo]
    replay_order = [int(x) for x in replay_result["order"]]
    replay_steps = [
        (int(edge[0]), int(edge[1]))
        for edge in replay_result.get("steps", [])
    ]
    if not replay_steps:
        st.info(
            "This result contains no join steps. The final fragment order is shown below."
        )
        st.write("Final order: " + " → ".join(fragment_labels[i] for i in replay_order))
    else:
        step_position = st.slider(
            "Replay step",
            min_value=0,
            max_value=len(replay_steps),
            value=0,
            step=1,
            key="replay_step",
            help="Step 0 shows the initial state. Move right to apply each join.",
        )

        is_greedy = "greedy" in replay_algo.lower()
        if is_greedy:
            # Greedy steps are accepted chain joins. Rebuild the disjoint paths
            # after each accepted edge, preserving their current order.
            successor = {}
            predecessor = {}
            for step_index, (source, destination) in enumerate(
                replay_steps[:step_position], start=1
            ):
                successor[source] = destination
                predecessor[destination] = source

            chains = []
            visited = set()
            for node in range(fragment_count):
                if node in predecessor:
                    continue
                chain = []
                current = node
                while current is not None and current not in visited:
                    chain.append(current)
                    visited.add(current)
                    current = successor.get(current)
                if chain:
                    chains.append(chain)
            for node in range(fragment_count):
                if node not in visited:
                    chains.append([node])

            st.markdown(f"**Accepted joins: {step_position} of {len(replay_steps)}**")
            if step_position > 0:
                latest_edge = replay_steps[step_position - 1]
                st.info(
                    f"Current join: {fragment_labels[latest_edge[0]]} → "
                    f"{fragment_labels[latest_edge[1]]}, "
                    f"overlap = {int(W[latest_edge[0]][latest_edge[1]])} bytes"
                )
            else:
                st.info("Initial state: every fragment is its own separate chain.")
            for chain_index, chain in enumerate(chains, start=1):
                st.markdown(
                    f"**Chain {chain_index}:** "
                    + " → ".join(fragment_labels[node] for node in chain)
                )
        else:
            # Exact solvers and Graph-Based currently expose their final path
            # edges as steps. Replay those as a left-to-right construction of
            # the returned final order.
            prefix_length = min(step_position + 1, len(replay_order))
            built_prefix = replay_order[:prefix_length]
            remaining = replay_order[prefix_length:]
            st.markdown(
                f"**Fragments placed: {len(built_prefix)} of {len(replay_order)}**"
            )
            st.markdown(
                "**Built chain:** "
                + (" → ".join(fragment_labels[i] for i in built_prefix) if built_prefix else "Not started")
            )
            if remaining:
                st.markdown(
                    "**Remaining fragments:** "
                    + ", ".join(fragment_labels[i] for i in remaining)
                )
            if step_position > 0 and step_position <= len(replay_steps):
                latest_edge = replay_steps[step_position - 1]
                st.info(
                    f"Current join: {fragment_labels[latest_edge[0]]} → "
                    f"{fragment_labels[latest_edge[1]]}, "
                    f"overlap = {int(W[latest_edge[0]][latest_edge[1]])} bytes"
                )
            st.caption(
                "This is a left-to-right replay of the returned final order. "
                "The current exact and Graph-Based solver interfaces expose final "
                "path edges, not their internal search operations."
            )


# ---------------------------------------------------------------------------
# Side-by-side reconstructed strip comparison
# ---------------------------------------------------------------------------
st.subheader("Side-by-side reconstruction comparison")
if len(successful_names) < 2:
    st.info("At least two successful algorithm outputs are needed for this comparison.")
else:
    compare_left, compare_right = st.columns(2)
    with compare_left:
        algo_a = st.selectbox(
            "First algorithm",
            successful_names,
            index=0,
            key="strip_compare_a",
        )
    with compare_right:
        default_b = 1 if len(successful_names) > 1 else 0
        algo_b = st.selectbox(
            "Second algorithm",
            successful_names,
            index=default_b,
            key="strip_compare_b",
        )

    true_order = instance.get("true_order")
    if true_order is not None:
        true_order = [int(x) for x in true_order]

    def show_fragment_strip(title: str, algorithm: str) -> None:
        order = [int(x) for x in details[algorithm]["order"]]
        st.markdown(f"**{title}: {algorithm}**")
        boxes = []
        for position, fragment_id in enumerate(order):
            is_wrong = (
                true_order is not None
                and position < len(true_order)
                and fragment_id != true_order[position]
            )
            background = "#F8D7DA" if is_wrong else "#DDF2E1"
            border = "#B02A37" if is_wrong else "#39834A"
            text_color = "#842029" if is_wrong else "#1F542D"
            boxes.append(
                f'<div style="display:inline-block; margin:3px; padding:9px 12px; '
                f'border:1px solid {border}; border-radius:6px; '
                f'background:{background}; color:{text_color}; text-align:center;">'
                f'<div style="font-weight:700;">F{fragment_id}</div>'
                f'<div style="font-size:11px;">Pos {position + 1}</div></div>'
            )
        st.markdown("".join(boxes), unsafe_allow_html=True)
        if true_order is not None:
            wrong_count = sum(
                position >= len(true_order) or fragment_id != true_order[position]
                for position, fragment_id in enumerate(order)
            )
            st.caption(f"Incorrect positions: {wrong_count} of {len(order)}")
        else:
            st.caption("Original order unavailable, so correctness cannot be marked.")

    left_strip, right_strip = st.columns(2)
    with left_strip:
        show_fragment_strip("Reconstruction A", algo_a)
    with right_strip:
        show_fragment_strip("Reconstruction B", algo_b)

    if true_order is not None:
        st.caption(
            "Green positions match the known original order. Red positions differ. "
            "This ground truth is used only for evaluation, not by the solvers."
        )
    elif algo_a == algo_b:
        st.caption("Both panels currently show the same algorithm.")


# ---------------------------------------------------------------------------
# Reconstructed files and exports
# ---------------------------------------------------------------------------
st.subheader("Reconstructed files")
if not outputs:
    st.info("No algorithm produced a downloadable reconstruction for this run.")
else:
    for algo_name, payload in outputs.items():
        safe_name = "".join(
            ch.lower() if ch.isalnum() else "_" for ch in algo_name
        ).strip("_")
        with st.expander(algo_name):
            result = details[algo_name]
            st.write(f"Recovered order: `{result['order']}`")
            st.write(
                f"Total consecutive overlap: **{result['total_overlap']} bytes**"
            )
            st.download_button(
                label=f"Download reconstruction from {algo_name}",
                data=payload,
                file_name=f"reconstructed_{safe_name}.bin",
                mime="application/octet-stream",
                key=f"download_{safe_name}",
            )

st.subheader("Export experiment results")
csv_bytes = df.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download results as CSV",
    csv_bytes,
    "experiment_results.csv",
    "text/csv",
    use_container_width=False,
)

with st.expander("How to interpret the metrics"):
    st.markdown(
        """
- **Runtime:** wall-clock time measured by the shared `contract.run_algo` wrapper.
- **Peak memory:** peak traced Python memory during the solver call, in KB.
- **Total overlap:** sum of the selected directed overlaps along the returned path.
- **Accuracy:** fraction of fragment positions matching the known generated order. It is an evaluation-only measure.
- **Exact match:** whether the returned permutation equals the known original order.
- **Nodes explored:** algorithm-reported count. Interpret this according to each solver's definition.
- **Demo:** indicates that the registry supplied a placeholder solver because the real module was unavailable.
"""
    )
