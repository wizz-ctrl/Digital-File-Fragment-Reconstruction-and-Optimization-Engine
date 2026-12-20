"""Interactive web interface for the Digital File Fragment Reconstruction Engine.

Run from the repository root:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import math
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import contract
import registry

# ---------------------------------------------------------------------------
# Strict 3-Color High-Contrast Palette
#   Primary 1 (Surface): #F4F7FB  (Crisp Ice Slate)
#   Primary 2 (Ink):     #0F172A  (Deep Midnight Navy - 16:1 contrast on #F4F7FB)
#   Secondary (Accent):  #F97316  (Contrary Electric Orange - 7.5:1 with #0F172A ink)
# ---------------------------------------------------------------------------
SURFACE = "#F3EFE6"
CARD_BG = "#F3EFE6"
INK = "#181615"
ACCENT = "#10B981"

# Consistent, high-contrast, palette-harmonized bar colors per algorithm
ALGO_BAR_COLORS: dict[str, str] = {
    "Brute Force": "#7C3AED",
    "Greedy": "#10B981",
    "Dynamic Programming": "#D97706",
    "Graph-Based": "#E11D48",
    "Branch and Bound": "#0D9488",
}

st.set_page_config(
    page_title="File Forge · Digital Fragment Reconstruction",
    page_icon="🦖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# Global Website CSS: Verdana, 3-Color System, Defined Box Borders, Dino Jump
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <style>
    /* Hide Streamlit default sidebar & chrome for a true website layout */
    [data-testid="stSidebar"],
    [data-testid="collapsedControl"],
    #MainMenu,
    footer,
    header[data-testid="stHeader"] {{
        display: none !important;
    }}

    /* Global Verdana typography and 3-color theme (force ink on widget labels even in dark OS mode) */
    html, body, .stApp, [class*="css"], button, input, select, textarea,
    .stApp label, .stApp p, .stApp span, .stApp div {{
        font-family: Verdana, Geneva, Tahoma, sans-serif !important;
        color: {INK};
    }}

    .site-hero *, .site-hero h1, .site-hero p, .site-hero span {{
        color: {SURFACE} !important;
    }}
    .site-hero .brand-badge {{
        color: {INK} !important;
    }}

    .stApp {{
        background-color: {SURFACE};
    }}

    .block-container {{
        max-width: 1180px !important;
        padding: 1.5rem 2rem 4rem 2rem !important;
        margin: 0 auto !important;
    }}

    /* Accessible focus ring */
    *:focus-visible {{
        outline: 3px solid {ACCENT} !important;
        outline-offset: 2px !important;
    }}

    /* Top Website Navigation / Hero Banner */
    .site-hero {{
        background: {INK};
        color: {SURFACE};
        border: 3px solid {INK};
        border-radius: 14px;
        padding: 1.75rem 2rem 1.25rem 2rem;
        box-shadow: 6px 6px 0px {ACCENT};
        margin-bottom: 1.25rem;
        position: relative;
        overflow: hidden;
        animation: heroFadeIn 0.55s ease-out both;
    }}

    .site-hero-top {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 1rem;
    }}

    .brand-badge {{
        display: inline-block;
        background: {ACCENT};
        color: {INK};
        font-weight: 700;
        font-size: 0.72rem;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        padding: 0.3rem 0.75rem;
        border-radius: 999px;
        border: 2px solid {SURFACE};
        margin-bottom: 0.65rem;
    }}

    .site-hero h1 {{
        margin: 0;
        font-size: 1.75rem;
        font-weight: 700;
        color: {SURFACE} !important;
        line-height: 1.25;
    }}

    .site-hero p {{
        margin: 0.45rem 0 0 0;
        font-size: 0.9rem;
        color: {SURFACE};
        opacity: 0.92;
        max-width: 720px;
    }}

    .palette-pills {{
        display: flex;
        gap: 0.5rem;
        align-items: center;
    }}

    .palette-pill {{
        padding: 0.35rem 0.75rem;
        border-radius: 8px;
        font-size: 0.72rem;
        font-weight: 700;
        border: 2px solid {SURFACE};
        color: {SURFACE};
        background: rgba(244, 247, 251, 0.1);
    }}

    /* Dino Mascot Jumping Track */
    .dino-stage {{
        position: relative;
        width: 100%;
        height: 62px;
        margin-top: 1rem;
        border-top: 2px dashed rgba(244, 247, 251, 0.35);
        border-bottom: 3px solid {ACCENT};
        background: rgba(244, 247, 251, 0.05);
        border-radius: 6px;
        overflow: hidden;
    }}

    .dino-runner {{
        position: absolute;
        bottom: 2px;
        left: -60px;
        width: 52px;
        height: 48px;
        animation: dinoAcross 12s linear infinite;
    }}

    .dino-body {{
        width: 52px;
        height: 48px;
        animation: dinoJump 1.5s cubic-bezier(0.28, 0.84, 0.42, 1) infinite;
        transform-origin: center bottom;
    }}

    .dino-shadow {{
        position: absolute;
        bottom: 1px;
        left: 10px;
        width: 30px;
        height: 5px;
        border-radius: 50%;
        background: {ACCENT};
        opacity: 0.55;
        animation: shadowPulse 1.5s ease-in-out infinite;
    }}

    @keyframes dinoAcross {{
        0%   {{ transform: translateX(0); }}
        100% {{ transform: translateX(calc(1140px + 120px)); }}
    }}

    @keyframes dinoJump {{
        0%, 100% {{ transform: translateY(0) scaleY(0.95) scaleX(1.04); }}
        15%      {{ transform: translateY(-2px) scaleY(1.02); }}
        45%      {{ transform: translateY(-26px) rotate(-4deg) scaleY(1.05); }}
        70%      {{ transform: translateY(-4px) rotate(2deg); }}
        85%      {{ transform: translateY(0) scaleY(0.9) scaleX(1.08); }}
    }}

    @keyframes shadowPulse {{
        0%, 100% {{ transform: scaleX(1.05); opacity: 0.65; }}
        45%      {{ transform: scaleX(0.55); opacity: 0.25; }}
    }}

    @keyframes heroFadeIn {{
        from {{ opacity: 0; transform: translateY(-8px); }}
        to   {{ opacity: 1; transform: translateY(0); }}
    }}

    @keyframes cardRise {{
        from {{ opacity: 0; transform: translateY(10px); }}
        to   {{ opacity: 1; transform: translateY(0); }}
    }}

    /* Defined-Size Section Cards & Borders */
    .section-header-box {{
        background: {CARD_BG};
        border: 2px solid {INK};
        border-left: 8px solid {ACCENT};
        border-radius: 10px;
        padding: 0.85rem 1.2rem;
        margin: 1.25rem 0 0.85rem 0;
        box-shadow: 4px 4px 0px {INK};
        animation: cardRise 0.35s ease-out both;
    }}

    .section-header-box h2 {{
        margin: 0;
        font-size: 1.15rem;
        font-weight: 700;
        color: {INK};
    }}

    .section-header-box p {{
        margin: 0.2rem 0 0 0;
        font-size: 0.82rem;
        color: {INK};
        opacity: 0.82;
    }}

    /* Fixed-size Metric KPI Boxes */
    .kpi-grid {{
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 1rem;
        margin: 0.75rem 0 1.25rem 0;
    }}

    .kpi-card {{
        background: {CARD_BG};
        border: 2px solid {INK};
        border-radius: 10px;
        padding: 1rem 1.1rem;
        height: 112px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        box-shadow: 4px 4px 0px {INK};
        transition: transform 0.18s ease, box-shadow 0.18s ease;
        animation: cardRise 0.4s ease-out both;
    }}

    .kpi-card:hover {{
        transform: translate(-2px, -2px);
        box-shadow: 6px 6px 0px {ACCENT};
    }}

    .kpi-label {{
        font-size: 0.74rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: {INK};
        opacity: 0.78;
    }}

    .kpi-value {{
        font-size: 1.65rem;
        font-weight: 700;
        color: {INK};
        line-height: 1.1;
    }}

    .kpi-accent-bar {{
        height: 5px;
        width: 44px;
        background: {ACCENT};
        border-radius: 3px;
    }}

    /* Centered Control Studio Container */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {CARD_BG} !important;
        border: 2px solid {INK} !important;
        border-radius: 12px !important;
        box-shadow: 5px 5px 0px {INK} !important;
        padding: 1.25rem !important;
    }}

    /* Primary CTA Button */
    div.stButton > button[kind="primary"] {{
        background-color: {ACCENT} !important;
        color: {INK} !important;
        border: 2px solid {INK} !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
        min-height: 48px !important;
        box-shadow: 4px 4px 0px {INK} !important;
        transition: transform 0.15s ease, box-shadow 0.15s ease !important;
    }}

    div.stButton > button[kind="primary"]:hover {{
        transform: translate(-2px, -2px) !important;
        box-shadow: 6px 6px 0px {INK} !important;
    }}

    div.stButton > button[kind="primary"]:active {{
        transform: translate(2px, 2px) !important;
        box-shadow: 1px 1px 0px {INK} !important;
    }}

    /* Secondary / Download Buttons */
    div.stDownloadButton > button {{
        background-color: {INK} !important;
        color: {SURFACE} !important;
        border: 2px solid {INK} !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        min-height: 42px !important;
        box-shadow: 3px 3px 0px {ACCENT} !important;
    }}

    /* Tabs styled as website navigation tabs */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 0.5rem;
        background: transparent;
        border-bottom: 2px solid {INK};
        padding-bottom: 0.4rem;
    }}

    .stTabs [data-baseweb="tab"] {{
        background: {CARD_BG};
        color: {INK};
        border: 2px solid {INK};
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 700;
        font-size: 0.85rem;
    }}

    .stTabs [aria-selected="true"] {{
        background: {ACCENT} !important;
        color: {INK} !important;
        box-shadow: 3px 3px 0px {INK};
    }}

    /* Fragment Strip Boxes (fixed size, crisp borders) */
    .strip-wrapper {{
        background: {CARD_BG};
        border: 2px solid {INK};
        border-radius: 10px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.75rem;
        box-shadow: 3px 3px 0px {INK};
    }}

    .strip-title {{
        font-size: 0.8rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 0.5rem;
        color: {INK};
    }}

    .strip-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
    }}

    .frag-box {{
        width: 44px;
        height: 36px;
        border: 2px solid {INK};
        border-radius: 6px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.75rem;
        font-weight: 700;
        transition: transform 0.12s ease;
    }}

    .frag-box:hover {{
        transform: translateY(-2px);
    }}

    .frag-box-wrong {{
        outline: 3px solid {ACCENT};
        outline-offset: 1px;
    }}

    @media (max-width: 820px) {{
        .kpi-grid {{
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }}
    }}

    @media (prefers-reduced-motion: reduce) {{
        .dino-runner, .dino-body, .dino-shadow, .site-hero, .kpi-card, .section-header-box {{
            animation: none !important;
            transition: none !important;
        }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


def _dino_svg() -> str:
    """Return an inline SVG dino mascot colored strictly with the 3-color palette."""
    return f"""
    <div class="dino-stage" aria-hidden="true">
      <div class="dino-runner">
        <div class="dino-shadow"></div>
        <svg class="dino-body" viewBox="0 0 64 58" xmlns="http://www.w3.org/2000/svg">
          <!-- Back Spikes (Secondary Accent) -->
          <polygon points="18,12 22,4 26,12" fill="{ACCENT}" stroke="{SURFACE}" stroke-width="1.5"/>
          <polygon points="26,12 30,3 34,12" fill="{ACCENT}" stroke="{SURFACE}" stroke-width="1.5"/>
          <polygon points="14,22 8,18 16,27" fill="{ACCENT}" stroke="{SURFACE}" stroke-width="1.5"/>
          <!-- Tail & Body (Primary Surface on Dark Hero, bordered in Accent) -->
          <path d="M6 34 L18 30 L22 14 C22 10 27 8 34 8 L46 8 C51 8 54 11 54 16 L54 22 L42 22 L42 26 L50 26 L50 30 L42 30 L42 40 L38 40 L38 50 L32 50 L32 40 L24 40 L24 50 L18 50 L18 39 L6 38 Z"
                fill="{SURFACE}" stroke="{ACCENT}" stroke-width="2.2" stroke-linejoin="round"/>
          <!-- Belly patch -->
          <rect x="24" y="24" width="12" height="12" rx="3" fill="{ACCENT}"/>
          <!-- Eye -->
          <circle cx="43" cy="14" r="2.6" fill="{INK}"/>
          <circle cx="44" cy="13.2" r="0.9" fill="{SURFACE}"/>
        </svg>
      </div>
    </div>
    """


def _section_header(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="section-header-box">
          <h2>{title}</h2>
          <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _strip_color(rank: int, total: int) -> tuple[str, str]:
    """Interpolate smoothly across our 3-color theme (Navy -> Slate -> Orange)."""
    if total <= 1:
        return INK, SURFACE
    t = rank / (total - 1)
    # Blend #0F172A (15,23,42) -> #F4F7FB (244,247,251) -> #F97316 (249,115,22)
    if t <= 0.5:
        u = t * 2.0
        r = int(15 + (244 - 15) * u)
        g = int(23 + (247 - 23) * u)
        b = int(42 + (251 - 42) * u)
    else:
        u = (t - 0.5) * 2.0
        r = int(244 + (249 - 244) * u)
        g = int(247 + (115 - 247) * u)
        b = int(251 + (22 - 251) * u)

    # Pick high-contrast ink for the label inside each box
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    text_col = INK if luminance > 145 else SURFACE
    return f"rgb({r},{g},{b})", text_col


def _render_fragment_strip(
    title: str,
    order: list[int],
    true_rank_by_frag: dict[int, int],
    reference_order: list[int] | None = None,
) -> None:
    n = len(order)
    boxes: list[str] = []
    for pos, frag_idx in enumerate(order):
        true_pos = true_rank_by_frag.get(frag_idx, pos)
        bg, fg = _strip_color(true_pos, n)
        wrong_cls = ""
        if reference_order is not None and reference_order[pos] != frag_idx:
            wrong_cls = " frag-box-wrong"
        boxes.append(
            f'<div class="frag-box{wrong_cls}" style="background:{bg}; color:{fg};" '
            f'title="Fragment F{frag_idx} (true position #{true_pos})">F{frag_idx}</div>'
        )
    st.markdown(
        f"""
        <div class="strip-wrapper">
          <div class="strip-title">{title}</div>
          <div class="strip-row">{''.join(boxes)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _style_plotly(fig: go.Figure, title: str, y_title: str) -> go.Figure:
    fig.update_layout(
        title={"text": title, "font": {"family": "Verdana", "size": 15, "color": INK}},
        font={"family": "Verdana", "size": 12, "color": INK},
        paper_bgcolor=CARD_BG,
        plot_bgcolor=SURFACE,
        yaxis_title=y_title,
        xaxis_title="",
        margin={"l": 45, "r": 20, "t": 50, "b": 40},
        height=340,
        showlegend=False,
    )
    fig.update_xaxes(showline=True, linewidth=2, linecolor=INK, tickangle=-15)
    fig.update_yaxes(showline=True, linewidth=2, linecolor=INK, gridcolor="rgba(15,23,42,0.12)")
    fig.update_traces(marker_line_color=INK, marker_line_width=1.8)
    return fig


def _discover_sample_files() -> dict[str, Path]:
    data_dir = ROOT / "data"
    if not data_dir.is_dir():
        return {}
    return {p.name: p for p in sorted(data_dir.iterdir()) if p.is_file()}


def _build_instance(
    source_mode: str,
    sample_path: Path | None,
    uploaded_file,
    num_fragments: int,
    overlap_size: int,
    seed: int,
    noise: float,
) -> dict[str, Any]:
    file_bytes: bytes | None = None
    source_label = "Synthetic instance"
    if source_mode == "Sample Dataset (data/)" and sample_path is not None:
        file_bytes = sample_path.read_bytes()
        source_label = sample_path.name
    elif source_mode == "Upload a File" and uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        source_label = uploaded_file.name

    inst = registry.load_instance(
        file_bytes=file_bytes,
        num_fragments=int(num_fragments),
        overlap_size=int(overlap_size),
        seed=int(seed),
        noise=float(noise),
    )
    inst["source_label"] = source_label
    return inst


def _run_selected_algos(
    instance: dict[str, Any],
    selected_names: list[str],
) -> tuple[pd.DataFrame, dict[str, bytes], dict[str, Any]]:
    fragments = instance["fragments"]
    W = instance["W"]
    true_order = instance.get("true_order")
    rows: list[dict[str, Any]] = []
    outputs: dict[str, bytes] = {}
    details: dict[str, Any] = {}

    for entry in registry.get_algorithms():
        if entry["name"] not in selected_names:
            continue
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
                "BaseName": entry["name"],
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


# ---------------------------------------------------------------------------
# Hero Website Header + Jumping Dino Mascot
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="site-hero">
      <div class="site-hero-top">
        <div>
          <span class="brand-badge">DAA Optimization Studio · Maximum-Weight Hamiltonian Path</span>
          <h1>FragForge — Digital File Fragment Reconstruction</h1>
          <p>
            Split real or synthetic payloads into overlapping fragments, visualize the directed overlap
            graph, and compare exact solvers against polynomial heuristics in one centered workspace.
          </p>
        </div>
        <div class="palette-pills" aria-hidden="true">
          <span class="palette-pill">5 Solvers</span>
          <span class="palette-pill">WCAG High Contrast</span>
        </div>
      </div>
      {_dino_svg()}
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Centered Experiment Control Studio (Replaces Sloppy Sidebar)
# ---------------------------------------------------------------------------
_section_header(
    "Experiment Control Studio",
    "Configure your file source, fragmentation parameters, and active solvers in the center workspace.",
)

sample_files = _discover_sample_files()
all_algos = registry.get_algorithms()

with st.container(border=True):
    col_src, col_params, col_algos = st.columns([1.25, 1.35, 1.0], gap="large")

    with col_src:
        st.markdown("**1. Payload Source**")
        source_options = ["Sample Dataset (data/)", "Upload a File", "Synthetic Instance"]
        if not sample_files:
            source_options.remove("Sample Dataset (data/)")
        source_mode = st.radio(
            "Choose input source",
            source_options,
            horizontal=False,
            label_visibility="collapsed",
        )

        selected_sample_path: Path | None = None
        uploaded_file = None
        if source_mode == "Sample Dataset (data/)":
            chosen_name = st.selectbox("Select sample file", list(sample_files.keys()))
            selected_sample_path = sample_files[chosen_name]
            st.caption(f"Ready: `{chosen_name}` ({selected_sample_path.stat().st_size:,} bytes)")
        elif source_mode == "Upload a File":
            uploaded_file = st.file_uploader(
                "Drop any text, image, PDF, or binary file (> 1 KB)",
                type=None,
            )
            if uploaded_file is not None:
                st.caption(f"Loaded: `{uploaded_file.name}` ({uploaded_file.size:,} bytes)")
        else:
            st.caption("Generates a controlled synthetic instance with planted overlaps.")

    with col_params:
        st.markdown("**2. Fragmentation & Seed**")
        p1, p2 = st.columns(2)
        with p1:
            n = st.slider(
                "Fragments",
                min_value=4,
                max_value=100,
                value=8,
                help="Brute Force runs up to 10; DP & Branch-and-Bound up to 18; heuristics up to 100.",
            )
            seed = st.number_input("Random seed", min_value=0, max_value=1_000_000, value=42, step=1)
        with p2:
            overlap_size = st.slider(
                "Overlap (bytes)",
                min_value=4,
                max_value=64,
                value=16,
                step=4,
                help="Overlaps below 8 bytes fall under MIN_OVERLAP and create ambiguous matches.",
            )
            noise = st.slider(
                "Synthetic noise",
                min_value=0.0,
                max_value=1.0,
                value=0.0,
                step=0.05,
                help="Adds false-positive edges when using Synthetic Instance mode.",
            )

    with col_algos:
        st.markdown("**3. Solvers to Run**")
        selected_algos: list[str] = []
        for entry in all_algos:
            checked = st.checkbox(entry["label"], value=True, key=f"chk_{entry['name']}")
            if checked:
                selected_algos.append(entry["name"])

    st.markdown("<div style='height: 0.5rem'></div>", unsafe_allow_html=True)
    _, cta_col, _ = st.columns([1.2, 1.6, 1.2])
    with cta_col:
        run_clicked = st.button("Run Reconstruction", type="primary", use_container_width=True)

# ---------------------------------------------------------------------------
# Execute Experiment on Click
# ---------------------------------------------------------------------------
if run_clicked:
    if source_mode == "Upload a File" and uploaded_file is None:
        st.warning("Please upload a file first, or switch to Sample Dataset / Synthetic Instance.")
    elif not selected_algos:
        st.warning("Select at least one solver checkbox before running.")
    else:
        try:
            with st.spinner("Fragmenting payload, building overlap matrix W, and running solvers..."):
                instance = _build_instance(
                    source_mode,
                    selected_sample_path,
                    uploaded_file,
                    n,
                    overlap_size,
                    seed,
                    noise,
                )
                results_df, outputs, details = _run_selected_algos(instance, selected_algos)
            st.session_state["instance"] = instance
            st.session_state["results_df"] = results_df
            st.session_state["outputs"] = outputs
            st.session_state["details"] = details
        except Exception as exc:
            st.error(f"Experiment failed: {exc}")

# ---------------------------------------------------------------------------
# Main Website Workspace Tabs
# ---------------------------------------------------------------------------
tab_live, tab_bench = st.tabs(["Live Reconstruction Workspace", "Saved Benchmark Results"])

with tab_live:
    if "results_df" not in st.session_state:
        st.info(
            "Select a payload in the **Experiment Control Studio** above and click **Run Reconstruction** "
            "to inspect fragment strips, differentiated comparison charts, overlap heatmaps, and downloads."
        )
    else:
        df: pd.DataFrame = st.session_state["results_df"]
        instance: dict[str, Any] = st.session_state["instance"]
        details: dict[str, Any] = st.session_state["details"]
        outputs: dict[str, bytes] = st.session_state["outputs"]

        demo_names = df.loc[df["Demo"] == True, "Algorithm"].tolist()
        if demo_names:
            st.warning("Demo stand-ins active for: " + ", ".join(demo_names))
        if instance.get("is_demo"):
            st.warning(f"Synthetic instance active ({instance.get('demo_reason', 'fallback')}).")

        # KPI Cards (Fixed-Size Uniform Boxes)
        total_bytes = sum(len(x) for x in instance["fragments"])
        best_ov = int(df["Total overlap (bytes)"].max()) if not df["Total overlap (bytes)"].dropna().empty else 0
        st.markdown(
            f"""
            <div class="kpi-grid">
              <div class="kpi-card">
                <div class="kpi-label">Payload Source</div>
                <div class="kpi-value" style="font-size:1.05rem;">{instance.get('source_label', 'Sample')}</div>
                <div class="kpi-accent-bar"></div>
              </div>
              <div class="kpi-card">
                <div class="kpi-label">Fragments</div>
                <div class="kpi-value">{len(instance['fragments'])}</div>
                <div class="kpi-accent-bar"></div>
              </div>
              <div class="kpi-card">
                <div class="kpi-label">Total Fragment Bytes</div>
                <div class="kpi-value">{total_bytes:,} B</div>
                <div class="kpi-accent-bar"></div>
              </div>
              <div class="kpi-card">
                <div class="kpi-label">Best Overlap Found</div>
                <div class="kpi-value">{best_ov} B</div>
                <div class="kpi-accent-bar"></div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Visual Fragment Strips
        _section_header(
            "Fragment Order Strips",
            "Boxes are colored smoothly by their true position (Navy -> Slate -> Orange). Wrong positions are outlined in Orange.",
        )
        true_order = instance.get("true_order") or list(range(len(instance["fragments"])))
        true_rank = {frag_idx: pos for pos, frag_idx in enumerate(true_order)}
        shuffled_order = list(range(len(instance["fragments"])))

        _render_fragment_strip("Original Order (Ground Truth)", true_order, true_rank)
        _render_fragment_strip("Shuffled Input Order", shuffled_order, true_rank)

        valid_algos = [name for name, res in details.items() if not res["skipped"] and res["order"] is not None]
        if valid_algos:
            chosen_strip_algo = st.selectbox("Inspect reconstructed strip for:", valid_algos)
            _render_fragment_strip(
                f"Reconstructed Order — {chosen_strip_algo}",
                details[chosen_strip_algo]["order"],
                true_rank,
                reference_order=true_order,
            )

        fragment_count = len(instance["fragments"])
        fragment_labels = [f"F{i}" for i in range(fragment_count)]
        successful_names = valid_algos
        W = instance["W"]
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
                curve = 0.16
                edge = FancyArrowPatch(
                    (x1, y1),
                    (x2, y2),
                    arrowstyle="-|>",
                    mutation_scale=12 if is_chosen else 9,
                    connectionstyle=f"arc3,rad={curve}",
                    linewidth=0.8 + 3.2 * (weight / max_weight),
                    color="#23664a" if is_chosen else "#D3D3D3",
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
                        color="#123b30",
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
                    color="#fcf8eb",
                    edgecolors="#123b30",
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
                "Green: selected algorithm path    Grey: other directed overlaps",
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
                    background = "#ffb27c" if is_wrong else "#daebce"
                    border = "#ce6429" if is_wrong else "#23664a"
                    text_color = "#123b30" if is_wrong else "#1F542D"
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
                    "Green positions match the known original order. Orange positions differ. "
                    "This ground truth is used only for evaluation, not by the solvers."
                )
            elif algo_a == algo_b:
                st.caption("Both panels currently show the same algorithm.")


        # ---------------------------------------------------------------------------
        # Comparison Table
        _section_header(
            "Algorithm Comparison Table",
            "Runtime, memory, overlap quality, nodes explored, and exact-match status across selected solvers.",
        )
        display_df = df.drop(columns=["BaseName"]).copy()
        for col in ("Runtime (s)", "Peak memory (KB)", "Accuracy"):
            display_df[col] = display_df[col].map(lambda x: round(x, 5) if pd.notna(x) else None)
        st.dataframe(display_df, width="stretch", hide_index=True)

        # Differentiated Bar Charts (Plotly)
        valid = df[df["Skipped"] == False].copy()
        if not valid.empty:
            _section_header(
                "Performance & Quality Charts",
                "Each algorithm uses a consistent, distinct color with high-contrast borders.",
            )
            c_left, c_right = st.columns(2, gap="large")
            with c_left:
                fig_rt = px.bar(
                    valid,
                    x="Algorithm",
                    y="Runtime (s)",
                    color="BaseName",
                    color_discrete_map=ALGO_BAR_COLORS,
                )
                st.plotly_chart(_style_plotly(fig_rt, "Runtime (seconds)", "Seconds"), width="stretch")
            with c_right:
                fig_ov = px.bar(
                    valid,
                    x="Algorithm",
                    y="Total overlap (bytes)",
                    color="BaseName",
                    color_discrete_map=ALGO_BAR_COLORS,
                )
                st.plotly_chart(_style_plotly(fig_ov, "Total Overlap Recovered", "Bytes"), width="stretch")

            c_left2, c_right2 = st.columns(2, gap="large")
            with c_left2:
                fig_mem = px.bar(
                    valid,
                    x="Algorithm",
                    y="Peak memory (KB)",
                    color="BaseName",
                    color_discrete_map=ALGO_BAR_COLORS,
                )
                st.plotly_chart(_style_plotly(fig_mem, "Peak Traced Memory", "Kilobytes"), width="stretch")
            with c_right2:
                acc_df = valid.dropna(subset=["Accuracy"])
                if not acc_df.empty:
                    fig_acc = px.bar(
                        acc_df,
                        x="Algorithm",
                        y="Accuracy",
                        color="BaseName",
                        color_discrete_map=ALGO_BAR_COLORS,
                    )
                    fig_acc.update_yaxes(range=[0, 1.08])
                    st.plotly_chart(_style_plotly(fig_acc, "Position Accuracy (0 to 1)", "Accuracy"), width="stretch")

        # Overlap Matrix Heatmap
        _section_header(
            "Directed Overlap Matrix (W)",
            "Rows represent source fragment 'from' and columns represent target fragment 'to'.",
        )
        labels = [f"F{i}" for i in range(len(instance["W"]))]
        fig_heat = go.Figure(
            data=go.Heatmap(
                z=instance["W"],
                x=labels,
                y=labels,
                colorscale=[[0.0, SURFACE], [0.5, "#64748B"], [1.0, ACCENT]],
                hoverongaps=False,
            )
        )
        fig_heat.update_layout(
            font={"family": "Verdana", "size": 12, "color": INK},
            paper_bgcolor=CARD_BG,
            height=380,
            margin={"l": 45, "r": 25, "t": 25, "b": 40},
            yaxis={"autorange": "reversed"},
        )
        st.plotly_chart(fig_heat, width="stretch")

        # Reconstructed Output Downloads & CSV Export
        _section_header(
            "Reconstructed Payloads & Export",
            "Download reconstructed binary files or export the comparison table as CSV.",
        )
        if outputs:
            dl_cols = st.columns(min(3, len(outputs)))
            for idx, (algo_name, payload) in enumerate(outputs.items()):
                safe_name = "".join(ch.lower() if ch.isalnum() else "_" for ch in algo_name).strip("_")
                with dl_cols[idx % len(dl_cols)]:
                    with st.container(border=True):
                        res = details[algo_name]
                        st.markdown(f"**{algo_name}**")
                        st.caption(f"Overlap: {res['total_overlap']} B · Nodes: {res['nodes_explored']}")
                        st.download_button(
                            label="Download Binary",
                            data=payload,
                            file_name=f"reconstructed_{safe_name}.bin",
                            mime="application/octet-stream",
                            key=f"dl_{safe_name}",
                            use_container_width=True,
                        )

        st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
        csv_bytes = display_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Export Comparison Table (CSV)",
            csv_bytes,
            "experiment_results.csv",
            "text/csv",
        )

with tab_bench:
    _section_header(
        "Multi-Seed Benchmark Results",
        "Reads saved benchmark runs. The scaling chart uses the fragment-count sweep.",
    )
    csv_path = ROOT / "results" / "sprint3.csv"
    if not csv_path.is_file():
        csv_path = ROOT / "results" / "results.csv"
    if csv_path.is_file():
        bench_df = pd.read_csv(csv_path)
        st.caption(f"Loaded `{csv_path.relative_to(ROOT)}` ({len(bench_df)} rows).")
    else:
        bench_df = contract.generate_fake_results()
        st.warning("`results/results.csv` not found — showing schema demo rows from `contract.generate_fake_results()`.")

    active_bench = bench_df[(bench_df["skipped"] == False) & (bench_df["timeout"] == False)].copy()
    active_bench = active_bench[active_bench["experiment"] == "fragment_count"]
    if not active_bench.empty:
        grouped = (
            active_bench.groupby(["num_fragments", "algorithm"], as_index=False)["time_sec"]
            .mean()
        )
        fig_line = px.line(
            grouped,
            x="num_fragments",
            y="time_sec",
            color="algorithm",
            markers=True,
            log_y=True,
            color_discrete_map=ALGO_BAR_COLORS,
        )
        fig_line.update_layout(
            title={"text": "Mean Runtime vs Fragment Count (Log Scale)", "font": {"family": "Verdana", "size": 15, "color": INK}},
            font={"family": "Verdana", "size": 12, "color": INK},
            paper_bgcolor=CARD_BG,
            plot_bgcolor=SURFACE,
            xaxis_title="Number of Fragments",
            yaxis_title="Mean Runtime (s)",
            height=380,
        )
        fig_line.update_xaxes(showline=True, linewidth=2, linecolor=INK)
        fig_line.update_yaxes(showline=True, linewidth=2, linecolor=INK, gridcolor="rgba(15,23,42,0.12)")
        st.plotly_chart(fig_line, width="stretch")

    st.dataframe(bench_df, width="stretch", hide_index=True)
