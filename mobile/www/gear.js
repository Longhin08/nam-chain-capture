"use strict";
// Desenho dos estágios, igual ao do app de computador (poc/app/static/app.js).

// Como desenhar cada estágio, a partir do gear_type gravado no .nam.
//   pedal  -> pedal de chão     head -> cabeçote
//   combo  -> amp + caixa       cab  -> gabinete (IR)
const GEAR_FORM = {
  pedal: ["pedal", "Pedal"],
  amp: ["head", "Amplificador"],
  preamp: ["head", "Pré-amplificador"],
  pedal_amp: ["head", "Pedal + amp"],
  studio: ["head", "Equipamento de estúdio"],
  amp_cab: ["combo", "Amp + caixa"],
  amp_pedal_cab: ["combo", "Pedal + amp + caixa"],
};

// Cor de esmalte de cada pedal: fixa por nome, para reconhecer de relance.
const ENAMELS = [
  "#e3b23c", // mostarda
  "#f2d03b", // amarelo
  "#e07a2f", // laranja
  "#d9572b", // laranja queimado
  "#c8392b", // vermelho
  "#8e1f2b", // vinho
  "#e05a8a", // rosa
  "#9c3d8a", // magenta
  "#7a4fa3", // roxo
  "#4b3f8f", // índigo
  "#3b6fb6", // azul
  "#2a9fd6", // azul-claro
  "#1f4e79", // azul-marinho
  "#2f8f8a", // petróleo
  "#3fb8a0", // turquesa
  "#3f8f5a", // verde
  "#8bbf3f", // verde-limão
  "#3d5a2e", // verde-oliva
  "#8a5a3b", // marrom
  "#c9a06a", // caramelo
  "#e9dfc7", // creme
  "#f4f1ea", // branco
  "#b8bcc2", // prata
  "#2b2c30", // preto
];
function enamelFor(name) {
  let h = 2166136261;
  for (const ch of name || "") h = Math.imul(h ^ ch.charCodeAt(0), 16777619) >>> 0;
  const color = ENAMELS[h % ENAMELS.length];
  // texto claro em esmalte escuro (luminância relativa WCAG)
  const lin = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
  const [r, g, b] = [1, 3, 5].map((i) => lin(parseInt(color.slice(i, i + 2), 16)));
  const L = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  return [color, L < 0.18];
}

// Visual do amplificador pelo tipo de ganho: o tone_type dos metadados do
// NAM quando existe; se não, palavras no nome/modelo do arquivo.
//   high   -> preto total (estilo high gain moderno)
//   crunch -> painel dourado (estilo britânico); "silver" quando o nome pede
//   clean  -> painel preto e tela prateada (estilo combo clean americano)
// Primeiro palavras de som (clean/crunch/high gain), depois modelos conhecidos:
// "Mesa clean" é clean, "JCM800 lead" é high.
const AMP_WORDS = [
  ["clean", /clean|limpo/i],
  ["high", /hi(gh)?[\s_-]?gain|\blead\b|metal|djent/i],
  ["crunch", /crunch|\bdrive\b|rhythm|\bod\b/i],
  ["high", /recto|rectifier|5150|6505|uber|diezel|engl|friedman|bogner|revv|mesa|mark\s?(iv|v|ii)|\bslo\b|\bevh\b/i],
  ["crunch", /jcm|plexi|jubilee|2555|\bjtm|\bac\s?30|\bvox\b|marshall|\b800\b|\b900\b|orange/i],
  ["clean", /\btwin\b|deluxe|princeton|bassman|super\s?reverb|jazz|\bjc[\s-]?120|fender|blackface|vibro|dumble/i],
];
const TONE_TO_AMP = { clean: "clean", crunch: "crunch", overdrive: "crunch", hi_gain: "high", fuzz: "high" };
function ampStyle(st) {
  const info = st.info;
  if (info && TONE_TO_AMP[info.tone_type]) return TONE_TO_AMP[info.tone_type];
  const text = [st.fileName, info && info.title, info && info.gear_make, info && info.gear_model].filter(Boolean).join(" ");
  for (const [style, re] of AMP_WORDS) if (re.test(text)) return style;
  return "";
}
function ampSilver(st) {
  const info = st.info;
  return /silver|jubilee|2555/i.test([st.fileName, info && info.title, info && info.gear_model].filter(Boolean).join(" "));
}

