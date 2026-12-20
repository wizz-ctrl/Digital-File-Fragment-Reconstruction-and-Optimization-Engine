import React, { useLayoutEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, ChevronLeft, ChevronRight, Columns2, Network, Pause, Play, RotateCcw } from "lucide-react";

const MAX_GRAPH_LABEL_NODES = 18;
const REPLAY_STEP_MS = 500;

function buildEdgesFromOrder(order) {
  const edges = [];
  for (let i = 0; i < order.length - 1; i++) {
    edges.push([order[i], order[i + 1]]);
  }
  return edges;
}

function DirectedOverlapGraph({ W, rows }) {
  const [algoName, setAlgoName] = useState(rows[0]?.algorithm || "");
  const selected = rows.find((r) => r.algorithm === algoName) || rows[0];

  const n = W.length;
  const positiveWeights = useMemo(() => {
    const vals = [];
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < n; j++) {
        if (i !== j && W[i][j] > 0) vals.push(W[i][j]);
      }
    }
    return vals;
  }, [W, n]);

  const maxWeight = Math.max(1, ...positiveWeights);
  const [threshold, setThreshold] = useState(0);

  if (!selected) return null;

  const pathEdges = selected.edges_used?.length
    ? selected.edges_used
    : buildEdgesFromOrder(selected.order);
  const chosenSet = new Set(pathEdges.map(([u, v]) => `${u}->${v}`));

  const visibleEdges = [];
  for (let i = 0; i < n; i++) {
    for (let j = 0; j < n; j++) {
      if (i !== j && W[i][j] > 0 && W[i][j] >= threshold) {
        visibleEdges.push([i, j, W[i][j], chosenSet.has(`${i}->${j}`)]);
      }
    }
  }

  const hiddenChosenCount = pathEdges.filter(([u, v]) => W[u][v] === 0 || W[u][v] < threshold).length;

  // Circular layout matching Adeenah's Sprint 2 design
  const cx = 320;
  const cy = 225;
  const rx = 215;
  const ry = 165;
  const nodeR = n <= 12 ? 19 : 14;
  const positions = Array.from({ length: n }, (_, i) => {
    const angle = -Math.PI / 2 + (2 * Math.PI * i) / n;
    return { x: cx + rx * Math.cos(angle), y: cy + ry * Math.sin(angle) };
  });

  // Sort so non-chosen edges render beneath highlighted path edges
  visibleEdges.sort((a, b) => Number(a[3]) - Number(b[3]));

  return (
    <section className="block">
      <span className="perch" data-perch="graph" />
      <div className="row strip-head">
        <h2><Network />Directed overlap graph</h2>
        <span className="select">
          <select aria-label="Algorithm whose path is highlighted" value={selected.algorithm} onChange={(e) => setAlgoName(e.target.value)}>
            {rows.map((r) => <option key={r.algorithm}>{r.algorithm}</option>)}
          </select>
          <ChevronDown size={18} />
        </span>
      </div>
      <p className="caption">
        Highlighted edges show the path chosen by <strong>{selected.algorithm}</strong>. Adjust the minimum overlap slider to filter weak edges.
      </p>

      <div style={{ maxWidth: "380px", marginBottom: "18px" }}>
        <label className="slider">
          <span>Minimum overlap<output>{threshold} B</output></span>
          <input
            type="range"
            min={0}
            max={maxWeight}
            step={1}
            value={threshold}
            style={{ "--fill": `${(threshold / maxWeight) * 100}%` }}
            onChange={(e) => setThreshold(+e.target.value)}
          />
          <span className="bounds">0 B<span>{maxWeight} B</span></span>
        </label>
      </div>

      <div className="scroll" role="region" aria-label="Directed overlap graph visualization" tabIndex={0}>
        <svg viewBox="0 0 640 450" style={{ width: "100%", maxHeight: "460px", minWidth: "460px" }}>
          <defs>
            <marker id="arrow-muted" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--muted)" fillOpacity="0.45" />
            </marker>
            <marker id="arrow-active" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--accent)" />
            </marker>
          </defs>

          {visibleEdges.map(([i, j, w, isChosen]) => {
            const p1 = positions[i];
            const p2 = positions[j];
            const dx = p2.x - p1.x;
            const dy = p2.y - p1.y;
            const dist = Math.hypot(dx, dy) || 1;
            const ux = dx / dist;
            const uy = dy / dist;

            // Trim endpoints to sit right outside the circular nodes
            const sx = p1.x + ux * (nodeR + 2);
            const sy = p1.y + uy * (nodeR + 2);
            const ex = p2.x - ux * (nodeR + 6);
            const ey = p2.y - uy * (nodeR + 6);

            // Curve opposite directions for (i->j) vs (j->i)
            const offset = Math.min(44, dist * 0.16);
            const mx = (sx + ex) / 2 - uy * offset;
            const my = (sy + ey) / 2 + ux * offset;
            const strokeW = 0.9 + 2.8 * (w / maxWeight);

            return (
              <g key={`${i}-${j}`}>
                <path
                  d={`M ${sx} ${sy} Q ${mx} ${my} ${ex} ${ey}`}
                  fill="none"
                  stroke={isChosen ? "var(--accent)" : "var(--line)"}
                  strokeOpacity={isChosen ? 1 : 0.72}
                  strokeWidth={isChosen ? Math.max(2.4, strokeW) : strokeW}
                  markerEnd={isChosen ? "url(#arrow-active)" : "url(#arrow-muted)"}
                />
                {isChosen && n <= MAX_GRAPH_LABEL_NODES && (
                  <g transform={`translate(${(sx + 2 * mx + ex) / 4}, ${(sy + 2 * my + ey) / 4})`}>
                    <rect x="-14" y="-9" width="28" height="18" rx="5" fill="var(--paper)" stroke="var(--accent)" strokeWidth="1.2" />
                    <text textAnchor="middle" dominantBaseline="central" fontSize="10" fontWeight="700" fill="var(--ink)">
                      {w}
                    </text>
                  </g>
                )}
              </g>
            );
          })}

          {positions.map((pos, i) => (
            <g key={i}>
              <circle
                cx={pos.x}
                cy={pos.y}
                r={nodeR}
                fill="var(--paper)"
                stroke="var(--strong)"
                strokeWidth="2.2"
              />
              <text
                x={pos.x}
                y={pos.y}
                textAnchor="middle"
                dominantBaseline="central"
                fontSize={n <= 12 ? "11" : "9.5"}
                fontWeight="750"
                fill="var(--ink)"
              >
                {`F${i}`}
              </text>
            </g>
          ))}
        </svg>
      </div>

      <p className="caption">
        Showing {visibleEdges.length} directed edges ({pathEdges.length} in selected path).
      </p>
      {hiddenChosenCount > 0 && (
        <p className="notice" role="status">
          {hiddenChosenCount} selected-path edge(s) are hidden by the current minimum-overlap threshold ({threshold} B).
        </p>
      )}
    </section>
  );
}

