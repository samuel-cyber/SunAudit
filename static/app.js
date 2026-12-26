/* SunAudit front end: Alpine state, SVG night chart, GSAP reveal. */
const REDUCED = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const STEPS = 96;            // 15-min steps from 19:30
const SUNRISE_IDX = 46;      // 07:00
const SUNSET_IDX = 92;       // 18:30
const CH = { W: 1000, H: 330, L: 46, R: 54, T: 18, B: 30 };

const ICONS = {
  fridge: '<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M6 10h12M9 5v2M9 13v3"/>',
  fans: '<circle cx="12" cy="12" r="1.6"/><path d="M12 10.4c-.6-3.6.4-7.4 3.2-7.4 2 0 2.4 3-3.2 7.4zM13.6 12c3.6-.6 7.4.4 7.4 3.2 0 2-3 2.4-7.4-3.2zM12 13.6c.6 3.6-.4 7.4-3.2 7.4-2 0-2.4-3 3.2-7.4zM10.4 12c-3.6.6-7.4-.4-7.4-3.2 0-2 3-2.4 7.4 3.2z"/>',
  tv: '<rect x="2.5" y="7" width="19" height="13" rx="2"/><path d="M8 2.5l4 4.5 4-4.5"/>',
  lights: '<path d="M9 18h6M10 21.5h4M12 2.5a6.5 6.5 0 0 0-3.8 11.8c.6.5 1 1.3 1 2.2v.5h5.6v-.5c0-.9.4-1.7 1-2.2A6.5 6.5 0 0 0 12 2.5z"/>',
  ac: '<path d="M12 2v20M3.3 7l17.4 10M3.3 17L20.7 7M9 4l3 2 3-2M9 20l3-2 3 2"/>',
  moon: '<path d="M20.5 13.2A8.5 8.5 0 1 1 10.8 3.5a6.6 6.6 0 0 0 9.7 9.7z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  upload: '<path d="M12 15V3.5M7 8.5l5-5 5 5M4 15v3.5A2.5 2.5 0 0 0 6.5 21h11a2.5 2.5 0 0 0 2.5-2.5V15"/>',
  copy: '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>',
  chat: '<path d="M21 11.5a8.5 8.5 0 0 1-12.6 7.4L3 20.5l1.6-5.2A8.5 8.5 0 1 1 21 11.5z"/>',
  check: '<path d="M4.5 12.5l5 5 10-11"/>',
  alert: '<path d="M12 3l9.5 17h-19L12 3z"/><path d="M12 10v4.5M12 17.5v.01"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  bolt: '<path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z"/>',
  scan: '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/>',
  list: '<path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01"/>',
  replay: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
  skip: '<path d="M5 4l10 8-10 8V4zM19 5v14"/>',
  printer: '<path d="M6 9V3h12v6M6 18H4a1 1 0 0 1-1-1v-6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v6a1 1 0 0 1-1 1h-2"/><rect x="6" y="14" width="12" height="7" rx="1"/>',
  wrench: '<path d="M14.7 6.3a4 4 0 0 0 5 5L21 13l-8 8-3-3 8-8-1.3-1.3a4 4 0 0 1-2-2.4zM9.3 17.7L5 22l-3-3 4.3-4.3"/>',
  share: '<circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="M8.2 10.8l7.6-4.5M8.2 13.2l7.6 4.5"/>',
  link: '<path d="M10 14a4.5 4.5 0 0 0 6.4 0l3.2-3.2a4.5 4.5 0 0 0-6.4-6.4L12 5.6M14 10a4.5 4.5 0 0 0-6.4 0l-3.2 3.2a4.5 4.5 0 0 0 6.4 6.4l1.2-1.2"/>',
  download: '<path d="M12 3.5V15M7 10l5 5 5-5M4 19.5h16"/>',
  battery: '<rect x="2" y="7" width="17" height="10" rx="2"/><path d="M22 11v2"/>',
  chevron: '<path d="M6 9l6 6 6-6"/>',
  fuel: '<path d="M4 21V5a2 2 0 0 1 2-2h7a2 2 0 0 1 2 2v16M3 21h13M15 9h2a2 2 0 0 1 2 2v6a1.5 1.5 0 0 0 3 0V8l-3-3"/><path d="M7 7h5v4H7z"/>',
  image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="M21 15l-5-5L5 21"/>',
};
function icon(name, cls = 'icon') { return `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ''}</svg>`; }
const appIcon = (a) => ICONS[a.key] ? a.key : (/fan/i.test(a.name) ? 'fans' : /tv/i.test(a.name) ? 'tv' : /fridge|freezer/i.test(a.name) ? 'fridge' : /ac\b|air/i.test(a.name) ? 'ac' : 'lights');

const KEY_FIELDS = [
  ['inverter_kva', 'Inverter', v => v + ' kVA'], ['system_voltage', 'System voltage', v => v + ' V'],
  ['inverter_surge_watts', 'Surge rating', v => fmtNum(v) + ' W'], ['pv_max_voc', 'Max PV input', v => v + ' V'],
  ['mppt_min_v', 'MPPT min', v => v + ' V'], ['mppt_max_v', 'MPPT max', v => v + ' V'],
  ['battery_count', 'Batteries', v => v + ' ×'], ['battery_voltage', 'Battery voltage', v => v + ' V'],
  ['battery_ah', 'Battery capacity', v => v + ' Ah'], ['battery_chemistry', 'Chemistry', v => v === 'lifepo4' ? 'LiFePO4' : 'Tubular'],
  ['battery_model', 'Battery model', v => v], ['panel_count', 'Panels', v => v + ' ×'],
  ['panel_watts', 'Panel rating', v => v + ' W'], ['panel_voc', 'Panel Voc', v => v + ' V'],
  ['panels_in_series', 'In series', v => v + ' per string'], ['price_naira', 'Price', v => '₦' + fmtNum(v)],
];
const SPEC_LABELS = { inverter_kva: 'Inverter kVA', inverter_watts: 'Inverter W', inverter_surge_watts: 'Inverter surge W', system_voltage: 'System voltage V', pv_max_voc: 'Max PV voltage V', mppt_min_v: 'MPPT min V', mppt_max_v: 'MPPT max V', mppt_max_input_current_a: 'MPPT max current A', max_pv_power_w: 'Max PV power W', battery_count: 'Batteries', battery_voltage: 'Battery V', battery_ah: 'Battery Ah', battery_chemistry: 'Battery chemistry', battery_dod_max: 'Battery max DoD', battery_model: 'Battery model', panel_count: 'Panels', panel_watts: 'Panel W', panel_voc: 'Panel Voc V', panel_vmp: 'Panel Vmp V', panel_isc: 'Panel Isc A', panels_in_series: 'Panels in series', price_naira: 'Price ₦', promise_text: 'Promise', warranty_text: 'Warranty' };

