import React, { useState } from "react";
import ReconstructionExplorer from "./ReconstructionExplorer";
import {ChartColumn, ChartNoAxesCombined, Check, ChevronDown, Download, Grid3x3, Layers, TableProperties} from "lucide-react";

const palette = {
  "Brute Force": "var(--series1)", "Greedy":"var(--series2)", "Dynamic Programming":"var(--series3)",
  "Graph-Based":"var(--series4)", "Branch and Bound":"var(--series5)"
};
const time = s => s < .001 ? (s*1e6).toFixed(0)+" µs" : s < 1 ? +(s*1000).toFixed(2)+" ms" : +s.toFixed(3)+" s";
const pct = n => n == null ? "—" : +(100*n).toFixed(1)+"%";

function save(blob, name) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href), 1000);
}
function exportCSV(rows) {
  const cols = ["algorithm","time_sec","peak_memory_kb","total_overlap","nodes_explored","accuracy","exact_match","skipped","skip_reason"];
  const lines = rows.map(r=>cols.map(key=>'"'+String(r[key] ?? "").replaceAll('"','""')+'"').join(","));
  save(new Blob([[cols.join(","),...lines].join("\r\n")],{type:"text/csv"}),"fileforge_run.csv");
}
function download(row) {
  const bytes = Uint8Array.from(atob(row.download_b64), c=>c.charCodeAt(0));
  save(new Blob([bytes], {type:"application/octet-stream"}),"fileforge_"+row.base_name.toLowerCase().replaceAll(" ","_")+".bin");
}

function Strips({run, rows}) {
  const [algorithm,setAlgorithm] = useState(rows[0].algorithm);
  const chosen = rows.find(r=>r.algorithm===algorithm);
  const order = run.true_order;
  const sequence = [["Original",order],["Shuffled",order.map((_,i)=>i)],["Reconstructed",chosen.order]];
  return <>
    <div className="row strip-head"><h3>Fragment order</h3>
      <span className="select"><select aria-label="Reconstruction algorithm" value={algorithm} onChange={e=>setAlgorithm(e.target.value)}>
        {rows.map(r=><option key={r.algorithm}>{r.algorithm}</option>)}
      </select><ChevronDown size={18}/></span>
    </div>
    <div className="scroll" role="region" aria-label="Fragment order comparison" tabIndex={0}>
      {sequence.map(([label,items],i)=>
        <div className="strip" key={label}>
          <strong>{label}</strong>
          {items.map((id,j)=><span key={id} className={i===2 && order[j]!==id ? "wrong":""}
            style={{"--shade":(12+order.indexOf(id)*32/(order.length-1))+"%"}}>F{id}</span>)}
        </div>
      )}
    </div>
    <p className="caption">{chosen.exact_match ? "Every fragment is in its original position." : pct(chosen.accuracy)+" in the correct position. Orange marks misplaced fragments."}</p>
  </>;
}

function BarChart({rows, label, note, field, format}) {
  const max = field==="accuracy" ? 1 : Math.max(...rows.map(r=>r[field]),1e-10);
  return <div className="bar-chart">
    <h3>{label}</h3><p className="caption">{note}</p>
    {rows.map(r=><div key={r.algorithm} className="bar">
      <span>{r.algorithm}</span><b>{format(r[field])}</b>
      <div><i style={{width:(100*r[field]/max)+"%",background:palette[r.base_name]}}/></div>
    </div>)}
  </div>;
}

