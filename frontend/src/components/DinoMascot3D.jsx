import React, {useEffect, useRef} from "react";
import {poseAt} from "./reactions";

function StillDino() {
  return <svg viewBox="0 0 200 200" aria-hidden="true">
    <defs>
      <linearGradient id="skin" x2=".45" y2="1"><stop stopColor="#92d879"/><stop offset="1" stopColor="#31935e"/></linearGradient>
      <radialGradient id="light" cx=".7" cy=".25" r=".8"><stop stopColor="#a7e581"/><stop offset="1" stopColor="#3b9e64"/></radialGradient>
    </defs>
    <path fill="#f97935" d="M23 150Q16 122 45 134Q37 109 57 111Q47 90 66 88Q32 61 62 53Q43 22 80 33Q83 1 103 25Q125 1 130 34L81 145Z"/>
    <path fill="url(#skin)" d="M120 84Q162 132 132 169L144 186Q120 200 105 185L77 175Q19 176 3 117Q47 150 67 89Z"/>
    <ellipse cx="111" cy="138" rx="27" ry="36" fill="#ffe7a9"/>
    <path fill="#308858" d="M60 136Q84 116 94 143L94 170Q122 190 94 193H70Q55 193 60 136"/>
    <path fill="#ffe8b7" d="M89 193Q91 179 98 192M99 192Q101 178 106 190"/>
    <path fill="#ffe7a9" d="M78 80H186Q191 126 109 116Z"/>
    <path className="mouth" fill="#143327" d="M111 85H187Q180 116 111 96Z"/>
    <path fill="#fff9e9" d="M131 95L137 106L143 95M161 95L166 105L172 93"/>
    <path fill="url(#light)" d="M58 71C54 11 137 8 150 54Q195 51 191 82Q190 101 118 94Q72 118 58 71"/>
    <ellipse cx="112" cy="62" rx="8" ry="11" fill="#122e23"/><circle cx="115" cy="58" r="3" fill="#fffbed"/>
    <path className="brow" stroke="#122e23" strokeWidth="5" strokeLinecap="round" d="M99 46L123 57"/>
    <path className="grin" stroke="#122e23" strokeWidth="4" strokeLinecap="round" fill="none" d="M105 85Q119 102 150 98"/>
    <ellipse className="gasp" cx="156" cy="101" rx="16" ry="13" fill="#143327"/>
    <circle cx="170" cy="68" r="3" fill="#143327"/><circle cx="182" cy="68" r="2.5" fill="#143327"/>
    <path d="M90 126Q94 145 110 145" stroke="#398f5b" strokeWidth="16" strokeLinecap="round" fill="none"/>
    <g fill="#298458"><circle cx="87" cy="75" r="4"/><circle cx="94" cy="82" r="2.5"/><circle cx="81" cy="83" r="2"/></g>
  </svg>;
}

export default function DinoMascot3D({reaction}) {
  const host = useRef(null);
  const event = useRef({});
  const wake = useRef(null);
  useEffect(()=>{
    event.current = {kind:reaction?.kind, at:performance.now()};
    wake.current?.();
  },[reaction]);
  useEffect(()=>{
    const el = host.current;
    const shadow = el.querySelector(".shadow");
    const illustration = el.querySelector("svg");
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const born = performance.now();
    let target, current, start, jumpAt, frame, model, lastPaint = -Infinity;
    let disposed = false, dirty = true;
    // Use page coordinates while jumping so the feet stay attached on scroll.
    function update(now) {
      frame = null;
      if(dirty) {
        const anchors = [...document.querySelectorAll("[data-perch]")].map(node=>{
          const rect = node.getBoundingClientRect();
          const hero = node.dataset.perch === "hero";
          return {node,hero,x:rect.left+rect.width/2,y:rect.top+scrollY,w:rect.width,top:rect.top};
        });
        const available = anchors.filter(a=>a.top>90+a.w*.7 && a.top<innerHeight);
        const next = anchors.find(a=>a.hero && a.top>Math.max(165,a.w*.8)) ??
          (available.length ? available : anchors.slice(1)).reduce((best,a)=>
            Math.abs(a.top-innerHeight*.41)<Math.abs(best.top-innerHeight*.41) ? a : best);
        if (target?.node !== next.node) {
          start = current;
          jumpAt = now;
        }
        target = next;
        dirty = false;
      }
      const t = !start || motion.matches ? 1 : Math.min(1,(now-jumpAt)/515);
      const mix = t*t*(3-2*t);
      const air = 4*t*(1-t);
      const lerp = key => t===1 ? target[key] : start[key]+(target[key]-start[key])*mix;
      const compact = innerWidth<=720;
      current = {x:lerp("x"),y:lerp("y"),w:lerp("w")};
      const clock = motion.matches ? 0 : (now-born)/1000;
      const pose = poseAt(clock,event.current.kind,(now-event.current.at)/1000,motion.matches);
      const lift = pose.bounce*(1-air);
      const height = Math.min(90,current.w*.78)*air;
      const y = current.y-scrollY-height;
      const visible = y>0 && y-current.w<innerHeight;
      el.style.visibility = visible ? "visible" : "hidden";
      el.style.transform = `translate3d(${current.x-128}px,${y-256}px,0) scale(${current.w/256})`;
      // On narrow screens only show the takeoff and landing in the reserved space.
      el.style.opacity = compact && t<1 ? Math.max(0,1-air*2.5) : 1;
      shadow.style.opacity = (1-air)*(1-.61*lift);
      shadow.style.transform = `scale(${1-.4*lift})`;
      el.style.setProperty("--hop",`${-24*lift}%`);
      if (!model) {
        illustration.style.setProperty("--grin",pose.smile);
        illustration.style.setProperty("--brow",pose.anger);
        illustration.style.setProperty("--gasp",pose.surprise);
      }
      if (visible && model && (now-lastPaint>40 || t<1 || motion.matches)) {
        model.render(clock,air+lift,pose);
        lastPaint=now;
      }
      if (t<1 || (visible && !motion.matches)) frame = requestAnimationFrame(update);
    }
    function refresh() {
      dirty=true;
      if (!frame) frame=requestAnimationFrame(update);
    }
    const observer = new ResizeObserver(refresh);
    wake.current=refresh;
    observer.observe(document.querySelector("main"));
    window.addEventListener("scroll",refresh,{passive:true});
    window.addEventListener("resize",refresh);
    motion.addEventListener("change",refresh);
    refresh();
    import("./dinosaur").then(({createDinosaur})=>{
      if (disposed) return;
      const canvas = document.createElement("canvas");
      model = createDinosaur(canvas);
      if (!model) return;
      model.render(0,0,poseAt(0,null,0,true));
      el.appendChild(canvas);
      illustration.style.display="none";
      refresh();
    }).catch(()=>{ /* The illustrated fallback also works without WebGL. */ });
    return ()=>{
      disposed=true;
      wake.current=null;
      model?.dispose();
      el.querySelector("canvas")?.remove();
      observer.disconnect();
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll",refresh);
      window.removeEventListener("resize",refresh);
      motion.removeEventListener("change",refresh);
    };
  },[]);
  return <div ref={host} className="mascot" aria-hidden="true"><div className="shadow"/><StillDino/></div>;
}
