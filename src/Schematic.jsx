import React from "react";

// Live circuit drawings. Nothing here does circuit maths: every figure shown is a slider value or a number returned
// by Python. The only arithmetic is turning a current into an animation speed and a line thickness.
const g = (x, d = 3) => (Number.isFinite(x) ? String(+x.toPrecision(d)) : "–");
const dur = (i) => Math.max(0.35, 6 / (1 + Math.abs(i) * 0.6));
const sw = (i) => 1.6 + Math.min(Math.abs(i), 24) * 0.11;
const first = (s) => String(s).split("/")[0].trim();

const Flow = ({ d, i }) => (
  <path d={d} className={"flow" + (Math.abs(i) < 0.005 ? " idle" : "")}
    style={{ animationDuration: dur(i) + "s", animationDirection: i < 0 ? "reverse" : "normal", strokeWidth: sw(i) }} />
);
const Wire = ({ d }) => <path d={d} className="wire" />;
const Res = ({ x, y, r = 0 }) => (
  <g transform={`translate(${x} ${y}) rotate(${r})`}>
    <rect x="-31" y="-11" width="62" height="22" className="mask" />
    <path className="part" d="M-30,0H-20L-16,-8L-8,8L0,-8L8,8L16,-8L20,0H30" />
  </g>
);
const Cell = ({ x, y, r = 0 }) => (
  <g transform={`translate(${x} ${y}) rotate(${r})`}>
    <rect x="-16" y="-16" width="32" height="32" className="mask" />
    <path className="part" d="M-16,0H-4M4,0H16M-4,-14V14M4,-8V8" />
  </g>
);
const Gnd = ({ x, y }) => <path className="part" transform={`translate(${x} ${y})`} d="M0,0V4M-11,4H11M-7,9H7M-3,14H3" />;
const Dot = ({ x, y, open }) => <circle cx={x} cy={y} r="3.4" className={open ? "dot open" : "dot"} />;
const T = ({ x, y, n, v, a = "middle" }) => (
  <text x={x} y={y} textAnchor={a} className="lab">
    <tspan className="nm" x={x}>{n}</tspan>
    {v != null && <tspan className="vl" x={x} dy="14">{v}</tspan>}
  </text>
);
const Big = ({ x, y, v, u, cap }) => (
  <text x={x} y={y} textAnchor="middle" className="big">{v}<tspan className="bu"> {u}</tspan><tspan className="bc" x={x} dy="20">{cap}</tspan></text>
);
const sine = (x0, y0, w, amp, flip = 1) =>
  Array.from({ length: 41 }, (_, k) => `${k ? "L" : "M"}${(x0 + (w * k) / 40).toFixed(1)},${(y0 - flip * amp * Math.sin((k / 40) * Math.PI * 4)).toFixed(1)}`).join("");