function Metrics({rows}) {
  return <section className="block">
    <span className="perch" data-perch="metrics"/>
    <div className="row"><h2><TableProperties/>Algorithm results</h2><button className="outline" onClick={()=>exportCSV(rows)}><Download size={17}/>Export CSV</button></div>
    <div className="scroll" role="region" aria-label="Solver metrics and downloads" tabIndex={0}>
      <table className="metrics">
        <thead><tr>{["Algorithm","Runtime","Peak memory","Overlap","Nodes","Accuracy","Order","File"].map(col=><th scope="col" key={col}>{col}</th>)}</tr></thead>
        <tbody>{rows.map(r=><tr key={r.algorithm}>
          <th scope="row"><span className="dot" style={{background:palette[r.base_name]}}/>{r.algorithm}</th>
          {r.skipped ? <td colSpan={7}>Skipped · {r.skip_reason}</td> : <>
            <td>{time(r.time_sec)}</td><td>{+r.peak_memory_kb.toFixed(2)} KB</td><td>{r.total_overlap} B</td><td>{r.nodes_explored.toLocaleString()}</td>
            <td><strong>{pct(r.accuracy)}</strong></td>
            <td><span className={r.exact_match ? "exact" : "partial"}>{r.exact_match ? <><Check size={14}/>Exact</> : "Partial"}</span></td>
            <td><button aria-label={"Download "+r.algorithm+" reconstruction"} onClick={()=>download(r)}><Download size={19}/></button></td>
          </>}
        </tr>)}</tbody>
      </table>
    </div>
  </section>;
}

function Matrix({W}) {
  const max = Math.max(...W.flat());
  return <section className="block">
    <span className="perch" data-perch="matrix"/>
    <h2><Grid3x3/>Overlap matrix</h2>
    <p className="caption">Read across a row to see how many bytes at the end of one fragment match the start of another.</p>
    <div className="scale">0 B<i/>{max} B</div>
    <div className="scroll matrix-scroll" role="region" tabIndex={0} aria-label="Overlap in bytes by source row and target column">
      <table className="matrix">
        <thead><tr><th scope="col">From ↓ · To →</th>{W.map((_,i)=><th key={i} scope="col">F{i}</th>)}</tr></thead>
        <tbody>{W.map((row,i)=><tr key={i}>
          <th scope="row">F{i}</th>
          {row.map((v,j)=><td key={j} className={i===j ? "diagonal" : v ? "match" : ""}
            style={v ? {"--strength":(35+65*v/max)+"%"} : undefined}>{i===j ? "—" : v}</td>)}
        </tr>)}</tbody>
      </table>
    </div>
  </section>;
}

