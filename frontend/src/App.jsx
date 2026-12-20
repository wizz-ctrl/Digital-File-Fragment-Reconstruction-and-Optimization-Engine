import React, { useEffect, useRef, useState } from "react";
import { ArrowDown, ArrowUp, BookOpen, Menu, Moon, Plus, Sun, X } from "lucide-react";
import Landscape, { Grassland } from "./components/Landscape";
import DinoMascot3D from "./components/DinoMascot3D";
import Workspace from "./components/Workspace";
import { Results, Benchmarks } from "./components/Charts";
import { parseInitialData } from "./initialData";
import "@fontsource-variable/dm-sans";
import "@fontsource-variable/outfit";

function Header({ theme, setTheme, hasResults }) {
  const guide = useRef(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState("workspace");
  useEffect(() => {
    function track() {
      const passed = id => document.getElementById(id)?.getBoundingClientRect().top <= innerHeight * .38;
      const bottom = window.scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
      setActive(passed("benchmarks") || bottom ? "benchmarks" : passed("results") ? "results" : "workspace");
    }
    track();
    window.addEventListener("scroll", track, { passive: true });
    return () => window.removeEventListener("scroll", track);
  }, [hasResults]);
  const links = [["workspace","Workspace"], ...(hasResults ? [["results","Results"]] : []), ["benchmarks","Benchmarks"]];
  const dark = theme === "dark";
  return <header onKeyDown={e => { if (e.key === "Escape") setOpen(false); }}>
    <nav aria-label="Main">
      <a href="#top" className="brand" onClick={() => setOpen(false)}>
        <img src="/mark.svg" alt="" width="39" height="42"/>File Forge
      </a>
      <div className={`links ${open ? "open" : ""}`} id="site-links" onClick={() => setOpen(false)}>
        {links.map(([id,label]) => <a href={"#"+id} key={id} aria-current={active === id ? "location" : undefined}>{label}</a>)}
        <button onClick={() => guide.current.showModal()}>How it works</button>
      </div>
      <div className="actions">
        <button className="theme" role="switch" aria-checked={dark} aria-label="Dark mode" onClick={() => setTheme(dark ? "light" : "dark")}>
          <span><Sun size={18}/></span><span><Moon size={17}/></span>
        </button>
        <button className="menu" aria-label="Navigation menu" aria-expanded={open} aria-controls="site-links" onClick={() => setOpen(!open)}>
          {open ? <X/> : <Menu/>}
        </button>
      </div>
    </nav>
    <dialog ref={guide} aria-labelledby="guide-title" onClick={e => { if (e.target === guide.current) guide.current.close(); }}>
      <div className="guide">
        <div className="row"><h2 id="guide-title"><BookOpen/>How it works</h2><button aria-label="Close guide" onClick={() => guide.current.close()}><X/></button></div>
        <h3>Choose a source</h3>
        <p>Upload a file, pick a sample, or generate a synthetic set of fragments. Uploaded files go to the reconstruction server for processing.</p>
        <h3>Split and shuffle</h3>
        <p>Each piece repeats the last few bytes of the previous one. The seed controls the shuffle. Use the same settings to repeat a run.</p>
        <h3>Compare the results</h3>
        <p>Choose algorithms and select <strong>Forge file</strong>. Each algorithm tries to join the pieces by maximizing the overlap between neighbors. Check the order, compare speed and accuracy, and download the reconstructed files.</p>
      </div>
    </dialog>
  </header>;
}

const faqs = [
  ["What files can I use?", "Try a text file, image, PDF, or other binary file. You can also choose a sample or generate synthetic fragments without uploading anything."],
  ["Why are some algorithms locked?", "Brute Force supports up to 10 fragments. Dynamic Programming and Branch and Bound support up to 18. Reduce the fragment count to unlock them, or use Greedy and Graph-Based for larger runs."],
  ["How do I repeat a run?", "Keep the source, fragment count, overlap, and random seed the same. For a synthetic run, keep the noise setting the same too. Runtime and memory use can still vary."],
  ["What does accuracy measure?", "Accuracy is the percentage of fragments in their original positions. Two arrangements can share the same number of overlapping bytes but place the fragments in different positions."],
];

function Footer() {
  return <footer>
    <div className="footer-inner">
      <section className="faq" aria-labelledby="faq-heading">
        <div>
          <h2 id="faq-heading">FAQs</h2>
          <a href="#top">Back to top <ArrowUp size={18}/></a>
        </div>
        <div>{faqs.map(([question,answer]) =>
          <details key={question}>
            <summary>{question}<Plus aria-hidden="true"/></summary>
            <p>{answer}</p>
          </details>
        )}</div>
      </section>
      <div className="credits">
        <span>© {new Date().getFullYear()} File Forge. All rights reserved.</span>
        <span>Developed by <strong>Taimoor</strong>, <strong>Meerab</strong>, and <strong>Adeenah</strong> with ❤️ for 🌍</span>
      </div>
    </div>
  </footer>;
}

export default function App() {
  const [theme, setTheme] = useState(() => localStorage.getItem("fileforge_theme") === "dark" ? "dark" : "light");
  const [data, setData] = useState(null);
  const [offline, setOffline] = useState(false);
  const [retry, setRetry] = useState(0);
  const [run, setRun] = useState(null);
  const [reaction, setReaction] = useState(null);
  function reactToRun(kind) {
    setReaction({ kind });
  }
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("fileforge_theme", theme);
  }, [theme]);

  useEffect(() => {
    const controller = new AbortController();
    setOffline(false);
    fetch("/api/init", { signal: controller.signal }).then(r => {
      if (!r.ok) throw new Error();
      return r.text();
    }).then(parseInitialData).then(setData).catch(() => {
      if (!controller.signal.aborted) {
        setOffline(true);
        reactToRun("angry");
      }
    });
    return () => controller.abort();
  }, [retry]);

  useEffect(() => {
    if (!run) return;
    const el = document.getElementById("results");
    el.focus({preventScroll:true});
    el.scrollIntoView({block:"start"});
  }, [run]);

  return <>
    <Grassland/>
    <a className="skip" href="#workspace">Skip to workspace</a>
    <Header theme={theme} setTheme={setTheme} hasResults={!!run}/>
    <main id="top">
      <section className="hero">
        <Landscape/>
        <div className="intro">
          <h1>File Forge</h1>
          <p>Shred any file into shuffled overlapping fragments, then watch five reconstruction algorithms race to put it back together—comparing their speed, memory, and accuracy.</p>
          <a className="start" href="#workspace">Start <ArrowDown aria-hidden="true"/></a>
        </div>
      </section>
      <div className="container">
        {offline && <div role="alert" className="notice">Couldn’t connect to the reconstruction server. <button className="link" onClick={() => setRetry(retry+1)}>Retry connection</button></div>}
        <Workspace data={data} onRun={setRun} offline={offline} onReaction={reactToRun}/>
        {run && <Results key={run.id} run={run}/>}
        <Benchmarks benchmarks={data?.benchmarks} offline={offline}/>
      </div>
    </main>
    <Footer/>
    <DinoMascot3D reaction={reaction}/>
  </>;
}
