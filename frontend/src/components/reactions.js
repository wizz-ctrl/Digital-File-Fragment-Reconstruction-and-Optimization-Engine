export function resultMood(run) {
  const rows = run.results.filter(row => !row.skipped && row.order);
  if (!rows.length) return "angry";
  if (run.num_fragments >= 32 || run.total_bytes >= 1024 ** 2 ||
      rows.some(row => row.total_overlap >= 1024 || row.nodes_explored >= 1_000_000)) {
    return "amazed";
  }
  return rows.every(row => row.accuracy === 0) ? "angry" : "happy";
}

function ease(x) {
  const t = Math.min(1,Math.max(0,x));
  return t*t*(3-2*t);
}

function hop(elapsed, duration) {
  if (elapsed < 0 || elapsed >= duration) return 0;
  const t = elapsed/duration;
  return 4*t*(1-t);
}

// All times in seconds. Leave time for the results to scroll into view.
export function poseAt(t, kind, age, reduced) {
  const idle = t%12;
  const reacting = age < 6 && kind;
  const mood = reacting ? kind : "idle";
  const glance = ease((idle-2)/.8)*ease((6.8-idle)/.8);
  const intensity = reduced ? 1 : ease(age/.5)*ease((6-age)/.75);
  const look = reacting ? intensity : glance;
  const smile = mood==="happy" ? look : mood==="idle" ? glance : 0;
  const surprise = mood==="amazed" ? look : 0;
  const anger = mood==="angry" ? look : 0;
  let bounce = hop(idle-4,.65)*.58;
  if (reacting) {
    bounce = mood==="happy" ? hop(age-1,.62)+.55*hop(age-1.65,.46)
      : mood==="amazed" ? hop(age-1,.78)
      : mood==="angry" ? .33*hop(age-.8,.36)+.33*hop(age-1.25,.36)
      : 0;
  }
  return {look, smile, surprise, anger, bounce:reduced ? 0 : bounce,
    working:mood==="working" ? intensity : 0};
}