export function Results({run}) {
  const valid = run.results.filter(r=>!r.skipped && r.order);
  const stats = [["Fragments",run.num_fragments],["Fragment bytes",run.total_bytes.toLocaleString()+" B"],["Best overlap",Math.max(...valid.map(r=>r.total_overlap))+" B"],["Best accuracy",pct(Math.max(...valid.map(r=>r.accuracy)))]];
  return <div id="results" tabIndex={-1}>
    <section className="block">
      <span className="perch" data-perch="results"/>
      <h2><Layers/>Reconstruction results</h2>
      <p className="caption"><strong>{run.source_label}</strong> · {run.settings}</p>
      <dl>{stats.map(([label,value])=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
      <Strips run={run} rows={valid}/>
    </section>
    <ReconstructionExplorer run={run} rows={valid}/>
    <section className="block">
      <span className="perch" data-perch="charts"/>
      <h2><ChartColumn/>Performance comparison</h2>
      <div className="chart-grid">
        <BarChart rows={valid} label="Runtime" note="Shorter is faster" field="time_sec" format={time}/>
        <BarChart rows={valid} label="Total overlap" note="Bytes shared by neighboring fragments" field="total_overlap" format={v=>v+" B"}/>
      </div>
      <div className="chart-grid">
        <span className="perch" data-perch="memory"/>
        <BarChart rows={valid} label="Peak memory" note="Maximum traced Python heap usage" field="peak_memory_kb" format={v=>+v.toFixed(2)+" KB"}/>
        <BarChart rows={valid} label="Position accuracy" note="Share of fragments in the correct position" field="accuracy" format={pct}/>
      </div>
    </section>
    <Metrics rows={run.results}/>
    <details className="metric-guide">
      <summary>How to read the results</summary>
      <p>Runtime measures how long the algorithm took. Peak memory is the most Python memory it used at once. Each algorithm counts the search nodes it visits in its own way.</p>
      <p>Overlap adds up the bytes shared by consecutive fragments. Accuracy measures how many fragments returned to the right position. Exact means the entire order matches the original.</p>
    </details>
    <Matrix W={run.W}/>
  </div>;
}

function Lines({rows}) {
  const names = [...new Set(rows.map(r=>r.algorithm))];
  const counts = [...new Set(rows.map(r=>r.num_fragments))].sort((a,b)=>a-b);
  const [hidden,setHidden] = useState([]);
  const series = names.map(name=>counts.map(n=>{
    const hits = rows.filter(r=>r.algorithm===name && r.num_fragments===n);
    return hits.length ? hits.reduce((s,r)=>s+r.time_sec,0)/hits.length : null;
  }));
  const values = series.flat().filter(Boolean);
  const low = Math.floor(Math.log10(Math.min(...values)));
  const high = Math.max(low+1,Math.ceil(Math.log10(Math.max(...values))));
  const x = n=>counts.length===1 ? 470 : 86+804*(n-counts[0])/(counts.at(-1)-counts[0]);
  const y = log=>252-220*(log-low)/(high-low);
  return <>
    <div className="legend">
      {names.map(name=><button key={name} aria-pressed={!hidden.includes(name)} onClick={()=>setHidden(hidden.includes(name) ? hidden.filter(s=>s!==name) : [...hidden,name])}>
        <span className="dot" style={{background:palette[name]}}/>{name}
      </button>)}
    </div>
    <div className="scroll" tabIndex={0} role="region" aria-label="Benchmark graph">
      <svg viewBox="0 0 920 314" className="line-chart" role="img" aria-label="Mean runtime on a logarithmic scale by fragment count. Values in the table below.">
        {Array.from({length:high-low+1},(_,i)=><g key={i} transform={`translate(0 ${y(low+i)})`}>
          <line x1={86} x2={890} stroke="var(--line)"/><text x={70} y={5} textAnchor="end">{time(10**(low+i))}</text>
        </g>)}
        {counts.map(n=><text key={n} textAnchor="middle" x={x(n)} y="278">{n}</text>)}
        <text x="480" y="307" textAnchor="middle">Fragments</text>
        {names.map((name,i)=>{
          if (hidden.includes(name)) return null;
          const points = series[i].map((v,j)=>v && [x(counts[j]),y(Math.log10(v))]).filter(Boolean);
          return <g key={name} stroke={palette[name]} strokeWidth="3.5">
            <polyline points={points.map(p=>p.join(",")).join(" ")} fill="none" strokeDasharray={["","10 5","4 4","16 4 3 4",""][i]}/>
            {points.map(([px,py])=><circle key={px} cx={px} cy={py} r="5" fill="var(--paper)"/>)}
          </g>;
        })}
      </svg>
    </div>
    <details><summary>View benchmark values</summary>
      <div className="scroll"><table className="metrics">
        <thead><tr><th scope="col">Mean runtime</th>{counts.map(n=><th scope="col" key={n}>{n} fragments</th>)}</tr></thead>
        <tbody>{names.map((name,i)=><tr key={name}><th scope="row">{name}</th>{series[i].map((v,j)=><td key={j}>{v ? time(v) : "—"}</td>)}</tr>)}</tbody>
      </table></div>
    </details>
  </>;
}

export function Benchmarks({benchmarks,offline}) {
  const rows = benchmarks?.rows.filter(r=>!r.skipped && !r.timeout && r.time_sec>0 && r.num_fragments && (!r.experiment || r.experiment==="fragment_count"));
  return <section className="block" id="benchmarks">
    <span className="perch" data-perch="benchmarks"/>
    <h2><ChartNoAxesCombined/>Benchmarks</h2>
    <p className="caption">Mean runtime by fragment count on a logarithmic scale. {benchmarks?.is_demo ? "Demo data." : "Based on saved benchmark runs."}</p>
    {rows?.length ? <Lines rows={rows}/> : <p>{offline || rows ? "No benchmarks available." : "Loading benchmarks…"}</p>}
  </section>;
}