function StepReplay({ W, rows, numFragments }) {
  const [algoName, setAlgoName] = useState(rows[0]?.algorithm || "");
  const selected = rows.find((r) => r.algorithm === algoName) || rows[0];
  const steps = selected?.steps?.length ? selected.steps : buildEdgesFromOrder(selected?.order || []);
  const [stepPos, setStepPos] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [restartCount, setRestartCount] = useState(0);
  const clampedStep = Math.min(stepPos, steps.length);
  const chainsView = useRef(null);
  const timeline = useRef(null);
  const previousFrame = useRef(null);
  const stepFraction = useRef(0);

  useLayoutEffect(() => {
    const panel = chainsView.current;
    if (!panel) return;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const previous = previousFrame.current;
    const tiles = [...panel.querySelectorAll("[data-fragment]")];
    for (const tile of tiles) tile.getAnimations().forEach(animation => animation.cancel());
    const viewport = panel.getBoundingClientRect();
    const positions = new Map(tiles.map(tile => {
      const bounds = tile.getBoundingClientRect();
      return [tile.dataset.fragment, {
        x: bounds.left - viewport.left + panel.scrollLeft,
        y: bounds.top - viewport.top + panel.scrollTop,
        width: bounds.width,
      }];
    }));
    previousFrame.current = { algoName, step: clampedStep, positions };
    const adjacent = previous?.algoName === algoName && Math.abs(previous.step - clampedStep) === 1;
    if (adjacent && !reducedMotion) {
      for (const tile of tiles) {
        const start = previous.positions.get(tile.dataset.fragment);
        if (!start) continue;
        const end = positions.get(tile.dataset.fragment);
        const dx = start.x - end.x;
        const dy = start.y - end.y;
        const scale = start.width / end.width;
        if (Math.abs(dx) + Math.abs(dy) < .5 && Math.abs(scale - 1) < .01) continue;
        tile.animate(
          [{ transform: `translate(${dx}px, ${dy}px) scaleX(${scale})` }, { transform: "none" }],
          { duration: 365, easing: "cubic-bezier(.2,.75,.25,1)" },
        );
      }
    }

    const join = panel.querySelector(".wrong");
    if (!join) return;
    const { y } = positions.get(join.dataset.fragment);
    const bottom = y + join.offsetHeight;
    const top = panel.scrollTop;
    if (y < top || bottom > top + panel.clientHeight) {
      panel.scrollTo({
        top: y < top ? y - 8 : bottom - panel.clientHeight + 8,
        behavior: reducedMotion ? "instant" : "smooth",
      });
    }
  }, [clampedStep, algoName]);

  useLayoutEffect(() => {
    const track = timeline.current;
    if (!track || !steps.length) return;
    const paint = step => track.style.setProperty("--playhead", `${step / steps.length * 100}%`);
    paint(clampedStep + stepFraction.current);
    if (!playing || clampedStep >= steps.length) return;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const start = performance.now() - stepFraction.current * REPLAY_STEP_MS;
    let frame;
    function tick(now) {
      const fraction = Math.max(0, Math.min(1, (now - start) / REPLAY_STEP_MS));
      if (!reducedMotion) {
        stepFraction.current = fraction;
        paint(clampedStep + fraction);
      }
      if (fraction < 1) {
        frame = window.requestAnimationFrame(tick);
      } else {
        const nextStep = clampedStep + 1;
        stepFraction.current = 0;
        setStepPos(nextStep);
        if (nextStep === steps.length) setPlaying(false);
      }
    }
    frame = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(frame);
  }, [playing, clampedStep, steps.length, algoName, restartCount]);

  if (!selected) return null;

  function seek(step) {
    stepFraction.current = 0;
    timeline.current?.style.setProperty("--playhead", `${step / steps.length * 100}%`);
    setPlaying(false);
    setStepPos(step);
  }

  function togglePlayback() {
    if (playing) {
      setPlaying(false);
      return;
    }
    if (clampedStep === steps.length) setStepPos(0);
    setPlaying(true);
  }
  const isGreedy = selected.base_name === "Greedy";
  const latestEdge = clampedStep > 0 ? steps[clampedStep - 1] : null;

  let greedyChains = [];
  if (isGreedy) {
    const succ = new Map();
    const pred = new Map();
    for (let k = 0; k < clampedStep; k++) {
      const [u, v] = steps[k];
      succ.set(u, v);
      pred.set(v, u);
    }
    const seen = new Set();
    for (let node = 0; node < numFragments; node++) {
      if (pred.has(node)) continue;
      const chain = [];
      let curr = node;
      while (curr !== undefined && !seen.has(curr)) {
        chain.push(curr);
        seen.add(curr);
        curr = succ.get(curr);
      }
      if (chain.length) greedyChains.push(chain);
    }
    for (let node = 0; node < numFragments; node++) {
      if (!seen.has(node)) greedyChains.push([node]);
    }
  }

  const builtPrefix = !isGreedy
    ? selected.order.slice(0, Math.min(clampedStep + 1, selected.order.length))
    : [];
  const remaining = !isGreedy
    ? selected.order.slice(Math.min(clampedStep + 1, selected.order.length))
    : [];

  return (
    <section className="block">
      <span className="perch" data-perch="replay" />
      <div className="row strip-head">
        <h2><Play />Reconstruction step replay</h2>
        <span className="select">
          <select
            aria-label="Choose algorithm to replay"
            value={selected.algorithm}
            onChange={(e) => {
              setAlgoName(e.target.value);
              seek(0);
            }}
          >
            {rows.map((r) => <option key={r.algorithm}>{r.algorithm}</option>)}
          </select>
          <ChevronDown size={18} />
        </span>
      </div>

      {steps.length === 0 ? (
        <p className="caption">No join edges recorded for this run.</p>
      ) : (
        <>
          <div className="row" style={{ marginBottom: "18px", alignItems: "flex-end" }}>
            <div style={{ flex: "1 1 280px" }}>
              <label className="slider">
                <span>Replay step<output>{clampedStep} / {steps.length}</output></span>
                <span ref={timeline} className="replay-timeline" style={{ "--playhead": `${clampedStep / steps.length * 100}%` }}>
                <input
                  type="range"
                  min={0}
                  max={steps.length}
                  step={1}
                  value={clampedStep}
                  aria-label="Replay step"
                  aria-valuetext={`Step ${clampedStep} of ${steps.length}`}
                  onChange={(e) => seek(+e.target.value)}
                />
                  <span className="replay-track" aria-hidden="true"><i /></span>
                </span>
                <span className="bounds">Start (0)<span>Complete ({steps.length})</span></span>
              </label>
            </div>
          </div>
          <div className="replay-controls" role="group" aria-label="Replay controls">
              <button type="button" className="replay-play" onClick={togglePlayback}>
                {playing ? <><Pause size={18}/>Pause</> : <><Play size={18}/>Play</>}
              </button>
              <button type="button" className="outline" onClick={() => {
                stepFraction.current = 0;
                setStepPos(0);
                setRestartCount(count => count + 1);
                setPlaying(true);
              }}>
                <RotateCcw size={17}/>Restart
              </button>
              <button type="button" className="outline" disabled={clampedStep <= 0} onClick={() => seek(clampedStep - 1)}>
                <ChevronLeft size={16} />Previous
              </button>
              <button type="button" className="outline" disabled={clampedStep >= steps.length} onClick={() => seek(clampedStep + 1)}>
                Next<ChevronRight size={16} />
              </button>
              <span className="replay-rate">2 steps per second</span>
          </div>

          <p className="caption">
            {latestEdge
              ? <>Current join: <strong>{`F${latestEdge[0]} → F${latestEdge[1]}`}</strong> ({W[latestEdge[0]][latestEdge[1]]} B overlap)</>
              : "Initial state before any fragment joins."}
          </p>

          <div ref={chainsView} className="scroll replay-chains" style={{ "--replay-rows": isGreedy ? numFragments : 2 }}
            role="region" aria-label="Step-by-step chains" tabIndex={0}>
            {isGreedy ? (
              greedyChains.map((chain, idx) => (
                <div className="strip" key={chain[0]}>
                  <strong>{`Chain ${idx + 1}`}</strong>
                  {chain.map((fid) => (
                    <span
                      key={fid}
                      data-fragment={fid}
                      className={latestEdge && (fid === latestEdge[0] || fid === latestEdge[1]) ? "wrong" : ""}
                      style={{ "--shade": "18%" }}
                    >
                      {`F${fid}`}
                    </span>
                  ))}
                </div>
              ))
            ) : (
              <>
                <div className="strip">
                  <strong>Built path</strong>
                  {builtPrefix.map((fid) => (
                    <span
                      key={fid}
                      data-fragment={fid}
                      className={latestEdge && (fid === latestEdge[0] || fid === latestEdge[1]) ? "wrong" : ""}
                      style={{ "--shade": "22%" }}
                    >
                      {`F${fid}`}
                    </span>
                  ))}
                </div>
                {remaining.length > 0 && (
                  <div className="strip">
                    <strong>Remaining</strong>
                    {remaining.map((fid) => (
                      <span key={fid} data-fragment={fid} style={{ "--shade": "4%", opacity: 0.65 }}>{`F${fid}`}</span>
                    ))}
                  </div>
                )}
              </>
            )}
          </div>
        </>
      )}
    </section>
  );
}