// Metadados do .nam, que decidem o desenho (mesmos campos do servidor do PC).
function namInfo(data) {
  try {
    const d = JSON.parse(new TextDecoder().decode(data));
    const md = d.metadata || {};
    return {
      architecture: d.architecture, weights: (d.weights || []).length, title: md.name,
      modeled_by: md.modeled_by, gear_type: md.gear_type, gear_make: md.gear_make,
      gear_model: md.gear_model, tone_type: md.tone_type,
    };
  } catch {
    return null; // a prévia explica o erro
  }
}

function stageForm(st) {
  if (st.type === "ir") return ["cab", "Gabinete (IR)"];
  return (st.info && GEAR_FORM[st.info.gear_type]) || ["pedal", "Captura NAM"];
}

function describeStage(st) {
  const info = st.info;
  if (!info) return st.type === "ir" ? "IR de caixa" : "";
  const bits = [info.architecture];
  if (info.weights) bits.push(`${info.weights.toLocaleString("pt-BR")} pesos`);
  if (info.modeled_by) bits.push(`por ${info.modeled_by}`);
  return bits.filter(Boolean).join(", ");
}

const fmtDb = (v) => `${v > 0 ? "+" : ""}${v.toFixed(1)} dB`;

function makeKnob(label, value, onChange, { min = -24, max = 24 } = {}) {
  const wrap = document.createElement("div");
  wrap.className = "knob-wrap";
  const knob = document.createElement("div");
  knob.className = "knob";
  knob.tabIndex = 0;
  knob.setAttribute("role", "slider");
  knob.setAttribute("aria-label", label);
  knob.setAttribute("aria-valuemin", String(min));
  knob.setAttribute("aria-valuemax", String(max));
  const lab = document.createElement("span");
  lab.className = "knob-label";
  lab.textContent = label;
  const val = document.createElement("span");
  val.className = "knob-value";
  let v = value;
  const set = (nv, commit = true) => {
    v = Math.max(min, Math.min(max, Math.round(nv * 2) / 2));
    // 0 dB sempre no meio-dia; cada lado usa a sua faixa.
    // negativo gira para a esquerda (anti-horário), positivo para a direita
    const ang = v >= 0 ? (v / max) * 135 : (v / -min) * 135;
    knob.style.setProperty("--angle", `${ang}deg`);
    knob.setAttribute("aria-valuenow", String(v));
    knob.setAttribute("aria-valuetext", fmtDb(v));
    val.textContent = fmtDb(v);
    if (commit) onChange(v);
  };
  set(v, false);
  knob.addEventListener("keydown", (e) => {
    const step = e.shiftKey ? 3 : 0.5;
    const map = { ArrowUp: step, ArrowRight: step, ArrowDown: -step, ArrowLeft: -step, PageUp: 6, PageDown: -6 };
    if (e.key in map) { e.preventDefault(); set(v + map[e.key]); }
    if (e.key === "Home") { e.preventDefault(); set(min); }
    if (e.key === "End") { e.preventDefault(); set(max); }
    if (e.key === "0") { e.preventDefault(); set(0); }
  });
  knob.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    e.stopPropagation();
    knob.focus();
    knob.setPointerCapture(e.pointerId);
    const y0 = e.clientY, v0 = v;
    const move = (ev) => set(v0 + (y0 - ev.clientY) * (ev.shiftKey ? 0.05 : 0.2));
    const up = () => ["pointermove", "pointerup", "pointercancel"].forEach((t) => knob.removeEventListener(t, t === "pointermove" ? move : up));
    knob.addEventListener("pointermove", move);
    knob.addEventListener("pointerup", up);
    knob.addEventListener("pointercancel", up);
  });
  knob.addEventListener("wheel", (e) => { e.preventDefault(); set(v + (e.deltaY < 0 ? 0.5 : -0.5)); }, { passive: false });
  knob.addEventListener("dblclick", () => set(0));
  wrap.append(knob, lab, val);
  return wrap;
}