function fmtNum(v) { return typeof v === 'number' ? v.toLocaleString('en-NG') : v; }
function esc(s) { return String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
function hourAt(idx) { return (19.5 + idx / 4) % 24; }
function clockAt(idx) { const m = Math.round((19.5 * 60 + idx * 15)) % 1440; return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); }
function idxOfClock(c) { if (!c) return null; const [h, m] = c.split(':').map(Number); let mins = h * 60 + m - 19.5 * 60; if (mins < 0) mins += 1440; return mins / 15; }
function isOn(a, h) { return a.hours.some(([s, e]) => s <= e ? (h >= s && h < e) : (h >= s || h < e)); }
function lerp(a, b, t) { return a + (b - a) * t; }
function xAt(i) { return CH.L + (i / STEPS) * (CH.W - CH.L - CH.R); }
function ySoc(v) { return CH.T + (1 - v / 100) * (CH.H - CH.T - CH.B); }
function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }

function sunaudit() {
  return {
    icon, appIcon, KEY_FIELDS, fmtNum, clockAt,
    demos: [], catalog: {}, apps: [], season: 'bright', location: 'lagos', site: 'home', places: [], sites: {}, market: null, paid: false,
    spec: null, quoteText: '', activeDemo: null, sampleReply: null,
    result: null, loading: false, error: '', replyText: '', replyResult: null,
    expanded: {}, working: {}, toastMsg: '', dragOver: false, imageName: '', imageData: null, imageMime: null,
    // reveal + night state
    phase: 'idle', t: 0, clipIdx: STEPS, lightsOff: false, stamped: false, clockText: '19:30', revealRunning: false,
    cv: { soc: [], best: [], pv: [], on: [] }, tl: null, scrubbing: false,

    async init() {
      const r = await fetch('/api/demos').then(r => r.json());
      this.demos = r.demos; this.catalog = r.appliances;
      this.places = r.places; this.sites = r.sites; this.market = r.market;
      this.loadSite('home');
      this.rerunDebounced = debounce(() => this.runAudit({ reveal: false }), 350);
      const hashed = this.loadFromHash();
      window.addEventListener('hashchange', () => this.loadFromHash());
      if (!hashed && new URLSearchParams(location.search).get('demo') === '1') this.runDemoMode();
    },

    /* ---------- where it goes and what it powers ---------- */
    loadSite(k) { this.site = k; const s = this.sites[k]; this.apps = s.apps.map(a => ({ ...JSON.parse(JSON.stringify(a)), enabled: s.selected.includes(a.key) })); },
    async setSite(k) { if (k === this.site) return; this.loadSite(k); this.replyResult = null; this.fix = null; if (this.result) await this.runAudit({ reveal: false }); },
    async setPlace(k) { if (k === this.location) return; this.location = k; this.replyResult = null; this.fix = null; if (this.result) await this.runAudit({ reveal: false }); },
    placeInfo() { return this.places.find(p => p.key === this.location) || null; },
    ccy() { return this.placeInfo()?.country === 'Nigeria' ? '₦' : ''; },
    seasonMonth(k) { return this.placeInfo()?.seasons[k].month || ''; },
    seasonText(k) { const p = this.placeInfo(); return p ? `${p.seasons[k].month} · ${p.seasons[k].sun_hours.toFixed(1)} sun h` : ''; },
    sunRatio() { const p = this.placeInfo(); return p ? p.seasons.bright.sun_hours / p.seasons.dim.sun_hours : 1; },
    yr() { return this.result.year.worst; },
    yearSvg() {
      const n = this.yr().nights, len = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
      const dark = this.yr().by_month; let out = '', d = 0;
      len.forEach((L, m) => {
        const y = m * 21 + 4;
        out += `<text x="0" y="${y + 13}" style="fill:#94a3b8;font-size:12px">${names[m]}</text>`;
        for (let i = 0; i < L; i++, d++) {
          const h = n[d], c = h === 0 ? 'rgba(251,191,36,.75)' : h <= 1 ? '#7f1d1d' : h <= 4 ? '#b91c1c' : '#ef4444';
          out += `<rect x="${36 + i * 18}" y="${y}" width="15" height="17" rx="3" fill="${c}"><title>${i + 1} ${names[m]}: ${h ? h + ' h without power' : 'power all night'}</title></rect>`;
        }
        out += `<text x="${638}" y="${y + 13}" text-anchor="end" style="fill:${dark[m] ? '#fca5a5' : '#64748b'};font-size:12px">${dark[m]}</text>`;
      });
      return out;
    },

    /* ---------- demo mode for screen recording: /?demo=1 ---------- */
    demoMode: false,
    async runDemoMode() {
      this.demoMode = true;
      const wait = (ms) => new Promise(r => setTimeout(r, ms));
      const scrollTo = (id, block = 'start') => document.getElementById(id)?.scrollIntoView({ behavior: REDUCED ? 'auto' : 'smooth', block });
      await wait(1800);
      this.loadDemo(this.demos[0]);
      while (this.loading) await wait(100);
      await wait(400);
      while (this.revealRunning) await wait(100);
      await wait(2600);
      scrollTo('year', 'center'); await wait(4200);
      scrollTo('fix', 'center'); await wait(1200);
      await this.findFix();
      await wait(3600);
      this.morphFix('after', 'dim'); await wait(2200);
      scrollTo('send', 'center'); await wait(1200);
      this.toast('Questions ready to send on WhatsApp');
      const el = document.getElementById('send');
      if (el && window.gsap && !REDUCED) gsap.fromTo(el, { boxShadow: '0 0 0 0 rgba(16,185,129,0)' }, { boxShadow: '0 0 0 3px rgba(16,185,129,0.6)', duration: 0.5, yoyo: true, repeat: 3 });
      this.demoMode = false;
    },
    selectedApps() { return this.apps.filter(a => a.enabled).map(({ enabled, ...a }) => a); },
    demoTeaser(d) { return { fails: 'Promises 24/7 light', missing: 'Leaves out the specs', passes: 'Does it right' }[d.id] || ''; },
    demoSub(d) { return { fails: '3.5 kVA · 2 × 200 Ah tubular · ₦3.1m', missing: '“5kva, 2 batteries, 4 panels” · ₦3.1m', passes: '5 kVA · 48 V LiFePO4 · 8 panels · ₦6.8m' }[d.id] || ''; },

    toast(msg) { this.toastMsg = msg; clearTimeout(this._tt); this._tt = setTimeout(() => this.toastMsg = '', 2200); },
    async post(url, body) {
      const res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || 'Something went wrong. Please try again.');
      return data;
    },

    loadDemo(d) {
      this.activeDemo = d.id; this.quoteText = d.text; this.spec = JSON.parse(JSON.stringify(d.spec));
      this.sampleReply = d.reply; this.replyText = ''; this.replyResult = null; this.error = '';
      this.runAudit({ reveal: true });
    },
    /* ---------- screenshot input ---------- */
    onDrop(e) {
      this.dragOver = false;
      const f = [...(e.dataTransfer.files || [])].find(f => /image\/(png|jpeg)/.test(f.type));
      if (f) return this.onFile(f);
      const txt = e.dataTransfer.getData('text');
      if (txt) this.quoteText = txt;
    },
    onPaste(e) {
      const item = [...(e.clipboardData?.items || [])].find(i => /image\/(png|jpeg)/.test(i.type));
      if (item) { e.preventDefault(); this.onFile(item.getAsFile()); }
    },
    onFile(f) {
      if (!f) return;
      if (!/image\/(png|jpeg)/.test(f.type)) { this.error = 'Please use a PNG or JPG screenshot.'; return; }
      if (f.size > 8 * 1024 * 1024) { this.error = 'That image is over 8 MB. Try a smaller screenshot.'; return; }
      const rd = new FileReader();
      rd.onload = () => { this.imageData = String(rd.result).split(',')[1]; this.imageMime = f.type; this.imageName = f.name || 'Pasted screenshot'; this.activeDemo = null; this.error = ''; this.toast('Screenshot ready. Press Audit.'); };
      rd.readAsDataURL(f);
    },
    clearImage() { this.imageData = null; this.imageMime = null; this.imageName = ''; },
    async auditPasted() {
      const demo = this.demos.find(d => d.id === this.activeDemo);
      if (demo && demo.text === this.quoteText && !this.imageData) return this.runAudit({ reveal: true });
      if (!this.quoteText.trim() && !this.imageData) { this.error = 'Paste a quote or add a screenshot first, or pick a sample quote.'; return; }
      this.loading = true; this.error = ''; this.activeDemo = null; this.sampleReply = null; this.replyResult = null;
      try {
        const r = await this.post('/api/extract', { text: this.quoteText, image_base64: this.imageData, image_mime: this.imageMime });
        this.spec = r.spec;
        await this.runAudit({ reveal: true });
        if (r.reader === 'basic') this.toast('Gemini was slow, so the built-in reader was used. Check the values it found.');
      } catch (e) { this.error = e.message; }
      this.loading = false;
    },
    async runAudit({ reveal = false } = {}) {
      if (!this.spec) return;
      this.loading = true; this.error = ''; this.fix = null;
      try {
        const r = await this.post('/api/audit', { spec: this.spec, appliances: this.selectedApps(), season: this.season, location: this.location });
        this.applyResult(r, reveal);
      } catch (e) { this.error = e.message; }
      this.loading = false;
    },
    applyResult(r, reveal) {
      const first = !this.result;
      this.result = r;
      const keep = this.expanded;
      this.expanded = {};
      r.findings.forEach(f => { this.expanded[f.id] = reveal ? f.status === 'fail' : !!keep[f.id]; });
      this.$nextTick(() => {
        if (reveal || first) { this.setCurve(r, false); this.playReveal(); }
        else { this.setCurve(r, true); this.t = this.endIdx(); this.clipIdx = STEPS; this.clockText = clockAt(this.t); }
      });
    },

    /* ---------- curve data ---------- */
    target(r) {
      const c = r.chart;
      return { soc: c.worst.map(p => p.soc_percent), best: c.best ? c.best.map(p => p.soc_percent) : c.worst.map(p => p.soc_percent),
        pv: c.worst.map(p => p.pv_w), on: c.worst.map(p => p.power_on) };
    },
    setCurve(r, morph) {
      const tgt = this.target(r);
      if (!morph || REDUCED || !this.cv.soc.length || !window.gsap) { this.cv = tgt; return; }
      const from = JSON.parse(JSON.stringify(this.cv));
      const st = { k: 0 };
      this.cv.on = tgt.on;
      gsap.to(st, { k: 1, duration: 0.7, ease: 'power2.inOut', onUpdate: () => {
        this.cv = { soc: tgt.soc.map((v, i) => lerp(from.soc[i] ?? v, v, st.k)), best: tgt.best.map((v, i) => lerp(from.best[i] ?? v, v, st.k)),
          pv: tgt.pv.map((v, i) => lerp(from.pv[i] ?? v, v, st.k)), on: tgt.on };
      } });
    },
    pvScale() {
      const m = Math.max(1, ...this.cv.pv);
      return m * (this.season === 'dim' ? this.sunRatio() : 1) * 1.12;
    },
    socPath(arr) { return (arr || this.cv.soc).map((v, i) => (i ? 'L' : 'M') + xAt(i).toFixed(1) + ' ' + ySoc(v).toFixed(1)).join(' '); },
    offPath(s0, on0) {
      let d = '';
      const s = s0 || this.cv.soc, on = on0 || this.cv.on;
      for (let i = 1; i < s.length; i++) if (!on[i]) d += `M${xAt(i - 1).toFixed(1)} ${ySoc(s[i - 1]).toFixed(1)}L${xAt(i).toFixed(1)} ${ySoc(s[i]).toFixed(1)}`;
      return d;
    },
    pvPath() {
      const sc = this.pvScale(), base = CH.H - CH.B, top = CH.T;
      const pts = this.cv.pv.map((w, i) => `L${xAt(i).toFixed(1)} ${(base - (w / sc) * (base - top)).toFixed(1)}`).join('');
      return `M${xAt(0)} ${base}${pts}L${xAt(STEPS)} ${base}Z`;
    },
    hasBest() { return this.result && this.result.chart.best; },
    floorPct() {
      const r = this.result; if (!r) return null;
      const sc = r.scenarios.find(s => s.label === r.chart.worst_label) || r.scenarios[0];
      return sc ? Math.round(sc.battery.floor_wh / sc.battery.nameplate_wh * 100) : null;
    },
    offIdxs() {
      if (!this.result) return [];
      return this.result.scenarios.map(s => idxOfClock(s.first_off)).filter(i => i !== null && i < SUNRISE_IDX);
    },
    band() {
      const r = this.result;
      if (!r || r.scenarios.length < 2) return null;
      const offs = this.offIdxs(); if (!offs.length) return null;
      const lo = Math.min(...offs);
      const hi = offs.length === r.scenarios.length ? Math.max(...offs) : SUNRISE_IDX;
      return { x: xAt(lo), w: Math.max(4, xAt(hi) - xAt(lo)), lo, hi };
    },
    xTicks() { return [20, 0, 4, 8, 12, 16].map(h => { const i = ((h - 19.5 + 24) % 24) * 4; return { x: xAt(i), label: String(h).padStart(2, '0') + ':00' }; }); },
    xAt, ySoc, CH, STEPS,
    axisSvg() {
      let s = '';
      [0, 50, 100].forEach(v => { s += `<line class="grid" x1="${xAt(0)}" x2="${xAt(STEPS)}" y1="${ySoc(v)}" y2="${ySoc(v)}"/><text x="${xAt(0) - 8}" y="${ySoc(v) + 4}" text-anchor="end">${v}%</text>`; });
      this.xTicks().forEach(tk => { s += `<text x="${tk.x}" y="${CH.H - 8}" text-anchor="middle">${tk.label}</text>`; });
      s += `<text x="${xAt(STEPS) + 6}" y="${CH.T + 10}" style="fill:#d6a64a">Solar</text>`;
      return s;
    },

    /* ---------- night stage readouts ---------- */
    socAt(idx) { const s = this.cv.soc; if (!s.length) return 100; const i = Math.min(Math.floor(idx), s.length - 1), f = idx - i; return lerp(s[i], s[Math.min(i + 1, s.length - 1)], f); },
    powerOnAt(idx) { const on = this.cv.on; if (!on.length) return true; return on[Math.min(Math.ceil(idx), on.length - 1)] !== false; },
    appOn(a) { return !this.lightsOff && this.powerOnAt(this.t) && isOn(a, hourAt(this.t)); },
    dayness() { const h = hourAt(this.t); if (h >= 8 && h < 17.5) return 1; if (h >= 6.5 && h < 8) return (h - 6.5) / 1.5; if (h >= 17.5 && h < 19) return 1 - (h - 17.5) / 1.5; return 0; },
    bodyPos() {
      const h = hourAt(this.t); let p, kind;
      if (h >= 7 && h <= 18.5) { p = (h - 7) / 11.5; kind = 'sun'; } else { const hs = (h - 19.5 + 24) % 24; p = Math.min(1, hs / 11.5); kind = 'moon'; }
      return { x: 6 + 88 * p, y: 88 - 70 * Math.sin(Math.PI * p), kind };
    },
    sunStrength() { return this.result ? (this.season === 'dim' ? Math.max(0.35, 1 / this.sunRatio()) : 1) : 1; },
    gaugeColor() { const s = this.socAt(this.t), f = this.floorPct() ?? 0; if (!this.powerOnAt(this.t) || s <= f + 0.5) return 'var(--fail)'; if (s < f + 15) return 'var(--warn)'; return 'var(--pass)'; },
    endIdx() {
      const r = this.result; if (!r) return 0;
      const mode = this.mode();
      if (mode === 'out') return Math.min(...this.offIdxs());
      if (mode === 'range') return Math.min(...this.offIdxs());
      const s = this.cv.soc; for (let i = SUNRISE_IDX; i <= SUNSET_IDX; i++) if (s[i] >= 99.5) return i;
      return SUNRISE_IDX + 8;
    },
    mode() {
      const r = this.result; if (!r) return 'dawn';
      const rt = r.findings.find(f => f.id === 'runtime');
      if (rt && rt.status === 'fail' && this.offIdxs().length) return 'out';
      if (rt && rt.status === 'unverified' && this.offIdxs().length) return 'range';
      return 'dawn';
    },
    verdictKey() { const v = this.result && this.result.verdict; return v === 'FAILS' ? 'fail' : v === 'UNVERIFIED' ? 'warn' : 'pass'; },
    verdictWord() { const v = this.result.verdict; return v === 'FAILS' ? 'Fails.' : v === 'UNVERIFIED' ? 'Unverified.' : 'Passes.'; },
    phaseText() { return { scan: 'Reading the quote…', night: 'Playing the night…', idle: '' }[this.phase] || ''; },
    metric(name) {
      const r = this.result; if (!r) return 0;
      const w = r.scenarios.reduce((a, s) => (idxOfClock(s.first_off) ?? 999) < (idxOfClock(a.first_off) ?? 999) ? s : a, r.scenarios[0]);
      if (name === 'hours') return w.hours_without_power;
      if (name === 'dark') return this.yr().dark_nights;
      if (name === 'low') return Math.round(Math.min(...this.target(r).soc));
      if (name === 'fails') return r.findings.filter(f => f.status === 'fail').length;
      if (name === 'missing') return r.missing_critical.length;
      return 0;
    },

    /* ---------- quote scan ---------- */
    quoteHtml() {
      const text = this.quoteText || '';
      const spec = this.result ? this.result.spec : this.spec;
      if (!spec) return esc(text);
      const snips = [...new Set(Object.values(spec).filter(f => f && f.snippet && f.source === 'quote').map(f => f.snippet))];
      const spans = [];
      snips.forEach(s => { const i = text.indexOf(s); if (i >= 0) spans.push([i, i + s.length]); });
      spans.sort((a, b) => a[0] - b[0]);
      let out = '', pos = 0, n = 0;
      spans.forEach(([a, b]) => { if (a < pos) return; out += esc(text.slice(pos, a)) + `<mark data-n="${n++}">` + esc(text.slice(a, b)) + '</mark>'; pos = b; });
      return out + esc(text.slice(pos));
    },
    fieldChips() {
      const spec = this.result.spec;
      return KEY_FIELDS.map(([k, label, f]) => {
        const fld = spec[k] || {}; const known = fld.value !== null && fld.value !== undefined && fld.value !== '';
        return { k, label, text: known ? f(fld.value) : "vendor didn't say", cls: !known ? 'missing' : (fld.source === 'assumed' ? 'assumed' : 'stated'), src: fld.source };
      });
    },

    /* ---------- the reveal ---------- */
    killReveal() { if (this.tl) { this.tl.kill(); this.tl = null; } if (window.gsap) gsap.set('#lightsout', { opacity: 0 }); this.lightsOff = false; },
    finalState() {
      // No animation library (or reduced motion without GSAP): show the end state directly.
      this.t = this.endIdx(); this.clipIdx = STEPS; this.clockText = clockAt(this.t);
      this.lightsOff = this.mode() === 'out'; this.stamped = true; this.revealRunning = false; this.phase = 'idle';
      document.querySelectorAll('.quote-text mark').forEach(m => m.classList.add('lit'));
      const s = document.getElementById('promise-strike'); if (s && this.result.verdict === 'FAILS') s.style.setProperty('--s', 1);
    },
    playReveal() {
      this.killReveal();
      if (!window.gsap) return this.finalState();
      const mode = this.mode(), end = this.endIdx();
      const root = document.getElementById('results');
      if (root && !this._scrolled) { root.scrollIntoView({ behavior: REDUCED ? 'auto' : 'smooth', block: 'start' }); }
      this.stamped = false; this.revealRunning = true;
      const q = (s) => document.querySelectorAll(s);
      const st = { t: 0, clip: 0 };
      const sync = () => { this.t = st.t; this.clipIdx = st.clip; this.clockText = clockAt(st.t); };
      const tl = gsap.timeline({ onComplete: () => { this.revealRunning = false; this.phase = 'idle'; } });
      this.tl = tl;
      gsap.set(q('.reveal-finding'), { opacity: 0, y: 16 });
      gsap.set('#verdict-body', { opacity: 0 });
      gsap.set('#promise-strike', { '--s': 0 });
      gsap.set(q('.field-chip'), { opacity: 0, y: 6 });
      q('.quote-text mark').forEach(m => m.classList.remove('lit'));
      sync();

      // 1. scanning
      tl.call(() => { this.phase = 'scan'; this.lightsOff = false; });
      const marks = [...q('.quote-text mark')];
      marks.forEach((m, i) => tl.call(() => m.classList.add('lit'), null, 0.05 + i * 0.05));
      tl.to(q('.field-chip'), { opacity: 1, y: 0, duration: 0.25, stagger: 0.035, ease: 'power2.out' }, 0.1);

      // 2. the night plays
      const nightStart = 1.05;
      const speed = 3.0 / STEPS; // seconds per step for the full day
      tl.call(() => { this.phase = 'night'; }, null, nightStart);
      tl.to(st, { t: end, clip: end, duration: Math.max(0.8, end * speed), ease: 'none', onUpdate: sync }, nightStart);

      if (mode === 'out') {
        // 3. lights out
        tl.call(() => { this.lightsOff = true; });
        tl.to('#lightsout', { keyframes: [{ opacity: 0.85, duration: 0.06 }, { opacity: 0.15, duration: 0.06 }, { opacity: 0.92, duration: 0.07 }, { opacity: 0.3, duration: 0.05 }, { opacity: 0.96, duration: 0.08 }], ease: 'none' });
        tl.to('#lightsout', { opacity: 0, duration: 0.45, ease: 'power2.out' }, '+=0.45');
        tl.to(st, { clip: STEPS, duration: 0.5, ease: 'power1.inOut', onUpdate: sync }, '<');
      } else if (mode === 'range') {
        const b = this.band();
        tl.to(st, { clip: STEPS, duration: 0.5, ease: 'power1.inOut', onUpdate: sync });
        tl.call(() => {
          if (!b) return;
          const lo = clockAt(b.lo), hi = b.hi >= SUNRISE_IDX ? '07:00+' : clockAt(b.hi);
          let k = 0;
          this._waver = setInterval(() => { this.clockText = (k++ % 2) ? hi : lo; if (k > 7) { clearInterval(this._waver); this.clockText = lo + '–' + hi; } }, 160);
        });
      } else {
        tl.to(st, { clip: STEPS, duration: 0.5, ease: 'power1.inOut', onUpdate: sync });
      }

      // 4. verdict stamp
      tl.call(() => { this.stamped = true; });
      tl.fromTo('#verdict-body', { opacity: 0, scale: 1.12 }, { opacity: 1, scale: 1, duration: 0.45, ease: 'back.out(2)' });
      tl.to('#promise-strike', { '--s': this.result.verdict === 'FAILS' ? 1 : 0, duration: 0.35, ease: 'power2.out' }, '-=0.1');
      tl.add(() => this.countUp(), '<');
      tl.to(q('.reveal-finding'), { opacity: 1, y: 0, duration: 0.35, stagger: 0.05, ease: 'power2.out' }, '-=0.2');
      if (mode === 'dawn' && this.result.verdict === 'PASSES STATED REQUIREMENTS') {
        tl.fromTo('#night-card', { boxShadow: '0 0 0px rgba(16,185,129,0)' }, { boxShadow: '0 0 90px -20px rgba(16,185,129,0.65)', duration: 0.6, yoyo: true, repeat: 1 }, '<');
      }
      if (this.demoMode) tl.timeScale(0.7);
      if (REDUCED) tl.progress(1);
    },
    skipReveal() { if (this.tl) { this.tl.progress(1); } clearInterval(this._waver); },
    replay() { clearInterval(this._waver); this.setCurve(this.result, false); this.$nextTick(() => this.playReveal()); },
    countUp() {
      document.querySelectorAll('[data-count]').forEach(el => {
        const to = parseFloat(el.dataset.count), dec = parseInt(el.dataset.dec || '0', 10), o = { v: 0 };
        if (REDUCED) { el.textContent = to.toFixed(dec); return; }
        gsap.to(o, { v: to, duration: 0.9, ease: 'power2.out', onUpdate: () => el.textContent = o.v.toFixed(dec) });
      });
    },

    /* ---------- scrubbing ---------- */
    scrubFromEvent(e) {
      const svg = e.currentTarget.closest('svg') || e.currentTarget;
      const r = svg.getBoundingClientRect();
      const px = ((e.touches ? e.touches[0].clientX : e.clientX) - r.left) / r.width * CH.W;
      const idx = Math.max(0, Math.min(STEPS, (px - CH.L) / (CH.W - CH.L - CH.R) * STEPS));
      this.t = idx; this.clockText = clockAt(idx); this.lightsOff = false;
    },
    scrubStart(e) {
      if (this.revealRunning) this.skipReveal();
      clearInterval(this._waver);
      this.scrubbing = true; this.scrubFromEvent(e);
      e.currentTarget.setPointerCapture && e.pointerId !== undefined && e.currentTarget.setPointerCapture(e.pointerId);
    },
    scrubMove(e) { if (this.scrubbing) this.scrubFromEvent(e); },
    scrubEnd() { this.scrubbing = false; },
    scrubKey(e) {
      const step = e.shiftKey ? 4 : 1;
      if (e.key === 'ArrowRight') this.t = Math.min(STEPS, Math.round(this.t) + step);
      else if (e.key === 'ArrowLeft') this.t = Math.max(0, Math.round(this.t) - step);
      else if (e.key === 'Home') this.t = 0; else if (e.key === 'End') this.t = STEPS; else return;
      e.preventDefault(); this.clockText = clockAt(this.t); this.lightsOff = false;
    },
    readout() {
      const r = this.result; if (!r) return null;
      const i = Math.min(STEPS, Math.max(0, Math.round(this.t))), pt = r.chart.worst[i] || {};
      const h = hourAt(Math.max(0, i - 1));
      const on = this.powerOnAt(i);
      return { time: clockAt(i), soc: Math.round(this.socAt(i)), pvIn: Math.round(this.cv.pv[i] || 0), out: on ? (pt.load_w || 0) : 0, demand: pt.load_w || 0, on,
        apps: this.selectedApps().filter(a => isOn(a, h)).map(a => a.name) };
    },

    /* ---------- appliance builder ---------- */
    fmtHour(h) { h = ((h % 24) + 24) % 24; const hh = Math.floor(h), mm = Math.round((h - hh) * 60); return String(hh).padStart(2, '0') + ':' + String(mm).padStart(2, '0'); },
    appRange(a) { const [s, e] = a.hours[0] || [0, 24]; if (s === 0 && e === 24) return 'All day'; return this.fmtHour(s) + ' – ' + this.fmtHour(e) + (s > e ? ' (overnight)' : ''); },
    editApp(a, field, value) {
      const v = parseFloat(value);
      if (field === 'watts') { if (!(v > 0)) return; a.running_w = Math.min(5000, v); }
      if (field === 'start') a.hours = [[v, a.hours[0][1]]];
      if (field === 'end') a.hours = [[a.hours[0][0], v]];
      a.source = 'user'; a.enabled = true; this.replyResult = null; this.rerunDebounced();
    },
    dutyText(a) { return a.duty_cycle < 1 ? Math.round(a.duty_cycle * 100) + '% duty' : 'Always on'; },

    /* ---------- controls ---------- */
    toggleApp(a) { a.enabled = !a.enabled; this.replyResult = null; this.rerunDebounced(); },
    async setSeason(s) {
      if (this.season === s) return;
      this.season = s; this.replyResult = null;
      await this.runAudit({ reveal: false });
      // show midday so the change in the sun's strength is visible
      const st = { t: this.t };
      if (window.gsap && !REDUCED) gsap.to(st, { t: 66, duration: 0.8, ease: 'power2.inOut', onUpdate: () => { this.t = st.t; this.clockText = clockAt(st.t); } });
      else { this.t = 66; this.clockText = clockAt(66); }
    },
    toggleFinding(id) { this.expanded[id] = !this.expanded[id]; },

    /* ---------- vendor loop ---------- */
    async sendReply() {
      if (!this.spec) { this.error = 'Audit a quote first.'; return; }
      if (!this.replyText.trim()) { this.error = "Paste the vendor's reply first."; return; }
      this.loading = true; this.error = '';
      try {
        const r = await this.post('/api/vendor-reply', { spec: this.spec, reply_text: this.replyText, appliances: this.selectedApps(), season: this.season, location: this.location });
        this.replyResult = r; this.spec = r.new_spec;
        this.applyResult(r.audit_after, true);
      } catch (e) { this.error = e.message; }
      this.loading = false;
    },
    resolvedByReply() {
      if (!this.replyResult) return [];
      const before = Object.fromEntries(this.replyResult.audit_before.findings.map(f => [f.id, f]));
      return this.replyResult.audit_after.findings
        .filter(f => before[f.id] && before[f.id].status !== f.status && before[f.id].status === 'unverified')
        .map(f => `${f.title}: now ${f.status === 'unverified' ? 'unverified' : f.status}`);
    },
    vendorMessage() {
      const r = this.result; if (!r) return '';
      if (this.paid) return this.complaintMessage();
      const qs = (r.questions || []).map((q, i) => `${i + 1}. ${q.question}`);
      const fails = r.findings.filter(f => f.status === 'fail' && f.id !== 'runtime').map(f => `- ${f.title}`);
      const price = r.spec.price_naira?.value ? ` (₦${fmtNum(r.spec.price_naira.value)})` : '';
      let m = `Good day. Thank you for the solar quote${price}. Before I pay the deposit, could you please help me confirm a few things?`;
      if (qs.length) m += `\n\n${qs.join('\n')}`;
      if (fails.length) m += `\n\nI also had the quote checked, and these points need explaining:\n${fails.join('\n')}`;
      const rt = r.findings.find(f => f.id === 'runtime');
      if (rt && rt.status !== 'pass') m += `\n\nThe check also suggests: ${r.headline.toLowerCase().startsWith('power') ? r.headline : rt.title}, with the loads I plan to run.`;
      return m + `\n\nThank you. I'll be ready to proceed once these are clear.`;
    },
    complaintMessage() {
      const r = this.result, y = r.year, sure = (y.best || y.worst).dark_nights;
      const price = r.spec.price_naira?.value ? ` for ₦${fmtNum(r.spec.price_naira.value)}` : '';
      const promise = r.promise ? ` You told me it would give “${r.promise}”.` : '';
      const fails = r.findings.filter(f => f.status === 'fail' && f.id !== 'runtime').map(f => `- ${f.title}`);
      let m = `Good day. I bought the solar system in your quote${price}.${promise}`;
      if (sure) m += ` An engineering check of your own figures shows it cannot do that: with the loads I run, power goes off on about ${sure} nights a year without grid supply.`;
      else m += ` It is not performing as promised, and I would like us to settle it.`;
      if (fails.length) m += `\n\nThe check also found:\n${fails.join('\n')}`;
      if (this.fix?.possible && !this.fix.already_passes) m += `\n\nThe smallest change that would correct it is: ${this.fix.label.toLowerCase()}.`;
      m += `\n\nPlease correct it, or refund me, and reply in writing with a date.`;
      if (this.ccy() === '₦') m += ` Under section 122 of the Federal Competition and Consumer Protection Act 2018, goods that prove unsuitable for the purpose a buyer told the seller about can be returned for a refund.`;
      return m + `\n\nI have the full audit report and can send it.`;
    },
    copyQuestions() { navigator.clipboard.writeText(this.vendorMessage()).then(() => this.toast('Message copied')); },
    waLink() { return 'https://wa.me/?text=' + encodeURIComponent(this.vendorMessage()); },

    /* ---------- opacity ---------- */
    ringDash(score) { const c = 2 * Math.PI * 52; return `${(c * score / 100).toFixed(1)} ${c.toFixed(1)}`; },
    opacityWord(s) { return s === 0 ? 'Fully disclosed' : s <= 25 ? 'Mostly disclosed' : s <= 50 ? 'Partly hidden' : 'Mostly hidden'; },

    /* ---------- find the fix ---------- */
    fix: null, fixSeason: 'bright', fixView: { soc: [], on: [] }, fixShowing: 'before', fixLoading: false,
    async findFix() {
      this.fixLoading = true; this.fix = null;
      try {
        const r = await this.post('/api/fix', { spec: this.spec, appliances: this.selectedApps(), season: this.season, location: this.location });
        this.fix = r; this.fixSeason = this.season;
        this.fixView = { soc: [...r.before[this.fixSeason].soc], on: [...r.before[this.fixSeason].on] }; this.fixShowing = 'before';
        this.$nextTick(() => { document.getElementById('fix')?.scrollIntoView({ behavior: REDUCED ? 'auto' : 'smooth', block: 'center' }); if (r.possible && !r.already_passes) setTimeout(() => this.morphFix('after'), 600); });
      } catch (e) { this.error = e.message; }
      this.fixLoading = false;
    },
    morphFix(which, season) {
      if (!this.fix || !this.fix.possible) return;
      if (season) this.fixSeason = season;
      const tgt = which === 'after' ? this.fix.after[this.fixSeason] : this.fix.before[this.fixSeason];
      this.fixShowing = which;
      const from = [...this.fixView.soc];
      if (!window.gsap || REDUCED || from.length !== tgt.soc.length) { this.fixView = { soc: [...tgt.soc], on: [...tgt.on] }; return; }
      const st = { k: 0 };
      gsap.to(st, { k: 1, duration: 0.9, ease: 'power3.inOut', onUpdate: () => { this.fixView = { soc: tgt.soc.map((v, i) => lerp(from[i], v, st.k)), on: st.k > 0.5 ? tgt.on : this.fixView.on }; } });
    },
    fixPowerOff() { const f = this.fix; if (!f || !f.possible) return ''; return (this.fixShowing === 'after' ? f.after : f.before)[this.fixSeason].power_off; },
    applyFix() {
      if (!this.fix?.spec_after) return;
      this.spec = JSON.parse(JSON.stringify(this.fix.spec_after)); this.fix = null; this.replyResult = null;
      this.toast('Fix applied. Re-running the night.');
      this.runAudit({ reveal: true }).then(() => { if (window.confetti && !REDUCED && this.result?.verdict !== 'FAILS') confetti({ particleCount: 70, spread: 60, origin: { y: 0.3 }, colors: ['#10B981', '#FBBF24', '#e2e8f0'] }); });
    },

    specRows() { const s = this.result.spec; return Object.keys(SPEC_LABELS).map(k => ({ key: k, label: SPEC_LABELS[k], ...s[k] })); },
    srcLabel(row) { return row.value === null || row.value === undefined ? 'not stated' : row.source.replace('_', ' '); },
    print() { window.print(); },

    /* ---------- generator comparison (all inputs editable; defaults are examples) ---------- */
    gen: { litres: 4, price: 1000, nights: 30, cycles: null, solarPrice: null },
    genBattery() {
      const r = this.result; if (!r) return null;
      const sc = r.scenarios.find(s => s.label === r.chart.worst_label) || r.scenarios[0];
      return sc ? sc.battery : null;
    },
    genCycles() { if (this.gen.cycles) return this.gen.cycles; const b = this.genBattery(); return b && b.chemistry === 'lifepo4' ? 4000 : 1500; },
    genSolarPrice() { return this.gen.solarPrice || this.result?.spec?.price_naira?.value || null; },
    genNightKwh() {
      const w = this.result?.chart?.worst || []; let wh = 0;
      for (let i = 1; i <= SUNRISE_IDX && i < w.length; i++) wh += (w[i].load_w || 0) * 0.25;
      return wh / 1000;
    },
    genCalc() {
      const g = this.gen, monthly = (+g.litres || 0) * (+g.price || 0) * (+g.nights || 0);
      const price = this.genSolarPrice(), b = this.genBattery();
      const usableKwh = b ? b.nameplate_wh * b.dod / 1000 : null;
      const kwhNight = this.genNightKwh();
      return {
        monthly, yearly: monthly * 12,
        payback: price && monthly ? price / monthly : null,
        genPerKwh: kwhNight && g.litres ? ((+g.litres) * (+g.price)) / kwhNight : null,
        solarPerKwh: price && usableKwh ? price / (usableKwh * this.genCycles()) : null,
        usableKwh, kwhNight,
      };
    },
    naira(v) { return v === null || v === undefined || !isFinite(v) ? '—' : '₦' + Math.round(v).toLocaleString('en-NG'); },

    /* ---------- share link (no database: inputs live in the URL hash) ---------- */
    shareState() {
      const spec = {};
      Object.entries(this.spec || {}).forEach(([k, f]) => { if (f && f.value !== null && f.value !== undefined) spec[k] = [f.value, f.source, f.snippet]; });
      return { v: 1, s: spec, z: this.season, l: this.location, k: this.site, d: this.activeDemo, q: (this.quoteText || '').slice(0, 2000),
        a: this.apps.map(a => [a.key, a.enabled ? 1 : 0, a.running_w, a.hours[0][0], a.hours[0][1], a.source === 'user' ? 1 : 0]) };
    },
    shareUrl() {
      const json = JSON.stringify(this.shareState());
      const b64 = btoa(unescape(encodeURIComponent(json))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
      return location.origin + location.pathname + '#a=' + b64;
    },
    loadFromHash() {
      const m = location.hash.match(/^#a=([\w-]+)/); if (!m) return false;
      try {
        let b = m[1].replace(/-/g, '+').replace(/_/g, '/'); while (b.length % 4) b += '=';
        const st = JSON.parse(decodeURIComponent(escape(atob(b))));
        const spec = {};
        Object.keys(SPEC_LABELS).forEach(k => { const f = st.s[k]; spec[k] = f ? { value: f[0], source: f[1], snippet: f[2] } : { value: null, source: 'quote', snippet: null }; });
        this.spec = spec; this.season = st.z === 'august' || st.z === 'dim' ? 'dim' : 'bright'; this.location = this.places.some(p => p.key === st.l) ? st.l : 'lagos'; if (this.sites[st.k]) this.loadSite(st.k); this.activeDemo = st.d || null; this.quoteText = st.q || '';
        const demo = this.demos.find(d => d.id === st.d); this.sampleReply = demo ? demo.reply : null;
        (st.a || []).forEach(([key, en, w, s, e, user]) => { const a = this.apps.find(x => x.key === key); if (a) { a.enabled = !!en; a.running_w = w; a.hours = [[s, e]]; if (user) a.source = 'user'; } });
        this.runAudit({ reveal: true });
        return true;
      } catch (e) { this.error = 'That share link could not be read.'; return false; }
    },
    copyLink() { navigator.clipboard.writeText(this.shareUrl()).then(() => this.toast('Share link copied')); },

    /* ---------- share card ---------- */
    shareOpen: false, cardWide: '', cardSquare: '',
    cardHeadline() {
      const r = this.result, rt = r.findings.find(f => f.id === 'runtime');
      const ampm = (c) => { const [h, m] = c.split(':').map(Number); return `${((h + 11) % 12) + 1}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`; };
      if (r.verdict === 'PASSES STATED REQUIREMENTS') return 'My solar quote passed';
      if (rt && rt.status === 'fail' && !this.offIdxs().length) return `My solar would go dark ${this.yr().dark_nights} nights a year`;
      if (rt && rt.status === 'fail') { const off = Math.min(...this.offIdxs()); return `My solar quote dies at ${ampm(clockAt(off))}`; }
      if (r.verdict === 'UNVERIFIED') return `My solar quote left out ${r.opacity.missing.length} of ${r.opacity.total} key specs`;
      return 'My solar quote failed its engineering check';
    },
    drawCard(w, h) {
      const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
      const g = cv.getContext('2d'), r = this.result, col = { fail: '#EF4444', warn: '#F59E0B', pass: '#10B981' }[this.verdictKey()];
      const bg = g.createLinearGradient(0, 0, 0, h); bg.addColorStop(0, '#03060f'); bg.addColorStop(1, '#0d1833'); g.fillStyle = bg; g.fillRect(0, 0, w, h);
      const glow = g.createRadialGradient(w * 0.85, h * 0.1, 0, w * 0.85, h * 0.1, w * 0.6); glow.addColorStop(0, col + '55'); glow.addColorStop(1, 'transparent'); g.fillStyle = glow; g.fillRect(0, 0, w, h);
      g.fillStyle = 'rgba(255,255,255,0.5)'; for (let i = 0; i < 60; i++) { const x = (i * 197) % w, y = (i * 113) % (h * 0.6); g.fillRect(x, y, i % 3 ? 1 : 2, i % 3 ? 1 : 2); }
      const pad = Math.round(w * 0.06), sq = h / w > 0.8;
      // brand
      g.fillStyle = '#FBBF24'; g.beginPath(); g.arc(pad + 16, pad + 16, 16, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#03060f'; g.beginPath(); g.arc(pad + 24, pad + 10, 14, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#e6ebf5'; g.font = '600 30px "Space Grotesk", sans-serif'; g.textBaseline = 'middle'; g.fillText('SunAudit', pad + 46, pad + 17);
      // verdict pill
      g.font = '700 22px "Space Grotesk", sans-serif'; const vt = r.verdict; const vw = g.measureText(vt).width + 32;
      g.fillStyle = col + '30'; g.strokeStyle = col; g.lineWidth = 2; g.beginPath(); if (g.roundRect) g.roundRect(w - pad - vw, pad, vw, 40, 20); else g.rect(w - pad - vw, pad, vw, 40); g.fill(); g.stroke();
      g.fillStyle = col; g.fillText(vt, w - pad - vw + 16, pad + 21);
      // headline
      const size = sq ? 76 : 64; g.font = `700 ${size}px "Space Grotesk", sans-serif`; g.fillStyle = '#ffffff'; g.textBaseline = 'alphabetic';
      const words = this.cardHeadline().split(' '), lines = []; let line = '';
      words.forEach(wd => { const t = line ? line + ' ' + wd : wd; if (g.measureText(t).width > w - pad * 2) { lines.push(line); line = wd; } else line = t; }); lines.push(line);
      let y = pad + (sq ? 180 : 140); lines.forEach(l => { g.fillText(l, pad, y); y += size * 1.08; });
      g.font = '500 26px Inter, sans-serif'; g.fillStyle = '#aab4c8';
      if (r.promise) { const pt = `The vendor promised “${r.promise}”.`; g.fillText(pt, pad, y + 6); }
      // mini curve
      const cx = pad, cw = w - pad * 2, ch = sq ? h * 0.3 : h * 0.26, cy = h - pad - 44 - ch;
      const soc = this.target(r).soc, on = this.target(r).on, X = i => cx + i / (soc.length - 1) * cw, Y = v => cy + (1 - v / 100) * ch;
      g.setLineDash([8, 8]); g.strokeStyle = 'rgba(148,163,184,0.6)'; g.lineWidth = 2; g.beginPath(); g.moveTo(cx, Y(100)); g.lineTo(cx + cw, Y(100)); g.stroke(); g.setLineDash([]);
      g.lineWidth = 5; g.lineJoin = 'round'; g.lineCap = 'round';
      for (let i = 1; i < soc.length; i++) { g.strokeStyle = on[i] ? '#10B981' : '#EF4444'; g.beginPath(); g.moveTo(X(i - 1), Y(soc[i - 1])); g.lineTo(X(i), Y(soc[i])); g.stroke(); }
      g.font = '500 20px Inter, sans-serif'; g.fillStyle = '#7c879e';
      g.fillText('19:30', cx, cy + ch + 30); g.textAlign = 'right'; g.fillText('19:30 next day', cx + cw, cy + ch + 30);
      g.textAlign = 'center'; g.fillText(location.host || 'sunaudit', w / 2, cy + ch + 30); g.textAlign = 'left';
      return cv.toDataURL('image/png');
    },
    async openShare() {
      if (document.fonts && document.fonts.ready) await document.fonts.ready;
      this.cardWide = this.drawCard(1200, 630); this.cardSquare = this.drawCard(1080, 1080); this.shareOpen = true;
      this.$nextTick(() => document.getElementById('share-close')?.focus());
    },
    downloadCard(which) {
      const a = document.createElement('a'); a.href = which === 'square' ? this.cardSquare : this.cardWide;
      a.download = `sunaudit-${this.verdictKey()}-${which}.png`; a.click(); this.toast('Image downloaded');
    },
    canShare() { return !!navigator.share; },
    async nativeShare() {
      try {
        const blob = await (await fetch(this.cardSquare)).blob();
        const file = new File([blob], 'sunaudit.png', { type: 'image/png' });
        const data = { title: 'SunAudit', text: this.cardHeadline() + '. Check yours before you pay.', url: this.shareUrl() };
        if (navigator.canShare && navigator.canShare({ files: [file] })) data.files = [file];
        await navigator.share(data);
      } catch (e) { if (e.name !== 'AbortError') this.toast('Sharing was not available. Try Download instead.'); }
    },
  };
}
