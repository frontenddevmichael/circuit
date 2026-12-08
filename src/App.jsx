import React, { useCallback, useEffect, useState } from "react";
import { initPython } from "./py.js";
import Chart from "./Chart.jsx";
import Schematic from "./Schematic.jsx";

const defaults = (spec) => Object.fromEntries(spec.inputs.map((i) => [i.key, i.default]));
const show = (x) => String(+Number(x).toFixed(3));

const Icon = ({ d, size = 18 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
);
const ICONS = {
  sun: "M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4L7 17M17 7l1.4-1.4M12 8a4 4 0 100 8 4 4 0 000-8z",
  moon: "M20 14.5A8 8 0 019.5 4 8 8 0 1020 14.5z",
  screen: "M3 5h18v11H3zM8 20h8M12 16v4",
  full: "M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5",
  reset: "M4 12a8 8 0 108-8H7M7 4L4 7l3 3",
  link: "M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1",
  left: "M15 5l-7 7 7 7",
  right: "M9 5l7 7-7 7",
};

function NumBox({ i, value, onCommit }) {
  const [draft, setDraft] = useState(null);
  return (
    <input className="num" type="number" step={i.step} min={i.min} max={i.max} aria-label={i.label}
      value={draft ?? show(value)}
      onFocus={() => setDraft(show(value))}
      onChange={(e) => { setDraft(e.target.value); const n = parseFloat(e.target.value); if (Number.isFinite(n)) onCommit(Math.min(i.max, Math.max(i.min, n))); }}
      onBlur={() => setDraft(null)} />
  );
}

function Slider({ i, value, lim, follow, onChange }) {
  const [lo, hi] = lim ?? [i.min, i.max];
  const pct = (x) => Math.min(100, Math.max(0, ((x - i.min) / (i.max - i.min)) * 100));
  return (
    <div className={"ctl" + (follow ? " follow" : "") + (i.linked ? " linked" : "")}>
      <div className="ctl-top">
        <label htmlFor={"s-" + i.key}>{i.label}{i.linked && <span className="chain" title="Linked: moves with the others"><Icon d={ICONS.link} size={13} /></span>}</label>
        <span className="read"><NumBox i={i} value={value} onCommit={onChange} /><span className="unit">{i.unit}</span></span>
      </div>
      <div className="track">
        <span className="lock" style={{ left: 0, width: pct(lo) + "%" }} />
        <span className="lock" style={{ right: 0, width: 100 - pct(hi) + "%" }} />
        <span className="fill" style={{ width: pct(value) + "%" }} />
        <span className="thumb" style={{ left: pct(value) + "%" }} />
        <input id={"s-" + i.key} type="range" min={i.min} max={i.max} step={i.step} value={value}
          onChange={(e) => onChange(Math.min(hi, Math.max(lo, +e.target.value)))}
          onPointerUp={(e) => e.currentTarget.blur()} />
      </div>
    </div>
  );
}

export default function App() {
  const [py, setPy] = useState(null);
  const [err, setErr] = useState(null);
  const [pos, setPos] = useState({ idx: 0, line: 0 });
  const [state, setState] = useState(null);
  const [active, setActive] = useState(null);
  const [present, setPresent] = useState(false);
  const [tab, setTab] = useState("key");
  const [theme, setTheme] = useState(() => { try { return localStorage.getItem("cl-theme") || "light"; } catch { return "light"; } });

  useEffect(() => { initPython().then(setPy).catch((e) => setErr(String(e))); }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem("cl-theme", theme); } catch { /* storage unavailable */ }
  }, [theme]);

  const spec = py?.specs[pos.idx];
  useEffect(() => {
    if (!py) return;
    const s = py.specs[pos.idx];
    setState({ id: s.id, ...py.step(s.id, defaults(s), "") });
    setActive(null);
  }, [py, pos.idx]);

  const move = (key, value) => { setState({ id: spec.id, ...py.step(spec.id, { ...state.params, [key]: value }, key) }); setActive(key); };
  const reset = () => { setState({ id: spec.id, ...py.step(spec.id, defaults(spec), "") }); setActive("reset"); };

  const go = useCallback((d) => {
    if (!py) return;
    setPos((p) => {
      const n = py.specs[p.idx].say.length;
      if (p.line + d >= n) return p.idx < py.specs.length - 1 ? { idx: p.idx + 1, line: 0 } : p;
      if (p.line + d < 0) return p.idx > 0 ? { idx: p.idx - 1, line: py.specs[p.idx - 1].say.length - 1 } : p;
      return { ...p, line: p.line + d };
    });
  }, [py]);
  const jump = useCallback((d) => py && setPos((p) => (p.idx + d >= 0 && p.idx + d < py.specs.length ? { idx: p.idx + d, line: 0 } : p)), [py]);
  const fullscreen = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.());

  useEffect(() => {
    const k = (e) => {
      const t = e.target;
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      // typing in a number box or moving a focused slider keeps its keys; a toggle only keeps Space
      if (t.tagName === "INPUT" && (t.type !== "checkbox" || e.key === " ")) return;
      if (e.key === " " && t.tagName === "BUTTON") t.blur();
      const key = e.key.toLowerCase();
      if (e.key === "ArrowRight" || e.key === " ") { e.preventDefault(); go(1); }
      else if (e.key === "ArrowLeft") go(-1);
      else if (e.key === "ArrowDown" || e.key === "PageDown") jump(1);
      else if (e.key === "ArrowUp" || e.key === "PageUp") jump(-1);
      else if (key === "p") setPresent((x) => !x);
      else if (key === "t") setTheme((t) => (t === "light" ? "dark" : "light"));
      else if (key === "f") fullscreen();
      else if (/^[1-9]$/.test(key)) setPos({ idx: +key - 1, line: 0 });
    };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [go, jump]);

  if (err) return <main className="boot"><p>Could not start Python: {err}</p></main>;
  if (!py) return <main className="boot"><div><h1>Circuit Lab</h1><span className="bar" /><p>Starting Python in your browser</p></div></main>;

  const ready = state && state.id === spec.id;
  const res = ready ? state.result : null;
  const lines = spec.say, cur = lines[pos.line];
  const nextLine = lines[pos.line + 1] ?? (py.specs[pos.idx + 1] ? `Next circuit: ${py.specs[pos.idx + 1].title}` : "End of the talk.");

  return (
    <div className={"app" + (present ? " present" : "")}>
      <header className="top">
        <div className="brand"><span className="mark">Circuit Lab</span><span className="src">TI SLAA067</span></div>
        <nav className="index" aria-label="Circuits">
          {py.specs.map((s, i) => (
            <button key={s.id} className={i === pos.idx ? "on" : ""} onClick={() => setPos({ idx: i, line: 0 })} aria-label={s.title} aria-current={i === pos.idx ? "true" : undefined} title={s.title}>{i + 1}</button>
          ))}
        </nav>
        <div className="tools">
          <button onClick={() => setTheme(theme === "light" ? "dark" : "light")} aria-label="Switch light and dark (T)" title="Light or dark (T)"><Icon d={theme === "light" ? ICONS.moon : ICONS.sun} /></button>
          <button onClick={fullscreen} aria-label="Full screen (F)" title="Full screen (F)"><Icon d={ICONS.full} /></button>
          <button className={"pill" + (present ? " on" : "")} onClick={() => setPresent(!present)} title="Presenter mode (P)"><Icon d={ICONS.screen} /><span className="lbl">{present ? "Exit presenter" : "Presenter"}</span></button>
        </div>
      </header>

      <main className="stage">
        <section className="left">
          <div className="head">
            <h2 key={spec.id}>{spec.title}</h2>
            <p className="idea">{spec.idea}</p>
          </div>
          {res?.warnings.map((w) => <p key={w} className="warn" role="alert">{w}</p>)}
          {res && (
            <div className={"canvas n" + res.charts.length}>
              <Schematic id={spec.id} params={state.params} res={res} />
              {res.charts.map((c) => <Chart key={spec.id + c.title} c={c} />)}
            </div>
          )}
        </section>

        <aside className="side">
          <section className="panel">
            <div className="ph"><h3>Controls</h3><button className="mini" onClick={reset} title="Back to the report's values"><Icon d={ICONS.reset} size={15} />Reset</button></div>
            <p className="links">{spec.links}</p>
            {ready && spec.inputs.map((i) => i.type === "toggle" ? (
              <label key={i.key} className="toggle"><input type="checkbox" checked={!!state.params[i.key]} onChange={(e) => move(i.key, e.target.checked)} /><span className="sw" />{i.label}</label>
            ) : (
              <Slider key={i.key} i={i} value={state.params[i.key]} lim={state.limits[i.key]} follow={active !== null && active !== i.key} onChange={(v) => move(i.key, v)} />
            ))}
          </section>

          <section className="panel results">
            <h3>Results</h3>
            <dl className="vals">
              {res?.values.map((v) => (
                <div key={v.label}><dt>{v.label}</dt><dd>{typeof v.value === "number" ? +v.value.toPrecision(4) : v.value}<small>{v.unit}</small></dd></div>
              ))}
            </dl>
            <p className="words"><b>In words.</b> {spec.words}</p>
          </section>

          <section className="panel tabs">
            <div className="tabbar" role="tablist">
              <button role="tab" aria-selected={tab === "key"} onClick={() => setTab("key")}>Key</button>
              <button role="tab" aria-selected={tab === "work"} onClick={() => setTab("work")}>Working</button>
            </div>
            {tab === "key" ? (
              <dl className="sym">{spec.symbols.map(([s, m]) => (<div key={s}><dt>{s}</dt><dd>{m}</dd></div>))}</dl>
            ) : (
              <ol className="steps">{res?.steps.map((s, i) => <li key={i}>{s}</li>)}</ol>
            )}
          </section>
        </aside>
      </main>

      <footer className="say" aria-live="polite">
        <div className="say-meta">
          <span className="say-tag">notes</span>
          <span className="pips" aria-label={`Line ${pos.line + 1} of ${lines.length}`}>{lines.map((_, k) => <i key={k} className={k < pos.line ? "done" : k === pos.line ? "now" : ""} />)}</span>
          <span className="say-count">{pos.line + 1} of {lines.length}</span>
        </div>
        <p className="say-now" key={pos.idx + "-" + pos.line}>{cur}</p>
        <p className="say-next"><span>Next</span>{nextLine}</p>
        <div className="say-ctl">
          <button onClick={() => go(-1)} aria-label="Previous line (left arrow)"><Icon d={ICONS.left} size={22} /></button>
          <button className="go" onClick={() => go(1)} aria-label="Next line (right arrow)"><Icon d={ICONS.right} size={22} /></button>
        </div>
      </footer>
    </div>
  );
}
