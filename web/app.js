// The G1-Mods web builder: bundle.json (made by make_bundle.py) holds the builder's Python and
// the modules; Pyodide runs it on the ROM the user picks. Nothing leaves the browser.
const $ = (id) => document.getElementById(id);
const ROM_SIZE = 512 * 1024;
const ROM_SHA256 = "d9b199f2";   // as tools/g1rom.py
let py = null, bundle = null, rom = null, romKind = null, built = [];
let pyReady; const pyPromise = new Promise((resolve) => { pyReady = resolve; });   // Pyodide and the builder, loaded

// A status line is a template (see lang.js: tx) and its values, kept on the element so a change of
// language can say it again.
function status(el, en, kind, ...args) {
  el._said = [en, kind, args];
  el.textContent = tx(en, ...args);
  el.className = "status " + kind;
}
// The language of a module's own text: its Spanish, when the module has one
const pick = (m, k) => (lang === "es" && m.es && m.es[k] != null ? m.es[k] : m[k]);
// Where a module is in a patch: its type number, and for a frame's variant (a module that shares its frame's
// type number) the subtype as well. The order of the lists follows the same two numbers.
const typeTag = (m) => (m.sub != null ? `type ${m.type} · variant ${m.sub}` : "type " + m.type);
const byType = (a, b) => a.type - b.type || (a.sub ?? 0) - (b.sub ?? 0);
// A text file the bundle carries (a module's LICENSE), as text
const bundled = (path) => (bundle.files[path] == null ? null
  : new TextDecoder().decode(Uint8Array.from(atob(bundle.files[path]), (c) => c.charCodeAt(0))));