function SideBySideComparison({ run, rows }) {
  const [algoA, setAlgoA] = useState(rows[0]?.algorithm || "");
  const [algoB, setAlgoB] = useState(rows[1]?.algorithm || rows[0]?.algorithm || "");

  if (rows.length < 2) return null;

  const resA = rows.find((r) => r.algorithm === algoA) || rows[0];
  const resB = rows.find((r) => r.algorithm === algoB) || rows[1];
  const trueOrder = run.true_order;

  const renderPanel = (title, res, value, setter) => {
    const wrongCount = trueOrder
      ? res.order.filter((fid, pos) => fid !== trueOrder[pos]).length
      : 0;
    return (
      <div>
        <div className="row strip-head">
          <h3>{title}</h3>
          <span className="select">
            <select aria-label={`${title} selector`} value={value} onChange={(e) => setter(e.target.value)}>
              {rows.map((r) => <option key={r.algorithm}>{r.algorithm}</option>)}
            </select>
            <ChevronDown size={18} />
          </span>
        </div>
        <div className="scroll" tabIndex={0}>
          <div className="strip">
            {res.order.map((fid, pos) => {
              const isWrong = trueOrder && fid !== trueOrder[pos];
              return (
                <span
                  key={`${pos}-${fid}`}
                  className={isWrong ? "wrong" : ""}
                  style={{ "--shade": isWrong ? "0%" : "24%" }}
                  title={`Position ${pos + 1}: Fragment F${fid}`}
                >
                  {`F${fid}`}
                </span>
              );
            })}
          </div>
        </div>
        <p className="caption">
          {trueOrder
            ? `Incorrect positions: ${wrongCount} of ${res.order.length} · Overlap: ${res.total_overlap} B`
            : `Overlap: ${res.total_overlap} B`}
        </p>
      </div>
    );
  };

  return (
    <section className="block">
      <span className="perch" data-perch="compare" />
      <h2><Columns2 />Side-by-side comparison</h2>
      <p className="caption">Compare two reconstructions position by position. Highlighted orange tiles differ from the original fragment position.</p>
      <div className="chart-grid">
        {renderPanel("Reconstruction A", resA, resA.algorithm, setAlgoA)}
        {renderPanel("Reconstruction B", resB, resB.algorithm, setAlgoB)}
      </div>
    </section>
  );
}

export default function ReconstructionExplorer({ run, rows }) {
  if (!rows?.length) return null;
  return (
    <>
      <DirectedOverlapGraph W={run.W} rows={rows} />
      <StepReplay W={run.W} rows={rows} numFragments={run.num_fragments} />
      <SideBySideComparison run={run} rows={rows} />
    </>
  );
}
