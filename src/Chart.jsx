import React from "react";
import { ResponsiveContainer, LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceDot, ReferenceLine } from "recharts";

// The graphs are the only coloured thing on the page. Colours come from CSS variables so they follow the theme.
const COLORS = ["var(--c0)", "var(--c1)", "var(--c2)", "var(--c3)"];
const col = (k, i) => COLORS[(k.color ?? i) % 4];
const fmt = (v) => (typeof v === "number" ? +v.toPrecision(3) : v);

const nice = (lo, hi, n = 5) => {
  if (hi === lo) hi = lo + 1;
  const raw = (hi - lo) / n, p = 10 ** Math.floor(Math.log10(raw)), f = raw / p;
  const s = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p;
  const a = Math.floor(lo / s + 1e-9) * s, b = Math.ceil(hi / s - 1e-9) * s, ticks = [];
  for (let v = a; v <= b + s / 2; v += s) ticks.push(+v.toPrecision(10));
  return { domain: [a, b], ticks };
};
const span = (rows, keys) => {
  let lo = Infinity, hi = -Infinity;
  rows.forEach((r) => keys.forEach((k) => { if (r[k] < lo) lo = r[k]; if (r[k] > hi) hi = r[k]; }));
  return [lo, hi];
};
const decades = (rows) => {
  const xs = rows.map((r) => r.x);
  const lo = Math.floor(Math.log10(Math.min(...xs))), hi = Math.ceil(Math.log10(Math.max(...xs)));
  return Array.from({ length: hi - lo + 1 }, (_, i) => 10 ** (lo + i));
};

const axis = { stroke: "var(--mute)", tick: { fill: "var(--mute)", fontSize: 12 }, tickLine: false, axisLine: { stroke: "var(--line)" } };
const Tip = ({ active, payload, label }) =>
  active && payload?.length ? (
    <div className="tip">
      <b>{fmt(label)}</b>
      {payload.map((p) => (<div key={p.dataKey}><i style={{ background: p.color || p.fill }} />{p.name}<span>{fmt(p.value)}</span></div>))}
    </div>
  ) : null;

export default function Chart({ c }) {
  let yAx = {}, xAx = {};
  if (c.kind !== "bar") {
    let [lo, hi] = span(c.rows, c.keys.map((k) => k.key));
    if (lo >= 0 && lo < hi * 0.5) lo = 0;
    const n = nice(lo, hi); yAx = { domain: n.domain, ticks: n.ticks };
    if (c.xScale !== "log") { const [a, b] = span(c.rows, ["x"]); const m = nice(a, b, 6); xAx = { domain: m.domain, ticks: m.ticks }; }
  }
  const lab = (value, angle) => ({ value, fill: "var(--mute)", fontSize: 12, angle, position: angle ? "insideLeft" : "insideBottom", offset: angle ? 8 : -2 });
  const m = { top: 10, right: 26, left: 0, bottom: 16 };
  const mk = c.marker && (() => { const j = Math.max(0, c.keys.findIndex((k) => k.key === c.marker.key)); return col(c.keys[j], j); })();
  return (
    <figure className="plot">
      <figcaption>
        <span className="cap">{c.title}</span>
        <span className="legend">
          {c.keys.map((k, i) => (<span key={k.key}><svg width="18" height="8"><line x1="0" y1="4" x2="18" y2="4" stroke={col(k, i)} strokeWidth="3" strokeDasharray={k.dash ? "5 3" : undefined} /></svg>{k.label}</span>))}
        </span>
      </figcaption>
      <div className="plot-area">
        <ResponsiveContainer width="100%" height="100%">
          {c.kind === "bar" ? (
            <BarChart data={c.rows} margin={m}>
              <CartesianGrid stroke="var(--line)" strokeDasharray="1 5" vertical={false} />
              <XAxis dataKey="x" {...axis} /><YAxis {...axis} label={lab(c.yLabel, -90)} /><Tooltip content={<Tip />} cursor={{ fill: "var(--soft)" }} />
              {c.keys.map((k, i) => (<Bar key={k.key} dataKey={k.key} name={k.label} stackId={c.stacked ? "s" : undefined} fill={col(k, i)} isAnimationActive={false} maxBarSize={110} />))}
            </BarChart>
          ) : (
            <LineChart data={c.rows} margin={m}>
              <CartesianGrid stroke="var(--line)" strokeDasharray="1 5" />
              {c.xScale === "log" ? (
                <XAxis dataKey="x" type="number" scale="log" ticks={decades(c.rows)} domain={[decades(c.rows)[0], decades(c.rows).at(-1)]} tickFormatter={fmt} {...axis} label={lab(c.xLabel)} />
              ) : (
                <XAxis dataKey="x" type="number" {...xAx} tickFormatter={fmt} {...axis} label={lab(c.xLabel)} />
              )}
              <YAxis {...axis} tickFormatter={fmt} label={lab(c.yLabel, -90)} {...yAx} />
              <Tooltip content={<Tip />} cursor={{ stroke: "var(--mute)", strokeDasharray: "3 3" }} />
              {c.keys.map((k, i) => (<Line key={k.key} type="monotone" dataKey={k.key} name={k.label} stroke={col(k, i)} strokeWidth={k.dash ? 2 : 3} strokeDasharray={k.dash ? "7 5" : undefined} dot={false} isAnimationActive={false} />))}
              {c.marker && <ReferenceLine x={c.marker.x} stroke="var(--mute)" strokeDasharray="2 4" ifOverflow="hidden" />}
              {c.marker && <ReferenceLine y={c.marker.y} stroke="var(--mute)" strokeDasharray="2 4" ifOverflow="hidden" />}
              {c.marker && <ReferenceDot x={c.marker.x} y={c.marker.y} r={7} fill="var(--panel)" stroke={mk} strokeWidth={3} ifOverflow="visible" />}
            </LineChart>
          )}
        </ResponsiveContainer>
      </div>
    </figure>
  );
}
