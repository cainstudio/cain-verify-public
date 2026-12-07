/* CAIN-42 · RSI live evidence portal — no dependencies, all client-side. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const ACC = "#00e5a0", ACC2 = "#39a0ff", WARN = "#ffb020", BAD = "#ff4d6d", DIM = "#7f93a6";
  const PALETTE = [ACC, ACC2, "#b48bff", WARN, "#ff7ab6", "#5ad1ff", "#9bd94a", BAD, "#d4b483", "#7f93a6"];
  const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let DATA = null;

  /* ---------------------------------------------------------------- canvas plumbing */
  function setup(cv) {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    const w = cv.clientWidth || 600, h = +(cv.getAttribute("height") || 260);
    cv.width = w * dpr; cv.height = h * dpr;
    cv.style.height = h + "px";
    const g = cv.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, w, h);
    return { g, w, h };
  }
  const fmt = (x, d = 3) => (x === null || x === undefined || Number.isNaN(x)) ? "—" : (+x).toFixed(d);
  const pct = x => (x === null || x === undefined) ? "—" : (100 * x).toFixed(0) + "%";

  function axes(g, w, h, pad, xmax, ymax, xlab, ylab) {
    g.strokeStyle = "#1d2a38"; g.lineWidth = 1; g.font = "10px ui-monospace,monospace";
    g.fillStyle = DIM;
    const { l, r, t, b } = pad;
    for (let i = 0; i <= 4; i++) {
      const y = t + (h - t - b) * i / 4;
      g.beginPath(); g.moveTo(l, y); g.lineTo(w - r, y); g.stroke();
      g.fillText((ymax * (1 - i / 4)).toFixed(2), 2, y + 3);
    }
    for (let i = 0; i <= xmax; i++) {
      const x = l + (w - l - r) * (i / xmax);
      g.strokeStyle = "#131d27"; g.beginPath(); g.moveTo(x, t); g.lineTo(x, h - b); g.stroke();
      g.fillStyle = DIM; g.fillText(String(i), x - 3, h - b + 13);
    }
    if (xlab) { g.fillStyle = DIM; g.fillText(xlab, w - r - 8, h - 2); }
  }

  function lineChart(cv, series, xlabels, opts = {}) {
    const { g, w, h } = setup(cv);
    const pad = { l: 34, r: 12, t: 10, b: 18 };
    const ymax = opts.ymax || Math.max(0.05, ...series.flatMap(s => s.data.filter(v => v != null))) * 1.15;
    const xmax = Math.max(1, (xlabels.length || series[0]?.data.length || 1) - 1);
    axes(g, w, h, pad, xmax, ymax);
    const X = i => pad.l + (w - pad.l - pad.r) * (i / xmax);
    const Y = v => pad.t + (h - pad.t - pad.b) * (1 - v / ymax);
    const t0 = performance.now();
    const draw = now => {
      const k = REDUCED ? 1 : Math.min(1, (now - t0) / 900);
      setup(cv); axes(g, w, h, pad, xmax, ymax);
      series.forEach(s => {
        const n = Math.max(1, Math.floor((s.data.length - 1) * k) + 1);
        g.strokeStyle = s.color; g.lineWidth = s.width || 2; g.beginPath();
        let started = false;
        for (let i = 0; i < n; i++) {
          const v = s.data[i]; if (v == null) continue;
          i === 0 || !started ? (g.moveTo(X(i), Y(v)), started = true) : g.lineTo(X(i), Y(v));
        }
        g.stroke();
        for (let i = 0; i < n; i++) {
          if (s.data[i] == null) continue;
          g.fillStyle = s.color; g.beginPath(); g.arc(X(i), Y(s.data[i]), 2.6, 0, 7); g.fill();
        }
      });
      if (k < 1) requestAnimationFrame(draw);
    };
    requestAnimationFrame(draw);
  }

  function barChart(cv, items, opts = {}) {
    const { g, w, h } = setup(cv);
    const pad = { l: 34, r: 12, t: 14, b: 46 };
    const ymax = opts.ymax || Math.max(0.05, ...items.map(i => (i.ci ? i.ci[1] : i.value))) * 1.12;
    axes(g, w, h, pad, 1, ymax);
    const bw = (w - pad.l - pad.r) / items.length;
    const Y = v => pad.t + (h - pad.t - pad.b) * (1 - v / ymax);
    items.forEach((it, i) => {
      const x = pad.l + bw * i + bw * 0.18, bwid = bw * 0.64;
      g.fillStyle = it.color || ACC;
      g.globalAlpha = it.dim ? 0.35 : 0.9;
      g.fillRect(x, Y(it.value), bwid, h - pad.b - Y(it.value));
      g.globalAlpha = 1;
      if (it.ci) {
        g.strokeStyle = it.color || ACC; g.lineWidth = 1.4; g.beginPath();
        const cx = x + bwid / 2;
        g.moveTo(cx, Y(it.ci[0])); g.lineTo(cx, Y(it.ci[1]));
        g.moveTo(cx - 4, Y(it.ci[0])); g.lineTo(cx + 4, Y(it.ci[0]));
        g.moveTo(cx - 4, Y(it.ci[1])); g.lineTo(cx + 4, Y(it.ci[1]));
        g.stroke();
      }
      g.save(); g.translate(x + bwid / 2, h - pad.b + 6); g.rotate(Math.PI / 3.2);
      g.fillStyle = DIM; g.font = "9px ui-monospace,monospace";
      g.fillText(it.label, 0, 0); g.restore();
    });
  }

  function scatter(cv, pts, opts = {}) {
    const { g, w, h } = setup(cv);
    const pad = { l: 40, r: 14, t: 12, b: 28 };
    const xs = pts.map(p => p.x), ys = pts.map(p => p.y);
    const xmax = Math.max(...xs, 1) * 1.15, ymax = Math.max(...ys, 0.01) * 1.2;
    axes(g, w, h, pad, 1, ymax);
    const X = v => pad.l + (w - pad.l - pad.r) * (v / xmax);
    const Y = v => pad.t + (h - pad.t - pad.b) * (1 - v / ymax);
    pts.forEach(p => {
      g.fillStyle = p.color || ACC; g.globalAlpha = .85;
      g.beginPath(); g.arc(X(p.x), Y(p.y), 4, 0, 7); g.fill();
      g.globalAlpha = 1; g.fillStyle = DIM; g.font = "9px ui-monospace,monospace";
      if (p.label) g.fillText(p.label, X(p.x) + 6, Y(p.y) + 3);
    });
    if (opts.xlabel) { g.fillStyle = DIM; g.font = "10px ui-monospace,monospace"; g.fillText(opts.xlabel, w - pad.r - 110, h - 4); }
  }

  function heatmap(cv, rows, cols, vals) {
    const { g, w, h } = setup(cv);
    const pad = { l: 92, r: 12, t: 22, b: 12 };
    const cw = (w - pad.l - pad.r) / cols.length, ch = (h - pad.t - pad.b) / rows.length;
    const max = Math.max(0.01, ...vals.flat());
    g.font = "10px ui-monospace,monospace";
    cols.forEach((c, j) => { g.fillStyle = DIM; g.fillText(c, pad.l + cw * j + 4, pad.t - 8); });
    rows.forEach((r, i) => {
      g.fillStyle = DIM; g.fillText(r.slice(0, 13), 4, pad.t + ch * i + ch / 2 + 3);
      cols.forEach((c, j) => {
        const v = vals[i][j] ?? 0, a = Math.min(1, v / max);
        g.fillStyle = `rgba(0,229,160,${0.08 + 0.82 * a})`;
        g.fillRect(pad.l + cw * j + 1, pad.t + ch * i + 1, cw - 2, ch - 2);
        g.fillStyle = a > .55 ? "#04140f" : "#cfe3f2";
        g.fillText(v.toFixed(2), pad.l + cw * j + cw / 2 - 14, pad.t + ch * i + ch / 2 + 3);
      });
    });
  }

  /* ---------------------------------------------------------------- hero animation */
  function hero() {
    const cv = $("#hero"); if (!cv) return;
    const g = cv.getContext("2d");
    let W, H, t = 0;
    const words = ["DISCOVER", "DIAGNOSE", "INVENT", "VALIDATE", "INHERIT", "TRANSFER", "IMPROVE", "REPEAT"];
    const resize = () => {
      const dpr = Math.min(devicePixelRatio || 1, 2);
      W = innerWidth; H = innerHeight; cv.width = W * dpr; cv.height = H * dpr;
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize(); addEventListener("resize", resize);
    const dots = Array.from({ length: 46 }, () => ({
      x: Math.random(), y: Math.random(), s: Math.random() * 1.6 + .3, v: .0004 + Math.random() * .0012
    }));
    const frame = () => {
      t += .006;
      g.clearRect(0, 0, W, H);
      const cx = W * .72, cy = H * .34, R = Math.min(W, H) * .26;
      dots.forEach(d => {
        d.y -= d.v; if (d.y < -.02) { d.y = 1.02; d.x = Math.random(); }
        g.fillStyle = `rgba(0,229,160,${.10 + .18 * Math.abs(Math.sin(t * 3 + d.x * 9))})`;
        g.beginPath(); g.arc(d.x * W, d.y * H, d.s, 0, 7); g.fill();
      });
      for (let ring = 0; ring < 3; ring++) {
        g.strokeStyle = `rgba(0,229,160,${.06 - ring * .012})`; g.lineWidth = 1;
        g.beginPath(); g.arc(cx, cy, R * (1 + ring * .22), 0, 7); g.stroke();
      }
      for (let k = 0; k < 5; k++) {
        const a = t * (k % 2 ? 1 : -1) * 1.2 + k * 1.3;
        const x = cx + Math.cos(a) * R, y = cy + Math.sin(a) * R;
        const grd = g.createRadialGradient(x, y, 0, x, y, 46);
        grd.addColorStop(0, "rgba(0,229,160,.22)"); grd.addColorStop(1, "rgba(0,229,160,0)");
        g.fillStyle = grd; g.beginPath(); g.arc(x, y, 46, 0, 7); g.fill();
        g.fillStyle = "#00e5a0"; g.beginPath(); g.arc(x, y, 2.4, 0, 7); g.fill();
        g.strokeStyle = "rgba(0,229,160,.18)"; g.beginPath(); g.moveTo(cx, cy); g.lineTo(x, y); g.stroke();
      }
      g.font = "8px ui-monospace,monospace"; g.fillStyle = "rgba(127,147,166,.55)";
      words.forEach((wd, i) => {
        const a = t * .5 + i * (Math.PI * 2 / words.length);
        const x = cx + Math.cos(a) * R * 1.22, y = cy + Math.sin(a) * R * 1.22;
        g.fillText(wd, x - g.measureText(wd).width / 2, y);
      });
      if (!REDUCED) requestAnimationFrame(frame);
    };
    frame();
  }

  /* ---------------------------------------------------------------- data binding */
  async function load() {
    try {
      const r = await fetch("data/evidence.json?t=" + Date.now(), { cache: "no-store" });
      DATA = await r.json();
    } catch (e) {
      DATA = { status_line: "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED", kpis: [], verdicts: [], arms: {}, contrasts: [] };
    }
    render();
  }

  function render() {
    $("#statusline").textContent = DATA.status_line;
    $("#lede").textContent = DATA.summary || "Live evidence for the recursive loop.";
    $("#genstamp").textContent = DATA.generated_at || "";
    renderKpis(); renderContrasts(); renderVerdicts(); renderCharts(); renderTable(); renderIntegrity();
  }

  function renderKpis() {
    const host = $("#kpis"); host.innerHTML = "";
    (DATA.kpis || []).forEach((k, i) => {
      const d = document.createElement("div"); d.className = "kpi";
      d.innerHTML = `<div class="v" data-v="${k.value}">0</div><div class="k">${k.label}</div>`;
      host.appendChild(d);
      const el = $(".v", d), target = +k.value, txt = k.text;
      if (txt) { el.textContent = txt; return; }
      const t0 = performance.now();
      const tick = now => {
        const p = REDUCED ? 1 : Math.min(1, (now - t0) / 800);
        el.textContent = Math.round(target * p).toLocaleString();
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
  }

  function renderContrasts() {
    const host = $("#contrast-list"); host.innerHTML = "";
    (DATA.contrasts || []).forEach(c => {
      const d = document.createElement("div"); d.className = "row";
      const secondary = c.role === "secondary_ungated";
      const tag = secondary ? "null" : (c.pass ? "pass" : "fail");
      const label = secondary ? "SECONDARY" : (c.pass ? "PASS" : "FAIL");
      const pm = c.p == null ? "—" : c.p.toExponential(1);
      const detail = secondary
        ? `<span class="d">${fmt(c.diff, 3)} · p=${pm} · ungated</span>`
        : `<span class="d">${fmt(c.diff, 3)} · p_holm=${c.p_holm == null ? "—" : c.p_holm.toExponential(1)}</span>`;
      d.innerHTML = `<span class="nm">${c.name}</span>${detail}<span class="tag ${tag}">${label}</span>`;
      host.appendChild(d);
    });
    if (!(DATA.contrasts || []).length) host.innerHTML = `<div class="note">Contrasts pending: confirmatory run in progress.</div>`;
  }

  function renderVerdicts() {
    const host = $("#verdicts"); host.innerHTML = "";
    (DATA.verdicts || []).forEach(v => {
      const d = document.createElement("div"); d.className = "vcard";
      d.innerHTML = `<div class="hd"><span class="ttl">${v.n}. ${v.name}</span>
        <span class="tag ${String(v.verdict).toLowerCase()}">${v.verdict}</span></div>
        <p>${v.note || ""}</p><p><code>${v.evidence || ""}</code></p>`;
      host.appendChild(d);
    });
  }

  function renderCharts() {
    const arms = DATA.arms || {};
    const gens = DATA.generation_labels || [0, 1, 2, 3, 4, 5];
    const series = Object.entries(arms).map(([name, a], i) => ({
      name, color: PALETTE[i % PALETTE.length], data: a.train_curve || [], width: name.startsWith("FULL") ? 3 : 1.6
    })).filter(s => s.data.length);
    if (series.length) {
      lineChart($("#chart-gen"), series, gens, { ymax: 1 });
      const lg = $("#legend-gen"); lg.innerHTML = series.map(s => `<span><i style="background:${s.color}"></i>${s.name.replaceAll("_", " ").toLowerCase()}</span>`).join("");
    }
    const late = Object.entries(arms).map(([name, a], i) => ({
      label: name.replaceAll("_", " ").slice(0, 12), value: a.late_success ?? 0,
      ci: a.late_ci, color: PALETTE[i % PALETTE.length], dim: !name.startsWith("FULL")
    }));
    if (late.length) barChart($("#chart-bars"), late, { ymax: 1 });
    const comp = Object.entries(arms).map(([name, a], i) => ({
      label: name.replaceAll("_", " ").slice(0, 12), value: (a.late_success ?? 0) - (a.early_success ?? 0),
      color: PALETTE[i % PALETTE.length], dim: !name.startsWith("FULL")
    }));
    if (comp.length) barChart($("#chart-compound"), comp);
    if (DATA.transfer_matrix) {
      heatmap($("#chart-matrix"), DATA.transfer_matrix.rows, DATA.transfer_matrix.cols, DATA.transfer_matrix.values);
    }
    if (DATA.headroom) {
      barChart($("#chart-headroom"), DATA.headroom.map((h, i) => ({
        label: h.ksr, value: h.value, color: h.value >= 0.1 ? ACC : BAD
      })), { ymax: Math.max(0.12, ...DATA.headroom.map(h => h.value)) * 1.2 });
    }
    if (DATA.invention) {
      barChart($("#chart-invent"), DATA.invention.map((d, i) => ({
        label: d.arm.replaceAll("_", " ").slice(0, 12), value: d.value ?? d.rate, color: PALETTE[i % PALETTE.length]
      })), {});
      $("#note-invent").textContent = DATA.invention_note || "";
    }
    if (DATA.cost) {
      scatter($("#chart-cost"), DATA.cost.map((c, i) => ({
        x: c.units / 1e6, y: c.per_discovery, label: c.arm.replaceAll("_", " ").slice(0, 8), color: PALETTE[i % PALETTE.length]
      })), { xlabel: "compute units (M)" });
      $("#note-cost").textContent = DATA.cost_note || "";
    }
  }

  function renderTable() {
    const tb = $("#evtable tbody"); tb.innerHTML = "";
    const rows = DATA.evidence || [];
    const q = ($("#search").value || "").toLowerCase();
    const kind = $("#kind").value;
    const filt = rows.filter(r => (!kind || r.kind === kind) &&
      (!q || (r.id + r.title + r.sha).toLowerCase().includes(q)));
    filt.forEach(r => {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${r.id}</td><td>${r.kind}</td><td>${r.title}</td>
        <td class="sha" title="${r.sha || ""}">${(r.sha || "").slice(0, 16)}</td><td>${r.size ?? ""}</td>
        <td>${r.url ? `<a href="${r.url}" target="_blank" rel="noopener">open</a>` : ""}</td>`;
      tb.appendChild(tr);
    });
    $("#count").textContent = `${filt.length} / ${rows.length} artifacts`;
  }

  function renderIntegrity() {
    const i = DATA.integrity || {};
    $("#integrity").textContent = `integrity: ${i.verifier || "—"} · manifest ${i.manifest || "—"} · merkle ${i.merkle || "—"} · seal ${i.seal || "—"}`;
  }

  /* ---------------------------------------------------------------- toolbox */
  const nums = s => s.split(/[,\s]+/).map(Number).filter(v => !Number.isNaN(v));

  function tUpper(t, df) { // Student-t survival via incomplete beta (continued fraction)
    const lbeta = lgamma(df / 2) + lgamma(0.5) - lgamma((df + 1) / 2);
    const x = df / (df + t * t);
    const bt = Math.exp(lbeta) / (df / 2) * Math.pow(x, df / 2) * Math.pow(1 - x, 0.5);
    // regularized incomplete beta I_x(a,b) by continued fraction (Numerical Recipes)
    const betacf = (a, b, x) => {
      const MAXIT = 200, EPS = 3e-12, FPMIN = 1e-300;
      let qab = a + b, qap = a + 1, qam = a - 1, c = 1, d = 1 - qab * x / qap;
      if (Math.abs(d) < FPMIN) d = FPMIN; d = 1 / d; let h = d;
      for (let m = 1; m <= MAXIT; m++) {
        let m2 = 2 * m;
        let aa = m * (b - m) * x / ((qam + m2) * (a + m2));
        d = 1 + aa * d; if (Math.abs(d) < FPMIN) d = FPMIN;
        c = 1 + aa / c; if (Math.abs(c) < FPMIN) c = FPMIN;
        d = 1 / d; h *= d * c;
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2));
        d = 1 + aa * d; if (Math.abs(d) < FPMIN) d = FPMIN;
        c = 1 + aa / c; if (Math.abs(c) < FPMIN) c = FPMIN;
        d = 1 / d; const del = d * c; h *= del;
        if (Math.abs(del - 1) < EPS) break;
      }
      return h;
    };
    const a = df / 2, b = 0.5;
    let ib;
    if (x < (a + 1) / (a + b + 2)) ib = Math.exp(Math.log(x) * a + Math.log(1 - x) * b - lbeta) * betacf(a, b, x) / a;
    else ib = 1 - Math.exp(Math.log(1 - x) * b + Math.log(x) * a - lbeta) * betacf(b, a, 1 - x) / b;
    return 0.5 * (1 - ib);
  }
  function lgamma(z) {
    const c = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, .1208650973866179e-2, -.5395239384953e-5];
    let x = z, y = z, tmp = x + 5.5; tmp -= (x + .5) * Math.log(tmp);
    let ser = 1.000000000190015;
    for (let j = 0; j < 6; j++) ser += c[j] / ++y;
    return -tmp + Math.log(2.5066282746310005 * ser / x);
  }
  function tQuantile(p, df) {
    let lo = 0, hi = 100;
    for (let i = 0; i < 90; i++) { const m = (lo + hi) / 2; (1 - tUpper(m, df) < p) ? lo = m : hi = m; }
    return (lo + hi) / 2;
  }
  function normQuantile(p) { // Acklam
    const a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00];
    const b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01];
    const c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00];
    const d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00];
    const pl = .02425, ph = 1 - pl; let q, r;
    if (p < pl) { q = Math.sqrt(-2 * Math.log(p)); return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1); }
    if (p > ph) { q = Math.sqrt(-2 * Math.log(1 - p)); return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1); }
    q = p - .5; r = q * q;
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1);
  }

  function bindToolbox() {
    $("#tt-run").onclick = () => {
      const a = nums($("#tt-a").value), b = nums($("#tt-b").value);
      const n = Math.min(a.length, b.length);
      if (n < 3) { $("#tt-out").textContent = "need >= 3 paired values in each column"; return; }
      const d = a.slice(0, n).map((v, i) => v - b[i]);
      const m = d.reduce((x, y) => x + y, 0) / n;
      const sd = Math.sqrt(d.reduce((x, y) => x + (y - m) ** 2, 0) / (n - 1));
      const se = sd / Math.sqrt(n), t = m / se, p = 2 * tUpper(Math.abs(t), n - 1);
      const crit = tQuantile(.975, n - 1);
      $("#tt-out").textContent =
        `n=${n}  mean diff=${m.toFixed(4)}  sd=${sd.toFixed(4)}  se=${se.toFixed(4)}\n` +
        `t(${n - 1})=${t.toFixed(3)}  p=${p.toExponential(3)}  95% CI [${(m - crit * se).toFixed(4)}, ${(m + crit * se).toFixed(4)}]`;
    };
    $("#holm-run").onclick = () => {
      const ps = nums($("#holm-in").value);
      if (!ps.length) return;
      const ord = ps.map((p, i) => [p, i]).sort((x, y) => x[0] - y[0]);
      let prev = 0, out = [];
      ord.forEach(([p, i], k) => { const adj = Math.min(1, (ps.length - k) * p); prev = Math.max(prev, adj); out[i] = [p, prev]; });
      $("#holm-out").textContent = out.map(([p, h], i) => `H${i + 1}  p=${p.toExponential(2)}  holm=${h.toExponential(2)}  ${h < .05 ? "reject H0" : "retain H0"}`).join("\n");
    };
    $("#pw-run").onclick = () => {
      const n = +$("#pw-n").value, sd = +$("#pw-sd").value, pw = +$("#pw-p").value;
      const d = 2 * normQuantile(1 - .025) + normQuantile(pw); // ~ (z_a + z_b)
      const mde = (normQuantile(1 - .025) + normQuantile(pw)) * sd / Math.sqrt(n);
      const nreq = Math.ceil(((normQuantile(1 - .025) + normQuantile(pw)) ** 2) * sd * sd / (0.05 ** 2));
      $("#pw-out").textContent = `MDE at n=${n}, sd=${sd}, power=${pw}: ${mde.toFixed(4)}\n` +
        `n required for MDE=0.05 (SESOI): ${nreq}`;
    };
    $("#sha-file").onchange = async e => {
      const f = e.target.files[0]; if (!f) return;
      const buf = await f.arrayBuffer();
      const dig = await crypto.subtle.digest("SHA-256", buf);
      const hex = [...new Uint8Array(dig)].map(b => b.toString(16).padStart(2, "0")).join("");
      const exp = ($("#sha-expect").value || "").trim().toLowerCase();
      $("#sha-out").textContent = `file:  ${hex}\n` + (exp ? `expect:${exp}\n${exp === hex ? "MATCH" : "MISMATCH"}` : "paste an expected digest to compare");
    };
    $("#jsonl-file").onchange = async e => {
      const f = e.target.files[0]; if (!f) return;
      const txt = await f.text();
      const recs = txt.split(/\n+/).filter(Boolean).map(l => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean);
      const byArm = {};
      recs.forEach(r => {
        const o = r.objectives || {};
        const arm = r.arm || "?";
        (byArm[arm] = byArm[arm] || []).push(o.late_success ?? 0);
      });
      const ser = Object.entries(byArm).map(([arm, v], i) => ({ name: arm, color: PALETTE[i % PALETTE.length], data: v }));
      lineChart($("#chart-user"), ser, ser[0]?.data.map((_, i) => i) || []);
    };
  }

  /* ---------------------------------------------------------------- shell */
  $$("#tabs button").forEach(b => b.onclick = () => {
    $$("#tabs button").forEach(x => x.classList.toggle("on", x === b));
    $$(".view").forEach(v => v.classList.toggle("on", v.id === "view-" + b.dataset.view));
  });
  $("#search").oninput = renderTable;
  $("#kind").onchange = renderTable;
  $$("#evtable th").forEach(th => th.onclick = () => {
    const k = th.dataset.k; if (!k) return;
    DATA.evidence = (DATA.evidence || []).slice().sort((a, b) => String(a[k] ?? "").localeCompare(String(b[k] ?? "")));
    renderTable();
  });

  hero();
  bindToolbox();
  load();
  setInterval(() => {
    const d = new Date();
    $("#liveclock").textContent = d.toISOString().slice(11, 19) + "Z";
  }, 1000);
  setInterval(load, 120000);
})();
