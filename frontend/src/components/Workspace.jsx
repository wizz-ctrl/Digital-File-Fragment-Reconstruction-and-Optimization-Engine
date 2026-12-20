import React, { useState } from "react";
import { ArrowRight, Box, Check, ChevronDown, Dices, FileCheck2, Files, FolderOpen,
  GitFork, Grid2X2, LoaderCircle, LockKeyhole, Network, Route, Shuffle, SlidersHorizontal,
  Upload, X } from "lucide-react";
import { resultMood } from "./reactions";

const modes = [["upload","Upload file",Upload],["sample","Sample files",Files],["synthetic","Synthetic instance",Box]];
const limits = {"Brute Force":10, "Dynamic Programming":18, "Branch and Bound":18};
const symbols = {"Brute Force":Shuffle, "Greedy":Route, "Dynamic Programming":Grid2X2,
  "Graph-Based":Network, "Branch and Bound":GitFork};

function fileSize(n) {
  if (n < 1024) return n+" B";
  return n >= 1048576 ? (n/1048576).toFixed(2)+" MB" : (n/1024).toFixed(1)+" KB";
}

function encode(file) {
  return new Promise((resolve,reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error("Couldn’t read that file. Select it again or choose another file."));
    reader.onload = () => resolve(reader.result.split(",")[1]);
    reader.readAsDataURL(file);
  });
}

function UploadArt() {
  return <svg className="upload-art" viewBox="0 0 100 76" fill="none" aria-hidden="true">
    <ellipse cx="50" cy="68" rx="32" ry="4" fill="var(--line)"/>
    <g strokeLinejoin="round" strokeLinecap="round">
      <path d="M25 18L45 12L60 21L68 53Q69 58 64 59L35 66Q30 67 29 62L20 25Q19 20 25 18Z" fill="var(--sage)" stroke="var(--ink)" strokeWidth="2.4"/>
      <g transform="rotate(8 54 38)" stroke="var(--ink)" strokeWidth="2.5">
        <path d="M40 7H62L76 21V56Q76 62 70 62H40Q34 62 34 56V13Q34 7 40 7Z" fill="var(--paper)"/>
        <path d="M62 7V17Q62 21 66 21H76" fill="var(--sage)"/>
        <path d="M44 30H64M44 38H57"/>
      </g>
      <circle cx="71" cy="53" r="16" fill="var(--accent)" stroke="var(--paper)" strokeWidth="2"/>
      <path d="M71 60V46M65 52L71 46L77 52" stroke="var(--green)" strokeWidth="2.8"/>
      <path d="M9 10V20M4 15H14M88 21V29M84 25H92M13 46V52M10 49H16" stroke="var(--accent)" strokeWidth="2.5"/>
    </g>
  </svg>;
}

function UploadZone({file, pick}) {
  const [drag, setDrag] = useState(false);
  return <div className={`dropzone ${drag ? "drag" : ""}`}
    onDragOver={e => {e.preventDefault(); setDrag(true);}}
    onDragLeave={e => {if (!e.currentTarget.contains(e.relatedTarget)) setDrag(false);}}
    onDrop={e => {e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]);}}>
    <input aria-label="Browse files" type="file" onChange={e => {pick(e.target.files[0]); e.target.value = "";}}/>
    {file ? <>
      <FileCheck2 size={42}/>
      <strong>{file.name}</strong><span>{fileSize(file.size)} · Click to replace</span>
      <button type="button" className="remove" aria-label="Remove file" onClick={() => pick(null)}><X size={19}/></button>
    </> : <>
      <UploadArt/>
      <strong>Drag and drop a file here or <span className="browse">browse files</span></strong>
      <span>Text, images, PDFs, or any binary file</span>
    </>}
  </div>;
}

function Slider({label, min, max, step=1, value, change, unit=""}) {
  return <label className="slider">
    <span>{label}<output>{value}{unit}</output></span>
    <input type="range" min={min} max={max} step={step} value={value}
      aria-label={label} aria-valuetext={value+unit}
      style={{"--fill": ((value-min)/(max-min))*100+"%"}} onChange={e => change(+e.target.value)}/>
    <span className="bounds">{min}{unit}<span>{max}{unit}</span></span>
  </label>;
}