const Ohm = ({ p, v }) => {
  const loop = "M110,112V50H320V218H110V152";
  return (<>
    <Wire d={loop} /><Flow d={loop} i={p.I} /><Res x={215} y={50} /><Cell x={110} y={132} r={90} />
    <T x={215} y={14} n="R" v={`${g(p.R)} kΩ`} /><T x={92} y={128} n="V" v={`${g(p.V)} V`} a="end" />
    <Big x={215} y={140} v={g(p.I)} u="mA" cap="current" />
  </>);
};
const Kvl = ({ p, v }) => {
  const loop = "M90,112V50H330V218H90V152";
  return (<>
    <Wire d={loop} /><Flow d={loop} i={v("Current I")} /><Res x={210} y={50} /><Res x={330} y={134} r={90} /><Cell x={90} y={132} r={90} />
    <T x={210} y={14} n="R1" v={`${g(p.R1)} kΩ`} /><T x={210} y={78} n="drop on R1" v={`${g(p.VR1)} V`} />
    <T x={350} y={120} n="R2" v={`${g(p.R2)} kΩ`} a="start" /><T x={350} y={156} n="drop" v={`${g(p.VR2)} V`} a="start" />
    <T x={72} y={128} n="V" v={`${g(p.V)} V`} a="end" /><Big x={210} y={148} v={g(v("Current I"))} u="mA" cap="same current everywhere" />
  </>);
};
const Kcl = ({ p }) => (<>
  <Wire d="M40,140H190" /><Wire d="M190,140V60H340" /><Wire d="M190,140H340" /><Wire d="M190,140V220H340" />
  <Flow d="M40,140H190" i={p.Iin} /><Flow d="M190,140V60H340" i={p.I2} /><Flow d="M190,140H340" i={p.I3} /><Flow d="M190,140V220H340" i={p.I4} />
  <Dot x={190} y={140} />
  <T x={40} y={108} n="Iin" v={`${g(p.Iin)} mA`} a="start" /><T x={340} y={30} n="I2" v={`${g(p.I2)} mA`} a="end" />
  <T x={340} y={110} n="I3" v={`${g(p.I3)} mA`} a="end" /><T x={340} y={190} n="I4" v={`${g(p.I4)} mA`} a="end" />
</>);
const Vdiv = ({ p, v }) => {
  const i1 = (p.V - p.VD) / p.R1, il = p.loaded ? p.VD / p.RL : 0, h = 188 * Math.min(1, p.VD / p.V);
  return (<>
    <Wire d="M110,40V218" /><Flow d="M110,40V218" i={i1} /><Res x={110} y={84} r={90} /><Res x={110} y={178} r={90} />
    <Wire d="M110,131H250" /><Dot x={110} y={131} />
    {p.loaded ? (<><Wire d="M250,131V218" /><Flow d="M250,131V218" i={il} /><Res x={250} y={178} r={90} /><Gnd x={250} y={218} /><T x={274} y={170} n="RL" v={`${g(p.RL)} kΩ`} a="start" /></>) : <Dot x={250} y={131} open />}
    <Gnd x={110} y={218} /><T x={110} y={22} n="V" v={`${g(p.V)} V`} />
    <T x={134} y={80} n="R1" v={`${g(p.R1)} kΩ`} a="start" /><T x={134} y={174} n="R2" v={`${g(p.R2)} kΩ`} a="start" />
    <T x={170} y={113} n="VD" v={`${g(p.VD)} V`} a="start" />
    <rect x="344" y="30" width="22" height="188" className="gauge" /><rect x="344" y={218 - h} width="22" height={h} className="gauge-fill" />
    <T x={355} y={14} n="V" v={null} /><T x={355} y={244} n="output" v={`${g(p.VD)} V`} />
  </>);
};
const Idiv = ({ p }) => (<>
  <Wire d="M200,30V62" /><Wire d="M200,62H120V208H200" /><Wire d="M200,62H280V208H200" /><Wire d="M200,208V248" />
  <Flow d="M200,30V62" i={p.I} /><Flow d="M200,62H120V208H200" i={p.I1} /><Flow d="M200,62H280V208H200" i={p.I2} /><Flow d="M200,208V248" i={p.I} />
  <Res x={120} y={135} r={90} /><Res x={280} y={135} r={90} /><Dot x={200} y={62} /><Dot x={200} y={208} /><Gnd x={200} y={248} />
  <T x={218} y={26} n="I" v={`${g(p.I)} mA`} a="start" />
  <T x={98} y={125} n="R1" v={`${g(p.R1)} kΩ`} a="end" /><T x={98} y={163} n="I1" v={`${g(p.I1)} mA`} a="end" />
  <T x={302} y={125} n="R2" v={`${g(p.R2)} kΩ`} a="start" /><T x={302} y={163} n="I2" v={`${g(p.I2)} mA`} a="start" />
</>);
const Thev = ({ p, res }) => {
  const iLoad = res.charts[1].marker.y, iSrc = (p.V - p.VTH) / p.R1;
  return (<>
    <rect x="28" y="40" width="196" height="196" rx="6" className="box" />
    <Wire d="M60,126V70H320V218H60V158" /><Wire d="M190,70V218" /><Wire d="M320,70V218" />
    <Flow d="M60,126V70H190V218H60V158" i={iSrc} /><Flow d="M190,70H320V218H190" i={iLoad} />
    <Cell x={60} y={142} r={90} /><Res x={125} y={70} /><Res x={255} y={70} /><Res x={190} y={144} r={90} /><Res x={320} y={144} r={90} />
    <Dot x={190} y={70} open /><Dot x={190} y={218} open /><Dot x={320} y={70} /><Dot x={320} y={218} />
    <T x={125} y={28} n="R1" v={`${g(p.R1)} kΩ`} /><T x={255} y={28} n="R3" v={`${g(p.R3)} kΩ`} />
    <T x={214} y={138} n="R2" v={`${g(p.R2)} kΩ`} a="start" /><T x={340} y={138} n="R4 (load)" v={`${g(p.R4)} kΩ`} a="start" />
    <T x={78} y={140} n="V" v={`${g(p.V)} V`} a="start" />
    <text x="106" y="262" className="lab"><tspan className="nm">VTH </tspan><tspan className="vl">{g(p.VTH)} V</tspan></text>
    <text x="214" y="262" className="lab"><tspan className="nm">RTH </tspan><tspan className="vl">{g(p.RTH)} kΩ</tspan></text>
  </>);
};
const Super = ({ p, v }) => {
  const i1 = (p.V1 - p.VO) / p.R1, i3 = (p.V2 - p.VO) / p.R3, i2 = p.VO / p.R2;
  return (<>
    <Wire d="M70,130V70H200" /><Wire d="M350,130V70H200" /><Wire d="M200,70V218" /><Wire d="M70,170V218H350V170" />
    <Flow d="M70,130V70H200" i={i1} /><Flow d="M350,130V70H200" i={i3} /><Flow d="M200,70V218" i={i2} />
    <Cell x={70} y={150} r={90} /><Cell x={350} y={150} r={90} /><Res x={135} y={70} /><Res x={275} y={70} /><Res x={200} y={144} r={90} /><Dot x={200} y={70} />
    <T x={135} y={34} n="R1" v={`${g(p.R1)} kΩ`} /><T x={275} y={34} n="R3" v={`${g(p.R3)} kΩ`} />
    <T x={222} y={140} n="R2" v={`${g(p.R2)} kΩ`} a="start" /><T x={88} y={146} n="V1" v={`${g(p.V1)} V`} a="start" /><T x={332} y={146} n="V2" v={`${g(p.V2)} V`} a="end" />
    <T x={216} y={100} n="VO" v={`${g(p.VO)} V`} a="start" />
  </>);
};
const Switch = ({ p, v }) => {
  const reg = String(v("Region")), ic = (12 - v("Output VOUT")) / p.RC;
  return (<>
    <Wire d="M262,30V122" /><Wire d="M262,182V220" /><Wire d="M110,152H224" /><Wire d="M240,30H284" /><Wire d="M262,118H350" />
    <Flow d="M262,30V182" i={ic} /><Flow d="M110,152H224" i={p.IB * 15} />
    <Res x={262} y={76} r={90} /><Res x={167} y={152} />
    <g transform="translate(250 152)"><rect x="-8" y="-28" width="30" height="56" className="mask" /><path className="part" d="M-26,0H-4M-4,-14V14M-4,-6L12,-18V-30M-4,6L12,18V30" /><path className="solid" d="M12,18L4.3,16.6L8.5,11Z" /></g>
    <Gnd x={262} y={220} /><Dot x={262} y={118} /><Dot x={110} y={152} open /><Dot x={350} y={118} open />
    <T x={300} y={26} n="supply" v="12 V" a="start" /><T x={286} y={70} n="RC" v={`${g(p.RC)} kΩ`} a="start" /><T x={167} y={116} n="RB" v={`${g(p.RB)} kΩ`} />
    <T x={110} y={178} n="VIN" v={`${g(p.VIN)} V`} /><T x={326} y={138} n="VOUT" v={`${g(v("Output VOUT"))} V`} />
    <g transform="translate(296 176)"><rect width="92" height="30" rx="15" className={"badge " + reg.toLowerCase()} /><text x="46" y="20" textAnchor="middle" className="badge-t">{reg[0] + reg.slice(1).toLowerCase()}</text></g>
  </>);
};
const Amp = ({ p, v }) => {
  const swing = v("Output swing") || 0;
  return (<>
    <Wire d="M140,24H270" /><Wire d="M270,24V39" /><Wire d="M270,101V110" /><Wire d="M270,170V250" /><Wire d="M140,24V51" /><Wire d="M140,113V167" /><Wire d="M140,229V250" />
    <Wire d="M270,110H340" /><Wire d="M140,140H232" /><Wire d="M96,140H108" /><Wire d="M114,140H140" />
    <Flow d="M270,24V250" i={p.IC} /><Flow d="M140,24V250" i={(p.IC / p.beta) * 8} />
    <Res x={140} y={82} r={90} /><Res x={140} y={198} r={90} /><Res x={270} y={70} r={90} /><Res x={270} y={200} r={90} />
    <path className="part" d="M108,128V152M114,128V152" /><Dot x={140} y={140} /><Dot x={270} y={110} /><Dot x={340} y={110} open />
    <g transform="translate(258 140)"><rect x="-8" y="-28" width="30" height="56" className="mask" /><path className="part" d="M-26,0H-4M-4,-14V14M-4,-6L12,-18V-30M-4,6L12,18V30" /><path className="solid" d="M12,18L4.3,16.6L8.5,11Z" /></g>
    <Gnd x={140} y={250} /><Gnd x={270} y={250} />
    <path className="trace" d={sine(20, 140, 70, Math.min(14, p.VIN * 7))} />
    <path className="trace" d={sine(346, 110, 46, Math.min(26, (swing / 2) * 7), -1)} />
    <T x={284} y={16} n="VCC" v={`${g(p.VCC)} V`} a="start" /><T x={292} y={64} n="RC" v={`${g(v("RC"))} Ω`} a="start" />
    <T x={292} y={196} n="RE1" v={`${first(v("RE1 / RE2"))} Ω`} a="start" />
    <T x={122} y={78} n="R1" v={`${g(v("R1 (top)"))} kΩ`} a="end" /><T x={122} y={194} n="R2" v={`${g(v("R2 (bottom)"))} kΩ`} a="end" />
    <T x={52} y={170} n="input" v={null} /><T x={368} y={150} n="gain" v={`${g(v("Real gain"))}×`} />
  </>);
};

const MAP = { ohm: Ohm, kvl: Kvl, kcl: Kcl, vdiv: Vdiv, idiv: Idiv, thev: Thev, super: Super, switch: Switch, amp: Amp };

export default function Schematic({ id, params, res }) {
  const D = MAP[id];
  const v = (label) => res.values.find((x) => x.label === label)?.value;
  if (!D || !res.values.length) return <div className="schem empty" />;
  return (
    <figure className="schem" aria-label="Live circuit diagram">
      <figcaption>Circuit</figcaption>
      <svg viewBox="0 0 400 280" role="img" aria-label="Circuit diagram that updates with the sliders"><D p={params} v={v} res={res} /></svg>
    </figure>
  );
}