async function sha256(bytes) {
  const h = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  return [...h].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// What goes into a build: every module. There is room for all of them in one OS update, and with the same
// modules in every G1 a patch made on one opens on another, so there is nothing to tick. (A module the Micro
// does not have yet stays out when the Micro's OS is what was brought.)
function ticked() {
  if (!bundle) return [];
  return bundle.modules.filter((m) => !(romKind === "micro" && m.micro === false)).map((m) => m.folder);
}

function renderModules() {
  $("grid").innerHTML = "";
  for (const m of bundle.modules) {
    const label = document.createElement("div");
    label.className = "mod";
    label.dataset.folder = m.folder;
    // A list of what the OS gets: the name, who wrote it, and the module's page for the rest
    label.innerHTML = `<span><span class="name"></span><div class="meta"></div></span><a class="more" href="#">Page →</a>`;
    label.querySelector(".name").textContent = m.name;
    label.querySelector(".meta").textContent = m.author;
    label.querySelector(".more").href = "#/module/" + m.folder;
    label.querySelector(".more").setAttribute("aria-label", "Open the page of " + m.name);
    $("grid").appendChild(label);
  }
}

// The room bar: a real build of what is ticked when there is a ROM (it takes a moment), the
// count alone before.
async function refresh() {
  const sel = ticked();
  syncBuildUI();
  canBuild();
  // The bar measures a real build, which needs the ROM and the builder: an empty bar before that
  // looked like a broken one, so it is hidden and the line says what it is waiting for.
  const meterBox = $("meter").parentElement;
  if (!rom || !py || !(sel.length || panelOn())) {
    meterBox.hidden = true;
    $("meter").style.width = "0";
    const waiting = !rom ? tx("Give Clavia's updater or the ROM (step 1) and this shows how much of an OS update's room they take.")
      : tx("Loading the builder…");
    status($("roomText"), "%0 modules. %1", "wait", sel.length, waiting);
    return;
  }
  meterBox.hidden = false;
  try {
    const r = run(sel);
    // What is measured is what a G1 takes: the OS update against what an update has room for. A build that
    // gives no update (too large for one) is measured as before, its package against the package's room.
    const [used, room] = r.os ? [r.os.length, r.osRoom] : [r.bytes, r.room];
    $("meter").style.width = Math.min(100, (100 * used) / room) + "%";
    status($("roomText"), panelOn() ? "%0 modules and the panel functions: %1 KB of the %2 KB an OS update has room for."
      : "%0 modules: %1 KB of the %2 KB an OS update has room for.", "ok",
      sel.length, (used / 1024).toFixed(1), (room / 1024).toFixed(1));
  } catch (e) {
    $("meter").style.width = "100%";
    status($("roomText"), "%0", "bad", message(e));
  }
}

function message(e) {
  const m = String(e.message || e).match(/BuildError: (.*)/);
  return m ? m[1] : String(e.message || e);
}

// The panel functions (system/panel) are a tick of their own: not a module, and not on the Micro
function panelOn() {
  return $("panelFx").checked && !$("panelFx").disabled;
}

function run(sel) {
  const build = py.globals.get("builder").build;
  const r = build(py.toPy(rom), py.toPy(sel), panelOn());
  const out = {
    target: r.get("target"), rom: r.get("rom") ? r.get("rom").toJs() : null,
    os: r.get("os") ? r.get("os").toJs() : null, noOs: r.get("no_os"),
    bytes: r.get("bytes"), room: r.get("room"), osRoom: r.get("os_room"),
    types: r.get("types").toJs(),
  };
  r.destroy();
  return out;
}

function canBuild() {
  $("go").disabled = !(py && rom && (ticked().length || panelOn()) && $("agree").checked);
}

// What the page takes in step 1: the rack's ROM (known by its size and hash, here), or what a Micro
// Modular has instead of one (its OS: Clavia's updater, a zip with it, or the extracted image), which the
// builder's Python reads and says what it is, or what is wrong with it.
// The Micro Modular's OS builds and runs in G1-Emu's Micro model, but nobody knows what a real Micro does with
// an OS update, so the page does not offer it (2026-10-29). true shows it again.
const MICRO_ENABLED = false;

async function pickRom(file) {
  const bytes = new Uint8Array(await file.arrayBuffer());
  let kind = null;
  if (bytes.length === ROM_SIZE && (await sha256(bytes)).startsWith(ROM_SHA256)) {
    kind = "rack";
  } else {
    status($("romStatus"), "Reading %0…", "wait", file.name);
    await pyPromise;
    try {
      kind = String(py.globals.get("builder").identify(py.toPy(bytes)));
    } catch (e) {
      rom = null; romKind = null;
      status($("romStatus"), "%0: %1", "bad", file.name, message(e));
      applyTarget();
      refresh();
      return;
    }
  }
  if (kind === "micro" && !MICRO_ENABLED) {
    rom = null; romKind = null;
    status($("romStatus"), "%0: that is the Micro Modular's OS. The Micro Modular is not supported yet: give the rack's 3.03b updater.", "bad", file.name);
    applyTarget();
    refresh();
    return;
  }
  rom = bytes; romKind = kind;
  status($("romStatus"), kind === "micro" ? "%0: the Micro Modular's 3.03b OS. Good."
    : kind === "rack303b" ? "%0: Clavia's 3.03b OS for the rack. Good." : "%0: the rack's 3.03 ROM. It builds, but its OS starts with \"Empty patch\" in every slot (Shift + Store is not read back): for a real G1, Clavia's 3.03b updater is better.", "ok", file.name);
  applyTarget();
  refresh();
}

// A Micro has no Note Out yet (a module's "micro": false): it is left out while the Micro is what was brought
function applyTarget() {
  const micro = romKind === "micro";
  $("panelFx").disabled = micro;
  $("panelBox").classList.toggle("off", micro);
  $("panelFx").title = micro ? tx("Not on the Micro yet") : "";
  for (const m of bundle.modules) {
    const row = document.querySelector(`#grid .mod[data-folder="${m.folder}"]`);
    if (!row) continue;
    const off = micro && m.micro === false;
    row.classList.toggle("off", off);
    row.title = off ? tx("Not on the Micro yet") : "";
  }
}

function offer(link, bytes, name) {
  if (link.href) URL.revokeObjectURL(link.href);
  link.href = URL.createObjectURL(new Blob([bytes], { type: "application/octet-stream" }));
  link.download = name;
  link.textContent = "⬇ " + name;
}

// What the two download boxes say depends on whether there is an update image: with one, the ROM is
// the spare for G1-Emu; without (the OS too large for an update) it is all there is.
let lastBuild = { os: true, rom: true, noOs: "", micro: false };
function paintDownloads() {
  const b = lastBuild;
  $("osTitle").textContent = tx(b.micro ? "Micro OS update: for G1-Emu's Micro model" : "OS update: for G1-Emu and for a real G1");
  $("osWhy").innerHTML = b.micro
    ? tx("The Micro Modular's OS with the modules, as an update image. <b>Experimental</b>: try it in G1-Emu, <i>Settings &gt; Micro OS &gt; Choose...</i> (the Micro model), or with NME's <i>Update Synth OS</i> while G1-Emu's <i>Update mode (test)</i> shows <code>Ud</code> (press a patch button at <code>St</code>). Nobody has tried it on a real Micro: do not install it on one.")
    : tx("The OS alone, as an update image. It loads <b>only through update mode</b>, the same on both: NME's <i>Device &gt; Update Synth OS</i>, with the G1 in update mode (G1-Emu: <i>Settings &gt; OS... &gt; Update mode</i>; a real G1: Shift + Store held at power-on).");
  $("romBox").hidden = !b.rom;        // the 3.03b and the Micro have no ROM to give back: the OS update is all
  $("romTitle").textContent = tx("ROM: for G1-Emu only");
  $("romWhy").innerHTML = b.os
    ? tx("The same OS inside a whole 512 KB ROM. It loads in G1-Emu alone, from <i>Settings &gt; ROM &gt; Choose...</i> (it restarts with it); a real G1 cannot take it, and NME's Update Synth OS refuses it.")
    : tx("There is no OS update for these modules, so this ROM is all there is. It loads in G1-Emu alone, from Settings > ROM > Choose... (it restarts with it).");
  $("noOs").textContent = b.os ? "" : tx("No OS update with these modules: %0", b.noOs);
}

function doBuild() {
  const sel = ticked();
  try {
    const r = run(sel);
    const tag = "all" + (panelOn() ? "-panel" : "");
    if (r.rom) offer($("dlRom"), r.rom, `g1mods-${tag}-rom.bin`);
    const os = r.os;
    if (os) offer($("dlOs"), os, `g1mods-${r.target === "micro" ? "micro-" : ""}${tag}-os.bin`);
    // Two files, two ways of loading them, and the page says both: the OS update goes in through update
    // mode, on G1-Emu and on a real G1; the ROM is G1-Emu's alone. Without an update image (the OS too
    // large for one) the ROM is all there is, and the page says why.
    $("osBox").hidden = !os;
    lastBuild = { os: !!os, rom: !!r.rom, noOs: r.noOs, micro: r.target === "micro" };
    paintDownloads();
    $("downloads").classList.add("show");
    status($("buildStatus"), !r.types.length ? "Built: the panel functions alone. Version 3.09 on connecting."
      : panelOn() ? "Built: types %0, and the panel functions. Version 3.09 on connecting."
      : "Built: types %0. Version 3.09 on connecting.", "ok", r.types.join(", "));
  } catch (e) {
    $("downloads").classList.remove("show");
    status($("buildStatus"), "%0", "bad", message(e));
  }
}


// ---------- the site around the builder ----------
// To add a link, add a row here: group, label, address, one line about it, two letters for its badge.
const LINKS = [
  { group: "Code", items: [
    { name: "G1-Mods", url: "https://github.com/animatek/G1-Mods", note: "This project: the modules, the tools and the tests.", ic: "GM" },
    { name: "Animatek NME", url: "https://github.com/animatek/Animatek-NME", note: "The modern editor for the Nord Modular G1.", ic: "NME" },
    { name: "G1-Emu", url: "https://github.com/animatek/G1-Emu", note: "The G1 emulated, as a plugin and standalone.", ic: "EM" },
    { name: "Report a problem", url: "https://github.com/animatek/G1-Mods/issues", note: "Issues: what you saw and what you did before.", ic: "!" },
  ]},
  { group: "Support & community", items: [
    { name: "Patreon", url: "https://www.patreon.com/c/animatek", note: "Guides, videos and the making of. The software stays open.", ic: "P" },
    { name: "Donate (PayPal)", url: "https://www.paypal.com/donate/?hosted_button_id=YATW56VC46ENE", note: "A one-off donation to keep the project going.", ic: "$" },
    { name: "Animatek", url: "https://animatek.net", note: "Courses, articles and the rest of the work.", ic: "A" },
    { name: "Discord", url: "https://discord.gg/CMw5mbWe58", note: "Chat with others building and using G1-Mods.", ic: "DC" },
    { name: "YouTube", url: "https://www.youtube.com/@animatek", note: "Guides, demos and the making of, on video.", ic: "YT" },
    { name: "Nord Modular Editor", url: "https://nordmodulareditor.com", note: "The online editor and patch archive for the G1 and G2: browse and share patches.", ic: "NM" },
  ]},
  { group: "Thanks", items: [
    { name: "Gearmulator", url: "https://github.com/dsp56300/gearmulator", note: "The DSP56300 core G1-Emu is built on.", ic: "GE" },
  ]},
];

const ROUTES = {
  "": "Overview", modules: "All modules", builder: "Build your OS", compare: "Compare", install: "Install guide", guides: "Guides",
  recovery: "Going back & fixes", "turing-scale": "First patch", "nme-g1emu": "Connect NME to G1-Emu",
  "clock-reset": "Clock & reset", modular: "Nord Modular G1", links: "Links", contribute: "Contribute", about: "About & legal",
};
// pages that live under another entry of the sidebar light that entry up
const NAV_OF = { compare: "modules", "turing-scale": "guides", "nme-g1emu": "guides", "clock-reset": "guides", modular: "guides" };
const BASE_DESC = "New module types for the Nord Modular G1, built into your own copy of its OS. Module library, web builder, guides and links.";
const DESCRIPTIONS = {
  "": BASE_DESC,
  modules: "Every G1-Mods module: its picture, ports, controls and example patches.",
  builder: "Build your own G1 OS with the modules you want, right in the browser.",
  compare: "Two modules side by side: their ports, controls and data.",
  guides: "Short guides: a first patch, connecting NME to G1-Emu, clock and reset, and the Nord Modular G1.",
  install: "Installing G1-Mods: build your OS, try it in G1-Emu, install it on a real G1.",
  recovery: "Going back to Clavia's OS, and what to do when something goes wrong.",
  "turing-scale": "First patch: the Turing Machine and the Scale Quantizer into an oscillator.",
  "nme-g1emu": "Connect Animatek NME to G1-Emu — the safe way in before a real G1.",
  "clock-reset": "Clock & reset: how the sequencers, the 8Steps and the 8Counter stay in step.",
  modular: "The Nord Modular G1: its history, its three models, and how a patch runs on its DSPs.",
  links: "The code, the editor, the emulator and the people behind G1-Mods.",
  contribute: "Help build G1-Mods: how a module is made, tested in G1-Emu first.",
  about: "About G1-Mods and the legal bits.",
};
function setMeta(title, desc) {
  document.title = title;
  const m = document.querySelector('meta[name="description"]');
  if (m) m.content = desc;
}
let kindFilter = "all";

function route() {
  const r = location.hash.replace(/^#\/?/, "").split("?")[0];
  const isMod = r.startsWith("module/");
  const name = isMod ? "module" : r === "links" ? "about" : r in ROUTES ? r : "";
  if (isMod) renderModulePage(decodeURIComponent(r.slice(7)));
  document.querySelectorAll("section.view").forEach((v) => v.classList.toggle("on", v.dataset.view === name));
  document.querySelectorAll("#nav a").forEach((a) => a.classList.toggle("on", (a.dataset.route === (NAV_OF[name] || name)) || (isMod && a.dataset.route === "modules")));
  $("crumb").textContent = isMod ? tx("Module") : tx(ROUTES[name]);
  if (!isMod) setMeta(name === "" ? tx("G1-Mods · modules for the Nord Modular G1") : `${tx(ROUTES[name])} · G1-Mods`, tx(DESCRIPTIONS[name] || BASE_DESC));
  window.scrollTo(0, 0);
}

// a tiny deterministic "panel": knobs and jacks drawn from the type number, so each card has its own face
function panelSvg(type) {
  let s = type * 2654435761 >>> 0, out = "";
  const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  const knobs = 3 + Math.floor(rnd() * 3);
  for (let i = 0; i < knobs; i++) {
    const x = 30 + i * (240 / knobs), a = rnd() * 4.4 - 2.2;
    out += `<circle cx="${x}" cy="26" r="13" fill="none" stroke="var(--accent)" stroke-width="2" opacity=".85"/>` +
      `<line x1="${x}" y1="26" x2="${x + 9 * Math.sin(a)}" y2="${26 - 9 * Math.cos(a)}" stroke="var(--accent)" stroke-width="2.5" stroke-linecap="round"/>`;
  }
  const leds = 4 + Math.floor(rnd() * 5);
  for (let i = 0; i < leds; i++)
    out += `<rect x="${16 + i * 12}" y="50" width="8" height="5" rx="2" fill="var(--accent)" opacity="${rnd() > .5 ? 1 : .25}"/>`;
  for (let i = 0; i < 4; i++)
    out += `<circle cx="${236 + (i % 2) * 22}" cy="${48 + Math.floor(i / 2) * 14}" r="4.5" fill="none" stroke="var(--muted)" stroke-width="1.6"/>`;
  return `<svg viewBox="0 0 300 70" aria-hidden="true">${out}</svg>`;
}

// A module without a picture is drawn from its own theme (nme-theme.xml): its knobs, buttons, connectors,
// lights and labels where NME puts them, the way web/designer.html draws a panel. A drawing, not a capture.
function panelDrawing(m, zoom) {
  let doc = null;
  try {
    doc = new DOMParser().parseFromString("<root>" + (m.theme || "") + "</root>", "application/xml").documentElement.querySelector("module");
  } catch (e) { doc = null; }
  if (!doc) return null;
  const num = (e, a, d = 0) => parseFloat(e.getAttribute(a) ?? d) || d;
  const W = num(doc, "width", 255), H = Math.max(1, Math.round(num(doc, "height", 30) / 15)) * 15;
  const wrap = el("div", "pdraw-wrap"); wrap.style.width = W * zoom + "px"; wrap.style.height = H * zoom + "px";
  const p = el("div", "pdraw"); p.style.width = W + "px"; p.style.height = H + "px"; p.style.transform = `scale(${zoom})`;
  if ((m.load || {}).background) p.style.backgroundColor = m.load.background;
  const name = doc.querySelector(":scope > name");
  p.append(el("div", "ptitle", name ? name.textContent : m.name));
  for (const e of doc.children) {
    const t = e.tagName, cls = e.getAttribute("class") || "";
    let w = num(e, "width", 20), h = num(e, "height", 14);
    if (t === "connector" || t === "knob") w = h = num(e, "size", 13);
    else if (t === "label") { w = num(e, "width", 0) || e.textContent.trim().length * 6 + 4; h = num(e, "height", 11); }
    const d = el("div", "pel"); d.style.cssText = `left:${num(e, "x")}px;top:${num(e, "y")}px;width:${w}px;height:${h}px`;
    if (t === "connector") { d.classList.add("conn"); d.style.background = cls === "cLOGIC" ? "#e8d84a" : cls === "cCONTROL" ? "#7a7ae0" : cls === "cAUDIO" ? "#e05a5a" : "#aaa"; }
    else if (t === "knob") d.classList.add("knob");
    else if (t === "label") { d.classList.add("label"); d.textContent = e.textContent.trim(); }
    else if (t === "textDisplay") d.classList.add("disp");
    else if (t === "button") { d.classList.add("btn"); const b = e.querySelector("btn"); d.textContent = b ? b.textContent.trim() : ""; }
    else if (t === "light") { d.classList.add("led"); for (let i = 0; i < Math.min(16, num(e, "steps", 8)); i++) d.append(el("i")); }
    else continue;
    p.append(d);
  }
  wrap.append(p);
  return wrap;
}
// What stands where a module's picture would: its panel drawn from its theme, or the old made-up one
function noPicture(m, zoom) {
  const d = panelDrawing(m, zoom);
  if (d) return d;
  const ph = el("div"); ph.innerHTML = panelSvg(m.type * 64 + (m.sub ?? 0)); return ph;
}

function renderLibrary() {
  const q = $("q").value.trim().toLowerCase();
  const list = bundle.modules.filter((m) =>
    (kindFilter === "all" || m.kind === kindFilter) &&
    (!q || [m.name, pick(m, "fullname"), pick(m, "summary"), m.kind, typeTag(m), m.frame || "", m.author].join(" ").toLowerCase().includes(q)));
  $("mcards").innerHTML = "";
  for (const m of list.slice().sort(byType)) {
    const c = document.createElement("article");
    c.className = "mcard";
    c.dataset.folder = m.folder;
    c.innerHTML = `<div class="art"><div class="t"><span></span><span></span></div>${m.images.length ? `<img alt="" loading="lazy" style="width:100%;height:96px;object-fit:contain;image-rendering:auto;margin-top:6px">` : ""}</div>
      <div class="body"><div class="head"><h3><span class="n"></span><small></small></h3></div><div class="full"></div><div class="sum"></div>
      <div class="row"><span class="by"></span><span><a class="open" href="#">Open page →</a></span></div></div>`;
    const t = c.querySelectorAll(".t span");
    t[0].textContent = m.kind; t[1].textContent = typeTag(m);
    if (m.images.length) c.querySelector(".art img").src = m.images[0];
    else { const d = el("div", "pfit"); d.append(noPicture(m, 1)); c.querySelector(".art").append(d); }
    c.querySelector(".n").textContent = m.name;
    c.querySelector("h3 small").textContent = "v" + m.version;
    c.querySelector(".full").textContent = pick(m, "fullname");
    c.querySelector(".sum").textContent = pick(m, "summary");
    c.querySelector(".by").innerHTML = `<span class="pill ${m.kind}"></span>`;
    c.querySelector(".pill").textContent = m.author;
    if (m.real_g1) c.querySelector(".by").append(el("span", "pill warn", tx("not on a real G1 yet")));
    c.querySelector("a").href = "#/module/" + m.folder;
    $("mcards").appendChild(c);
  }
  $("mempty").hidden = list.length > 0;
}

// the + buttons, the bar and the sidebar box follow the builder's ticks, which are the one truth
function syncBuildUI() {
  if (!bundle) return;
  $("barCount").textContent = bundle.modules.length;
  $("mbText").textContent = tx("One OS · all %0 modules", bundle.modules.length);
}

function renderFilters() {
  const kinds = ["all", ...new Set(bundle.modules.map((m) => m.kind))];
  $("filters").innerHTML = "";
  for (const k of kinds) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "chip" + (k === kindFilter ? " on" : "");
    b.textContent = k === "all" ? "All" : k[0].toUpperCase() + k.slice(1);
    b.onclick = () => { kindFilter = k; renderFilters(); renderLibrary(); };
    $("filters").appendChild(b);
  }
}

function renderLinks() {
  $("links").innerHTML = "";
  for (const g of LINKS) {
    const d = document.createElement("div");
    d.className = "linkgroup";
    d.innerHTML = `<h3></h3><div class="linkgrid"></div>`;
    d.querySelector("h3").textContent = g.group;
    for (const l of g.items) {
      const a = document.createElement("a");
      a.className = "link"; a.href = l.url; a.target = "_blank"; a.rel = "noopener";
      a.innerHTML = `<div class="ic"></div><div><b></b><span></span></div>`;
      a.querySelector(".ic").textContent = l.ic;
      a.querySelector("b").textContent = l.name;
      a.querySelector("span").textContent = l.note;
      d.querySelector(".linkgrid").appendChild(a);
    }
    $("links").appendChild(d);
  }
}

// the guide pages (install, recovery, …) are rendered from docs/*.md by make_bundle.py and
// live in bundle.guides; the sections in index.html are empty until they are filled here.
function renderGuides() {
  const guides = lang === "es" && bundle.guides_es ? { ...bundle.guides, ...bundle.guides_es } : bundle.guides || {};
  for (const [key, html] of Object.entries(guides)) {
    const el = document.querySelector(`.guide[data-guide="${key}"]`);
    if (el) el.innerHTML = html;
  }
}

// light or dark; with nothing chosen it follows the system. The icon shows the one a click goes to.
const darkNow = () => document.documentElement.dataset.theme === "dark";

// ---------- one module's page ----------
const SIGNALS = { audio: "audio", control: "control", logic: "logic", slave: "slave" };
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function rangeOf(c) { return `${c.minValue ?? 0} – ${c.maxValue ?? 127}`; }
function youtubeEmbed(url) {
  const m = String(url).match(/(?:youtube\.com\/(?:watch\?v=|embed\/|shorts\/)|youtu\.be\/)([\w-]{6,})/);
  return m ? `https://www.youtube-nocookie.com/embed/${m[1]}` : url;
}

function portList(title, list) {
  const d = el("div", "ports");
  d.append(el("h4", null, title));
  if (!list.length) d.append(el("div", "p", "none"));
  for (const p of list) {
    const r = el("div", "p"); r.append(el("b", null, p.name), el("span", null, p.signal || "")); d.append(r);
    const does = (lang === "es" && p.about_es) || p.about;      // module.json's "inputs" and "outputs"
    if (does) d.append(el("div", "pdoes", does));
  }
  return d;
}
function section(title, open) {
  const d = el("details", "sec"); if (open) d.open = true;
  d.append(el("summary", null, title)); const inner = el("div", "in"); d.append(inner); return [d, inner];
}
function paras(x) { return (Array.isArray(x) ? x : x ? [x] : []).map((t) => el("p", null, t)); }

function renderModulePage(folder) {
  const root = $("modpage"); root.innerHTML = "";
  const m = bundle && bundle.modules.find((x) => x.folder === folder);
  if (!m) { root.append(el("p", "empty", bundle ? "No such module." : "Loading…")); return; }
  setMeta(`${m.name} · G1-Mods`, pick(m, "summary"));
  const back = el("a", "back", "← All modules"); back.href = "#/modules"; root.append(back);

  const head = el("div", "mhead"); const l = el("div");
  const tags = el("div", "tags");
  tags.append(el("span", "pill " + m.kind, m.kind), el("span", "pill", typeTag(m)), el("span", "pill", "v" + m.version));
  if (m.category) tags.append(el("span", "pill", m.category));
  if (m.real_g1) tags.append(el("span", "pill warn", tx("not on a real G1 yet")));
  l.append(tags, el("h1", null, m.name), el("p", "lead", pick(m, "fullname")));
  head.append(l);
  const act = el("div", "cta");
  const go = el("a", "btn primary", "Build your OS →"); go.href = "#/builder"; act.append(go);
  const s = el("a", "btn", "Source ↗"); s.href = "https://github.com/animatek/G1-Mods/tree/main/modules/" + m.folder; s.target = "_blank"; s.rel = "noopener"; act.append(s);
  head.append(act); root.append(head);

  const lay = el("div", "mlayout"); root.append(lay);
  // left: the picture(s) and the text
  const left = el("div"); lay.append(left);
  const shot = el("div", "shot"); left.append(shot);
  if (m.images.length) {
    const big = el("img"); big.src = m.images[0]; big.alt = m.name + " panel"; shot.append(big);
    const caps = pick(m, "image_captions") || [];
    const cap = el("div", "cap"); cap.textContent = caps[0] || ""; cap.hidden = !caps[0]; shot.append(cap);
    if (m.images.length > 1) {
      const th = el("div", "thumbs");
      m.images.forEach((src, i) => {
        const t = el("img", i ? "" : "on"); t.src = src; t.alt = caps[i] || "";
        t.onclick = () => { big.src = src; cap.textContent = caps[i] || ""; cap.hidden = !caps[i];
          th.querySelectorAll("img").forEach((x) => x.classList.remove("on")); t.classList.add("on"); };
        th.append(t);
      });
      shot.append(th);
    }
  } else {
    const ph = el("div", "ph pfit"); ph.append(noPicture(m, 2)); shot.append(ph);
    shot.append(el("div", "cap", m.theme ? "The panel's layout, drawn from its theme. A capture from NME goes in modules/" + m.folder + "/images/panel.png."
      : "Panel picture coming. Add one as modules/" + m.folder + "/images/panel.png."));
  }
  if (m.video) {
    const v = el("div", "video");
    v.innerHTML = `<iframe src="${youtubeEmbed(m.video)}" title="${m.name} video" loading="lazy" allowfullscreen
      allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"></iframe>`;
    left.append(v);
  }
  const [about, aIn] = section("About", true);
  (pick(m, "about") ? paras(pick(m, "about")) : [el("p", null, pick(m, "summary"))]).forEach((p) => aIn.append(p));
  if (pick(m, "credits")) paras(pick(m, "credits")).forEach((p) => aIn.append(p));
  left.append(about);
  if (pick(m, "usage")) {
    const [u, uIn] = section("How to use it", true);
    const ol = el("ol"); (Array.isArray(pick(m, "usage")) ? pick(m, "usage") : [pick(m, "usage")]).forEach((t) => ol.append(el("li", null, t))); uIn.append(ol); left.append(u);
  }
  const [pt, ptIn] = section(`Ports & lights`, true);
  const cols = el("div", "portcols");
  cols.append(portList("Inputs", m.inputs || []), portList("Outputs", m.outputs || []));
  if ((m.lights || []).length) cols.append(portList("Lights", m.lights.map((x) => ({ name: x.name, signal: x.type }))));
  ptIn.append(cols); left.append(pt);
  if ((m.controls || []).length) {
    const [cs, csIn] = section(`Controls`, true);
    // What each control does is the module's own text (module.json, "controls"); the column is there when it says
    const does = (c) => (lang === "es" && c.about_es) || c.about;
    const said = m.controls.some(does);
    const t = el("table"); t.innerHTML = "<tr><th>Control</th><th>Range</th><th>Default</th><th>Shown as</th></tr>";
    if (said) t.querySelector("tr").append(el("th", null, "What it does"));
    for (const c of m.controls) {
      const r = el("tr"); r.append(el("td", "mono", c.name), el("td", "mono", rangeOf(c)), el("td", "mono", c.defaultValue ?? "0"), el("td", "mono", c.formatter || "—"));
      if (said) r.append(el("td", "does", does(c) || ""));
      t.append(r);
    }
    const w = el("div", "tablewrap"); w.append(t); csIn.append(w); left.append(cs);
  }
  if (pick(m, "notes")) { const [n, nIn] = section("Notes & limits", false); paras(pick(m, "notes")).forEach((p) => nIn.append(p)); left.append(n); }
  // Its licence whole, with the notices of the work it is written after: they go where the code goes
  const licence = m.has_licence && bundled(`modules/${m.folder}/LICENSE`);
  if (licence) { const [lc, lcIn] = section("Licence & notices", false); lcIn.append(el("pre", "licence", licence)); left.append(lc); }

  // right: the data sheet
  const right = el("div"); lay.append(right);
  const sheet = el("div", "panel"); right.append(sheet);
  sheet.append(el("h3", null, "Data sheet")); sheet.firstChild.style.marginTop = "0";
  const dl = el("dl", "fact");
  const row = (k, v) => { dl.append(el("dt", null, k), el("dd", null, v)); };
  row("Type", m.sub != null ? tx("%0, as variant %1 of %2", m.type, m.sub, m.frame) : String(m.type)); row("Kind", m.kind + (m.kind === "audio" ? " rate" : " rate")); row("Version", m.version);
  row("Author", m.author); if (m.based_on) row("Based on", m.based_on); row("Licence", m.licence);
  row(tx("Real G1"), m.real_g1 ? tx(pick(m, "real_g1")) : tx("Played on a real G1."));
  if (m.status) row("Status", pick(m, "status"));
  sheet.append(dl);
  const ld = m.load || {};
  const meters = [["cycles", "of a DSP's cycles"], ["prog-mem", "Program memory"], ["x-mem", "X memory"]].filter(([k]) => ld[k] != null);
  if (meters.length) {
    sheet.append(el("h3", null, "Load (as NME lists it)"));
    const g = el("div", "loads");
    for (const [k, label] of meters) {
      const v = parseFloat(ld[k]); const c = el("div", "load");
      c.innerHTML = "<b></b><span></span><i><u></u></i>";
      c.querySelector("b").textContent = k === "cycles" ? v + " %" : v; c.querySelector("span").textContent = label;
      c.querySelector("u").style.width = Math.min(100, k === "cycles" ? v : v * 100 / 6) + "%";   // cycles: of one DSP
      g.append(c);
    }
    sheet.append(g);
  }
  if ((m.patches || []).length) {
    sheet.append(el("h3", null, "Example patches"));
    const ul = el("ul");
    for (const p of m.patches) {
      const li = el("li"), a = el("a", null, p);
      a.href = `modules/${m.folder}/${p}`; a.download = p; li.append(a);    // make_bundle.py copies them there
      const note = (pick(m, "patch_notes") || {})[p];
      if (note) li.append(el("span", "pnote", " — " + note));
      ul.append(li);
    }
    sheet.append(ul);
    sheet.append(el("p", "cap", "Open them in Animatek NME, on a synth or G1-Emu with these modules."));
  }
  // neighbours
  const sorted = bundle.modules.slice().sort(byType);
  const i = sorted.indexOf(m), nav = el("div", "cta");
  for (const [o, label] of [[sorted[i - 1], "←"], [sorted[i + 1], "→"]]) if (o) {
    const a = el("a", "btn", label === "←" ? `← ${o.name}` : `${o.name} →`); a.href = "#/module/" + o.folder; nav.append(a);
  }
  right.append(nav);
  syncBuildUI();
}

// ---------- compare two modules side by side ----------
function compareCard(m) {
  const card = el("div", "mcard");
  const art = el("div", "art");
  if (m.images.length) {
    const img = el("img"); img.src = m.images[0]; img.alt = m.name + " panel";
    img.style = "width:100%;height:96px;object-fit:contain;display:block"; art.append(img);
  } else {
    const d = el("div", "pfit"); d.append(noPicture(m, 1)); art.append(d);
  }
  card.append(art);
  const body = el("div", "body");
  const head = el("div", "head");
  head.append(el("h3", null, m.name));
  const open = el("a", "open", "Page →"); open.href = "#/module/" + m.folder; head.append(open);
  body.append(head);
  const tags = el("div", "tags");
  tags.append(el("span", "pill " + m.kind, m.kind), el("span", "pill", typeTag(m)), el("span", "pill", "v" + m.version));
  body.append(tags, el("div", "sum", pick(m, "summary")));
  const ports = el("div", "portcols");
  ports.append(portList("Inputs", m.inputs || []), portList("Outputs", m.outputs || []));
  body.append(ports);
  if ((m.controls || []).length) {
    const tbl = el("table");
    tbl.innerHTML = "<tr><th>Control</th><th>Range</th><th>Default</th></tr>";
    for (const c of m.controls) {
      const r = el("tr"); r.append(el("td", "mono", c.name), el("td", "mono", rangeOf(c)), el("td", "mono", c.defaultValue ?? "0"));
      tbl.append(r);
    }
    const w = el("div", "tablewrap"); w.append(tbl); body.append(w);
  }
  card.append(body);
  return card;
}

function renderCompare() {
  if (!bundle) return;
  const selA = $("cmpA"), selB = $("cmpB");
  const sorted = bundle.modules.slice().sort(byType);
  if (!selA.options.length) {
    for (const m of sorted) selA.add(new Option(m.name, m.folder));
    for (const m of sorted) selB.add(new Option(m.name, m.folder));
    selB.selectedIndex = Math.min(1, sorted.length - 1);
  }
  for (const sel of [selA, selB]) for (const o of sel.options) {
    const mm = bundle.modules.find((x) => x.folder === o.value);
    if (mm) o.text = mm.sub != null ? tx("%0 · type %1 · variant %2", mm.name, mm.type, mm.sub) : tx("%0 · type %1", mm.name, mm.type);
  }
  const mA = bundle.modules.find((m) => m.folder === selA.value);
  const mB = bundle.modules.find((m) => m.folder === selB.value);
  const pa = $("cmpA_pane"), pb = $("cmpB_pane");
  pa.innerHTML = ""; pb.innerHTML = "";
  if (mA) pa.append(compareCard(mA));
  if (mB) pb.append(compareCard(mB));
}

function applyTheme(t) {
  try { localStorage.setItem("g1mods-theme", t); } catch (e) {}
  document.documentElement.dataset.theme = t;
  $("theme").title = $("theme").ariaLabel = tx(t === "dark" ? "Switch to light" : "Switch to dark");
}

window.addEventListener("hashchange", route);
$("q").addEventListener("input", () => {
  if (bundle && location.hash !== "#/modules") location.hash = "#/modules";
  if (bundle) renderLibrary();
});
$("theme").addEventListener("click", () => applyTheme(darkNow() ? "light" : "dark"));
$("lang").addEventListener("change", (e) => setLang(e.target.value));

// Called by lang.js when the language changes, to draw again what the code drew in the old one
function langChanged() {
  $("theme").title = $("theme").ariaLabel = tx(darkNow() ? "Switch to light" : "Switch to dark");
  if (!bundle) return;
  paintFigures();
  paintDownloads();
  renderFilters();
  renderLibrary();
  renderGuides();
  renderCompare();
  route();
  syncBuildUI();
  document.querySelectorAll(".status").forEach((e) => { if (e._said) status(e, ...e._said.slice(0, 2), ...e._said[2]); });
}
$("cmpA").addEventListener("change", renderCompare);
$("cmpB").addEventListener("change", renderCompare);
{
  let t = null;
  try { t = localStorage.getItem("g1mods-theme"); } catch (e) {}
  applyTheme(t === "light" || t === "dark" ? t : matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
}
renderLinks();
route();

// What the overview and the builder say that follows the library
function paintFigures() {
  if (!bundle) return;
  // Counted from the modules: a module has played on a real G1 unless its module.json says why not (real_g1).
  const real = bundle.modules.filter((m) => !m.real_g1).length, all = bundle.modules.length;
  $("sReal").textContent = `${real}/${all}`;
  $("riskNotice").innerHTML = tx("<strong>Experimental on a real G1.</strong> %0 of the %1 modules have played on a real G1 (a rack and a Key); each module's page says whether it has. The Key hangs at some of its starts with the build that has every module and the panel functions, and why is not known yet: until it is, wait before you put this build on yours. A modified OS may lose your patches and may leave your synth unusable. Recovery is not guaranteed. You use it entirely at your own risk. Try everything in G1-Emu first.", real, all);
  const free = bundle.free || [];
  $("freeNote").innerHTML = !free.length ? tx("Every type number is given, so a new module comes as a variant of a frame: one type, many modules, each with its own panel in NME. Where it stands, and the G2's modules still to port, is in <a href=\"https://github.com/animatek/G1-Mods/blob/main/PORTING.md\" target=\"_blank\" rel=\"noopener\">PORTING.md</a>.") : tx("%0 type numbers are still free (%1), so the catalogue grows by families: one type, several panels in NME. What is left of each module, and the G2's modules still to port, is in <a href=\"https://github.com/animatek/G1-Mods/blob/main/PORTING.md\" target=\"_blank\" rel=\"noopener\">PORTING.md</a>.", free.length, free.join(", "));
}

async function init() {
  bundle = await (await fetch("bundle.json")).json();
  $("navCount").textContent = bundle.modules.length;
  $("sMods").textContent = bundle.modules.length;
  paintFigures();
  renderModules();
  renderFilters();
  renderLibrary();
  renderGuides();
  renderCompare();
  route();
  syncBuildUI();
  refresh();
  py = await loadPyodide();
  for (const [path, b64] of Object.entries(bundle.files)) {
    const full = "/g1mods/" + path;
    py.FS.mkdirTree(full.slice(0, full.lastIndexOf("/")));
    py.FS.writeFile(full, Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)));
  }
  py.runPython(`
import sys
sys.path[:0] = ["/g1mods/tools", "/g1mods/web"]
import builder
`);
  pyReady();
  status($("buildStatus"), "The builder is ready.", "wait");
  refresh();
}

$("file").addEventListener("change", (e) => e.target.files[0] && pickRom(e.target.files[0]));
const drop = $("drop");
drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
drop.addEventListener("dragleave", () => drop.classList.remove("over"));
drop.addEventListener("drop", (e) => {
  e.preventDefault(); drop.classList.remove("over");
  if (e.dataTransfer.files[0]) pickRom(e.dataTransfer.files[0]);
});
// Nothing of the builder works until the risk is accepted: the steps are inert (no click, no keyboard,
// no drop) and dimmed until the box is ticked, and ticking it off locks them again.
function gate() {
  const on = $("agree").checked;
  $("gate").inert = !on;
  $("gate").classList.toggle("locked", !on);
  $("gateHint").hidden = on;
  canBuild();
}
$("agree").addEventListener("change", gate);
gate();
$("go").addEventListener("click", doBuild);
$("panelFx").addEventListener("change", refresh);
setLang(firstLang(), false);
init().catch((e) => status($("buildStatus"), "The builder did not load: %0", "bad", message(e)));