export default function Workspace({data, onRun, offline, onReaction}) {
  const [mode, setMode] = useState("upload");
  const [file, setFile] = useState(null);
  const [sampleName, setSampleName] = useState("");
  const [count, setCount] = useState(8);
  const [overlap, setOverlap] = useState(16);
  const [noise, setNoise] = useState(0);
  const [seed, setSeed] = useState("42");
  const [excluded, setExcluded] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const sample = data?.samples.find(s=>s.name===sampleName) ?? data?.samples[0];
  const synthetic = mode === "synthetic";
  const bytes = synthetic ? null : mode === "upload" ? file?.size : sample?.size_bytes;
  const algorithms = data?.algorithms ?? [];
  const available = algorithms.filter(a => !(limits[a.name] < count));
  const selected = available.map(a=>a.name).filter(name => !excluded.includes(name));
  const tooSmall = bytes != null && bytes < count * overlap - 1;
  const problem = offline ? "Reconnect to the server to run the algorithms."
    : !data ? "Loading algorithms…"
    : mode === "upload" && !file ? "Choose a file, a sample, or a synthetic instance to get started."
    : mode === "sample" && !sample ? "No samples available. Choose a different source."
    : tooSmall ? `These settings need at least ${count*overlap-1} bytes. Reduce the fragment count or overlap, or choose a larger file.`
    : !selected.length ? "Select at least one available algorithm."
    : "";
  async function forge(event) {
    event.preventDefault();
    if (busy || problem) return;
    onReaction("working");
    setBusy(true);
    setError("");
    try {
      const payload = {
        source_mode: mode, num_fragments: count, overlap_size: overlap, seed: +seed,
        selected_algos: selected, noise: synthetic ? noise/100 : 0
      };
      if (mode === "sample") payload.sample_name = sample.name;
      if (mode === "upload") {
        payload.file_name = file.name;
        payload.file_b64 = await encode(file);
      }
      const response = await fetch("/api/run", {method:"POST", headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      const result = await response.json().catch(() => {throw new Error("The server couldn’t process this run. Check the connection and try again.");});
      if (!response.ok) throw new Error(result.error || "Reconstruction failed.");
      if (!result.results?.some(r => !r.skipped && r.order)) {
        const timedOut = result.results?.some(r => r.timeout);
        throw new Error(timedOut ? "The selected algorithms reached the time limit. Try fewer fragments or select a heuristic." :
          "No algorithm completed. Try fewer fragments or another algorithm.");
      }
      onRun({...result, id: Date.now(), settings:payloadSummary(payload)});
      onReaction(resultMood(result));
    } catch (err) {
      onReaction("angry");
      setError(err instanceof TypeError ? "Couldn’t reach the server. Check your connection and try again." : err.message);
    } finally { setBusy(false); }
  }

  function payloadSummary({seed,overlap_size,noise}) {
    return `${overlap_size} B overlap · Seed ${seed}${synthetic ? " · "+Math.round(noise*100)+"% noise" : ""}`;
  }

  return <form id="workspace" onSubmit={forge} onChange={() => setError("")} onInvalid={() => onReaction("angry")}>
    <fieldset disabled={busy}>
      <section aria-labelledby="source-title" className="source">
        <span className="perch" data-perch="source"/>
        <div className="row source-heading">
          <h2 id="source-title"><FolderOpen/>File source</h2>
          <div className="modes" role="group" aria-label="File source">
            {modes.map(([key,label,Icon]) =>
              <button key={key} type="button" aria-pressed={key===mode} onClick={() => {setMode(key);setError("");}}>
                <Icon size={18}/>{label}
              </button>)}
          </div>
        </div>
        <div className="source-content" key={mode}>
          {mode === "upload" && <UploadZone file={file} pick={f => {if (f !== undefined) setFile(f); setError("");}}/>}
          {mode === "sample" && <label className="sample">Choose a sample file
            <span className="select">
              <select value={sample?.name || ""} disabled={!sample} onChange={e=>setSampleName(e.target.value)}>
                {!sample && <option value="">{data || offline ? "Samples unavailable" : "Loading samples…"}</option>}
                {data?.samples.map(s=><option key={s.name} value={s.name}>{s.name} · {fileSize(s.size_bytes)}</option>)}
              </select><ChevronDown size={20}/>
            </span>
          </label>}
          {synthetic && <div className="synthetic">
            <div><h3>Generate test fragments</h3><p>Use the seed to repeat a run. Add noise to introduce false matches between fragments.</p></div>
            <Slider label="Synthetic noise" min={0} max={100} step={5} value={noise} change={setNoise} unit="%"/>
          </div>}
        </div>
      </section>

      <section id="configure" className="block" aria-labelledby="config-title">
        <span className="perch" data-perch="config"/>
        <h2 id="config-title"><SlidersHorizontal/>Configuration</h2>
        <div className="controls">
          <Slider label="Fragments" min={4} max={100} value={count} change={setCount}/>
          <Slider label="Overlap" min={8} max={64} step={4} unit=" B" value={overlap} change={setOverlap}/>
          <label className="seed">Random seed
            <span><input type="number" required min={0} max={999999} value={seed} onChange={e => setSeed(e.target.value)}/>
              <button type="button" aria-label="Generate a random seed" onClick={() => setSeed(String(Math.floor(Math.random()*1000000)))}><Dices size={21}/></button>
            </span>
          </label>
        </div>
        <p className="caption">More fragments make the order harder to recover. Overlap sets how many bytes neighboring pieces share. Reuse the seed to reproduce the shuffle.</p>
        <div className="row algo-title"><h3 id="algo-heading">Algorithms</h3>
          <button type="button" className="link" onClick={() => { setExcluded(selected.length === available.length ? algorithms.map(a=>a.name) : []); setError(""); }}>
            {selected.length === available.length ? "Clear all" : "Select all"}
          </button>
        </div>
        <div className="algorithms" role="group" aria-labelledby="algo-heading">
          {algorithms.map(({name,label})=>{
            const locked = limits[name] < count;
            const Symbol = symbols[name] ?? Box;
            return <label key={name}>
              <input type="checkbox" checked={selected.includes(name)} disabled={locked}
                onChange={e=>setExcluded(e.target.checked ? excluded.filter(n=>n!==name) : [...excluded,name])}/>
              <Symbol className="algo-symbol" aria-hidden="true"/>
              <span className="algo-name">{label}</span>
              {locked ? <small><LockKeyhole size={14}/>Max {limits[name]}<span className="visually-hidden"> fragments</span></small>
                : <span className="check"><Check size={15} strokeWidth={3}/></span>}
            </label>;
          })}
        </div>
        {problem && <p role="status" className="hint">{problem}</p>}
        {error && <p role="alert" className="notice">{error}</p>}
        <div className="forge-action">
          <span className="perch" data-perch="forge"/>
          <button className="primary" disabled={!!problem || busy}>
            {busy ? <><LoaderCircle className="spin" size={20}/>Forging file…</> : <>Forge file<ArrowRight size={20}/></>}
          </button>
        </div>
      </section>
    </fieldset>
  </form>;
}
