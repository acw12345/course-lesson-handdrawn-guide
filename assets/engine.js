/* ==========================================================
   手绘风学习指南 · 通用交互引擎（与具体课程内容解耦）
   依赖顺序：
     1. assets/code-data.js   -> 提供 window.SOURCE = { "server.py": "...", ... }
     2. assets/guide-data.js  -> 提供 window.GUIDE_DATA = { storageKey, notes, seq, seqActors, logs, logWho }
     3. assets/engine.js      -> 本文件
   ========================================================== */
(function () {
  "use strict";
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));

  const DATA = window.GUIDE_DATA || {};
  const NOTES = DATA.notes || {};
  const SEQ = DATA.seq || {};
  const SEQ_ACTORS = DATA.seqActors || {};
  const LOGS = DATA.logs || {};
  const WHO = DATA.logWho || {
    s: "我们的服务端 print",
    c: "我们的客户端 print",
    u: "框架 / 运行时自带",
  };

  /* ---------------- 进度存储（按小节隔离） ---------------- */
  const LS = DATA.storageKey || "handdrawn-lesson-guide-v1";
  let st;
  try {
    st = JSON.parse(localStorage.getItem(LS)) || {};
  } catch (e) {
    st = {};
  }
  st.ch = st.ch || {};
  st.q = st.q || {};
  st.k = st.k || {};
  function save() {
    try {
      localStorage.setItem(LS, JSON.stringify(st));
    } catch (e) {
      /* 忽略隐私模式或配额限制 */
    }
    refresh();
  }

  /* ---------------- 多语言轻量语法高亮（py / md / json / yaml / xml / sh / text） ---------------- */
  const KW = new Set(
    "def async await return if elif else for in import from as class try except finally raise with yield is not None True False and or lambda continue break pass while global nonlocal match case".split(" ")
  );
  const BI = new Set(
    "print isinstance range dict list str int float bool set tuple len open input getattr setattr hasattr".split(" ")
  );
  const SH_KW = new Set(
    "if then else elif fi for do done while in case esac function export local return set uv python python3 pip git curl".split(" ")
  );
  const esc = (s) =>
    String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const span = (c, t) => `<span class="tk-${c}">${esc(t)}</span>`;

  function detectLang(name, explicit) {
    if (explicit) return String(explicit).toLowerCase();
    const s = String(name || "").toLowerCase();
    if (s.endsWith(".md") || s.endsWith(".markdown") || s === "skill" || s.includes("skill_md")) return "md";
    if (s.endsWith(".json") || s.endsWith(".jsonc")) return "json";
    if (s.endsWith(".yaml") || s.endsWith(".yml")) return "yaml";
    if (s.endsWith(".xml") || s.endsWith(".html") || s.endsWith(".svg")) return "xml";
    if (s.endsWith(".sh") || s.endsWith(".bash") || s.endsWith(".ps1")) return "sh";
    if (s.endsWith(".txt") || s.endsWith(".log") || s.endsWith(".env")) return "text";
    return "py";
  }

  function hlPython(lines) {
    let triple = null;
    const out = [];
    for (const line of lines) {
      let h = "",
        i = 0,
        prevWord = "";
      const n = line.length;
      if (triple) {
        const e = line.indexOf(triple);
        if (e < 0) {
          out.push(span("str", line));
          continue;
        }
        h += span("str", line.slice(0, e + 3));
        i = e + 3;
        triple = null;
      }
      while (i < n) {
        const ch = line[i];
        const rest = line.slice(i);
        if (ch === "#") {
          h += span("com", rest);
          break;
        }
        let m = /^([fFrRbB]{0,2})("""|'''|"|')/.exec(rest);
        if (m && (m[1] === "" || !/\w/.test(line[i - 1] || ""))) {
          const q = m[2];
          let j = i + m[0].length;
          if (q.length === 3) {
            const e = line.indexOf(q, j);
            if (e < 0) {
              h += span("str", rest);
              triple = q;
              i = n;
              break;
            }
            j = e + 3;
          } else {
            while (j < n && line[j] !== q) {
              if (line[j] === "\\") j++;
              j++;
            }
            j = Math.min(j + 1, n);
          }
          h += span("str", line.slice(i, j));
          i = j;
          prevWord = "";
          continue;
        }
        if (ch === "@" && line.slice(0, i).trim() === "") {
          m = /^@[\w.]+/.exec(rest);
          if (m) {
            h += span("dec", m[0]);
            i += m[0].length;
            continue;
          }
        }
        m = /^[A-Za-z_]\w*/.exec(rest);
        if (m) {
          const w = m[0];
          let cls = null;
          if (prevWord === "def" || prevWord === "class") cls = "def";
          else if (KW.has(w)) cls = "kw";
          else if (BI.has(w)) cls = "bi";
          h += cls ? span(cls, w) : esc(w);
          prevWord = w;
          i += w.length;
          continue;
        }
        m = /^\d+(\.\d+)?/.exec(rest);
        if (m) {
          h += span("num", m[0]);
          i += m[0].length;
          prevWord = "";
          continue;
        }
        h += esc(ch);
        if (ch.trim()) prevWord = "";
        i++;
      }
      out.push(h);
    }
    return out;
  }

  function hlYamlLine(line) {
    if (/^\s*#/.test(line)) return span("com", line);
    const m = /^(\s*)([\w.-]+)(\s*:)(\s*)(.*)$/.exec(line);
    if (m) {
      const [, ind, key, colon, sp, val] = m;
      let vHtml = esc(val);
      if (/^(true|false|null|~)$/i.test(val.trim())) vHtml = span("kw", val);
      else if (/^-?\d+(\.\d+)?$/.test(val.trim())) vHtml = span("num", val);
      else if (/^["'].*["']$/.test(val.trim())) vHtml = span("str", val);
      else if (val.trim() === ">-" || val.trim() === "|" || val.trim() === ">") vHtml = span("dec", val);
      return esc(ind) + span("key", key) + esc(colon + sp) + vHtml;
    }
    return esc(line);
  }

  function hlMarkdown(lines) {
    let inFm = false;
    let inFence = false;
    const out = [];
    for (let idx = 0; idx < lines.length; idx++) {
      const line = lines[idx];
      if (idx === 0 && line.trim() === "---") {
        inFm = true;
        out.push(span("dec", line));
        continue;
      }
      if (inFm) {
        if (line.trim() === "---") {
          inFm = false;
          out.push(span("dec", line));
        } else {
          out.push(hlYamlLine(line));
        }
        continue;
      }
      if (/^\s*```/.test(line)) {
        inFence = !inFence;
        out.push(span("dec", line));
        continue;
      }
      if (inFence) {
        out.push(span("str", line));
        continue;
      }
      if (/^\s*#{1,6}\s/.test(line)) {
        out.push(span("hd", line));
        continue;
      }
      if (/^\s*>\s?/.test(line)) {
        out.push(span("com", line));
        continue;
      }
      // 行内反引号、加粗与列表前缀
      let h = esc(line);
      h = h.replace(/^(\s*(?:[-*+]|\d+\.)\s)/, '<span class="tk-kw">$1</span>');
      h = h.replace(/`([^`]+)`/g, '<span class="tk-str">`$1`</span>');
      h = h.replace(/\*\*([^*]+)\*\*/g, '<span class="tk-def">**$1**</span>');
      out.push(h);
    }
    return out;
  }

  function hlJson(lines) {
    return lines.map((line) => {
      let h = "",
        i = 0;
      const n = line.length;
      while (i < n) {
        const rest = line.slice(i);
        let m = /^"(?:\\.|[^"\\])*"/.exec(rest);
        if (m) {
          const after = line.slice(i + m[0].length);
          const cls = /^\s*:/.test(after) ? "key" : "str";
          h += span(cls, m[0]);
          i += m[0].length;
          continue;
        }
        m = /^(?:true|false|null)\b/.exec(rest);
        if (m) {
          h += span("kw", m[0]);
          i += m[0].length;
          continue;
        }
        m = /^-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/.exec(rest);
        if (m) {
          h += span("num", m[0]);
          i += m[0].length;
          continue;
        }
        h += esc(line[i]);
        i++;
      }
      return h;
    });
  }

  function hlXml(lines) {
    return lines.map((line) => {
      let h = "",
        i = 0;
      const n = line.length;
      while (i < n) {
        const rest = line.slice(i);
        if (rest.startsWith("<!--")) {
          const e = rest.indexOf("-->");
          const chunk = e >= 0 ? rest.slice(0, e + 3) : rest;
          h += span("com", chunk);
          i += chunk.length;
          continue;
        }
        const m = /^<\/?[A-Za-z_][\w:.-]*|\/?>/.exec(rest);
        if (m) {
          h += span("tag", m[0]);
          i += m[0].length;
          continue;
        }
        const s = /^"(?:\\.|[^"\\])*"|^'(?:\\.|[^'\\])*'/.exec(rest);
        if (s) {
          h += span("str", s[0]);
          i += s[0].length;
          continue;
        }
        h += esc(line[i]);
        i++;
      }
      return h;
    });
  }

  function hlShell(lines) {
    return lines.map((line) => {
      let h = "",
        i = 0;
      const n = line.length;
      while (i < n) {
        const ch = line[i];
        const rest = line.slice(i);
        if (ch === "#" && (i === 0 || /\s/.test(line[i - 1]))) {
          h += span("com", rest);
          break;
        }
        let m = /^"(?:\\.|[^"\\])*"|^'[^']*'/.exec(rest);
        if (m) {
          h += span("str", m[0]);
          i += m[0].length;
          continue;
        }
        m = /^--?[A-Za-z0-9_-]+/.exec(rest);
        if (m && (i === 0 || /\s/.test(line[i - 1]))) {
          h += span("dec", m[0]);
          i += m[0].length;
          continue;
        }
        m = /^[A-Za-z_][\w-]*/.exec(rest);
        if (m) {
          h += SH_KW.has(m[0]) ? span("kw", m[0]) : esc(m[0]);
          i += m[0].length;
          continue;
        }
        h += esc(ch);
        i++;
      }
      return h;
    });
  }

  function hlLines(lines, lang = "py") {
    if (lang === "md" || lang === "markdown") return hlMarkdown(lines);
    if (lang === "json") return hlJson(lines);
    if (lang === "yaml" || lang === "yml") return lines.map(hlYamlLine);
    if (lang === "xml" || lang === "html") return hlXml(lines);
    if (lang === "sh" || lang === "bash" || lang === "ps1") return hlShell(lines);
    if (lang === "text" || lang === "txt") return lines.map(esc);
    return hlPython(lines);
  }

  /* ---------------- 加载全部源码 ---------------- */
  const SRC = {};
  const HL_CACHE = {};
  Object.entries(window.SOURCE || {}).forEach(([k, text]) => {
    SRC[k] = String(text || "").replace(/\r\n/g, "\n").split("\n");
  });
  function getHighlighted(fileKey, lang) {
    const ck = `${fileKey}::${lang}`;
    if (!HL_CACHE[ck]) HL_CACHE[ck] = hlLines(SRC[fileKey] || [], lang);
    return HL_CACHE[ck];
  }

  /* ---------------- 1. 代码点读器 ---------------- */
  function buildReader(el) {
    const fileKey = el.dataset.file;
    const label = el.dataset.label || (fileKey.includes(".") ? fileKey : `${fileKey}.py`);
    const lang = detectLang(label || fileKey, el.dataset.lang);
    const from = +el.dataset.from;
    const to = +el.dataset.to;
    const notes = (NOTES[el.dataset.notes] || []).map((n) => ({ a: n[0], b: n[1], t: n[2] }));
    const hlArr = getHighlighted(fileKey, lang);

    el.innerHTML =
      `<div class="code-head"><span class="fname">📄 ${esc(label)}</span>` +
      `<span class="range">第 ${from} – ${to} 行</span>` +
      `<span class="hint">点带 ✎ 的行看讲解，或用下面按钮逐条点读</span></div>` +
      `<div class="code-body"></div>` +
      `<div class="note-panel"><div class="note-text"></div><div class="note-nav">` +
      `<button class="btn prev">◀ 上一条</button><span class="cnt"></span>` +
      `<button class="btn next primary">下一条 ▶</button></div></div>`;

    const body = $(".code-body", el);
    const rows = {};
    for (let ln = from; ln <= to; ln++) {
      const d = document.createElement("div");
      d.className = "cl";
      d.dataset.ln = ln;
      d.innerHTML = `<span class="ln">${ln}</span><code>${hlArr[ln - 1] ?? " "}</code>`;
      body.appendChild(d);
      rows[ln] = d;
    }
    notes.forEach((n) => {
      for (let l = n.a; l <= n.b; l++) if (rows[l]) rows[l].classList.add("has-note");
    });

    let cur = 0;
    const textEl = $(".note-text", el);
    const cntEl = $(".cnt", el);
    function show(i) {
      if (!notes.length) {
        textEl.innerHTML = "（这一段没有额外讲解）";
        return;
      }
      cur = Math.max(0, Math.min(notes.length - 1, i));
      Object.values(rows).forEach((r) => r.classList.remove("active"));
      const n = notes[cur];
      for (let l = n.a; l <= n.b; l++) if (rows[l]) rows[l].classList.add("active");
      const where = n.a === n.b ? `第 ${n.a} 行` : `第 ${n.a}–${n.b} 行`;
      textEl.innerHTML = `<span class="where">${where}</span>${n.t}`;
      cntEl.textContent = `${cur + 1} / ${notes.length}`;
    }
    $(".prev", el).onclick = () => show(cur - 1);
    $(".next", el).onclick = () => show(cur + 1);
    body.addEventListener("click", (e) => {
      const row = e.target.closest(".cl");
      if (!row) return;
      const ln = +row.dataset.ln;
      let best = -1,
        width = 1e9;
      notes.forEach((n, i) => {
        if (ln >= n.a && ln <= n.b && n.b - n.a < width) {
          best = i;
          width = n.b - n.a;
        }
      });
      if (best >= 0) show(best);
    });
    show(0);
  }

  /* ---------------- 2. 步进动画时序图 ---------------- */
  function buildSeq(el) {
    const key = el.dataset.seq;
    const steps = SEQ[key] || [];
    const actors = SEQ_ACTORS[key] || DATA.defaultActors || ["客户端 client.py", "服务端 server.py"];
    const leftName = actors[0] || "客户端";
    const rightName = actors[1] || "服务端";

    const W = 780,
      L = 155,
      R = 625,
      top = 92,
      gap = 58;
    const H = top + steps.length * gap + 24;
    const mk = `ah-${key}`;

    let s = `<svg class="seq-svg" viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg">`;
    s += `<defs><marker id="${mk}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10" fill="none" stroke="#2b2b2b" stroke-width="2"/></marker></defs>`;
    s += `<g filter="url(#rough)" stroke="#2b2b2b" stroke-width="2.4">`;
    s += `<rect x="${L - 95}" y="14" width="190" height="52" rx="12" fill="#dcecff"/>`;
    s += `<rect x="${R - 95}" y="14" width="190" height="52" rx="12" fill="#fff4a3"/>`;
    s += `<line x1="${L}" y1="66" x2="${L}" y2="${H - 10}" stroke-dasharray="7 7" stroke="#8c8573"/>`;
    s += `<line x1="${R}" y1="66" x2="${R}" y2="${H - 10}" stroke-dasharray="7 7" stroke="#8c8573"/>`;
    s += `</g>`;
    s += `<text x="${L}" y="47" text-anchor="middle" font-size="20">${esc(leftName)}</text>`;
    s += `<text x="${R}" y="47" text-anchor="middle" font-size="20">${esc(rightName)}</text>`;

    const halo = `paint-order="stroke" stroke="#fffefa" stroke-width="7" stroke-linejoin="round"`;
    steps.forEach((st0, i) => {
      const y = top + i * gap + 18;
      let g = `<g class="step" data-i="${i}">`;
      g += `<g filter="url(#rough)"><circle cx="26" cy="${y}" r="15" fill="#fff" stroke="#2b2b2b" stroke-width="2"/></g>`;
      g += `<text x="26" y="${y + 6}" text-anchor="middle" font-size="17">${i + 1}</text>`;
      const lbl = esc(st0.label);
      if (st0.t === "c2s" || st0.t === "s2c") {
        // 避坑：绝不对水平 <line> 单独套 #rough（Chromium objectBoundingBox 0 高度裁剪会导致线条消失）
        // 使用轻微手绘弧线 <path> 既显手绘感又 100% 稳定可见
        const x1 = st0.t === "c2s" ? L : R;
        const x2 = st0.t === "c2s" ? R - 4 : L + 4;
        const mid = (L + R) / 2;
        const dy = i % 2 === 0 ? -2.5 : 2.5;
        g += `<path class="stroke" d="M${x1},${y} Q${mid},${y + dy} ${x2},${y}" fill="none" stroke="#2b2b2b" stroke-width="2.6" stroke-linecap="round" marker-end="url(#${mk})"/>`;
        g += `<text class="lbl" x="${mid}" y="${y - 10}" text-anchor="middle" font-size="18" ${halo}>${lbl}</text>`;
      } else if (st0.t === "s") {
        g += `<g filter="url(#rough)"><path class="stroke" d="M${R},${y - 12} C${R + 46},${y - 14} ${R + 46},${y + 14} ${R + 5},${y + 12}" fill="none" stroke="#2b2b2b" stroke-width="2.4" marker-end="url(#${mk})"/></g>`;
        g += `<text class="lbl" x="${R - 14}" y="${y + 6}" text-anchor="end" font-size="18" ${halo}>${lbl}</text>`;
      } else if (st0.t === "c") {
        g += `<g filter="url(#rough)"><path class="stroke" d="M${L},${y - 12} C${L - 46},${y - 14} ${L - 46},${y + 14} ${L - 5},${y + 12}" fill="none" stroke="#2b2b2b" stroke-width="2.4" marker-end="url(#${mk})"/></g>`;
        g += `<text class="lbl" x="${L + 14}" y="${y + 6}" text-anchor="start" font-size="18" ${halo}>${lbl}</text>`;
      } else if (st0.t === "cut") {
        const mid = (L + R) / 2;
        g += `<path class="stroke" d="M${L},${y} Q${mid},${y - 2} ${R},${y}" fill="none" stroke="#d9534f" stroke-width="2.6" stroke-dasharray="10 8" stroke-linecap="round"/>`;
        g += `<g filter="url(#rough)"><path d="M${mid - 14},${y - 14} L${mid + 14},${y + 14} M${mid + 14},${y - 14} L${mid - 14},${y + 14}" stroke="#d9534f" stroke-width="4" stroke-linecap="round"/></g>`;
        g += `<text class="lbl" x="${mid}" y="${y - 18}" text-anchor="middle" font-size="18" fill="#d9534f" ${halo}>${lbl}</text>`;
      }
      g += `</g>`;
      s += g;
    });
    s += `</svg>`;

    el.innerHTML =
      `<div class="seq-wrap">${s}</div>` +
      `<div class="seq-ctrl"><button class="btn primary nx">▶ 下一步</button><button class="btn pv">◀ 上一步</button>` +
      `<button class="btn rs">↺ 重来</button><button class="btn al">全部展开</button><span class="cnt"></span></div>` +
      `<div class="sticky seq-note"><div class="txt">👆 点「下一步」，一步一步看这次过程是怎么走的。</div></div>`;

    let cur = -1;
    const groups = $$(".step", el);
    const txt = $(".seq-note .txt", el);
    const cnt = $(".cnt", el);
    function render() {
      groups.forEach((g, i) => {
        g.classList.toggle("on", i <= cur);
        g.classList.toggle("now", i === cur);
      });
      cnt.textContent = `${Math.max(cur + 1, 0)} / ${steps.length}`;
      if (cur >= 0 && steps[cur]) {
        txt.innerHTML = `<b>第 ${cur + 1} 步：</b>${steps[cur].note}`;
      } else {
        txt.innerHTML = "👆 点「下一步」，一步一步看这次过程是怎么走的。";
      }
    }
    $(".nx", el).onclick = () => {
      if (cur < steps.length - 1) cur++;
      render();
    };
    $(".pv", el).onclick = () => {
      if (cur > -1) cur--;
      render();
    };
    $(".rs", el).onclick = () => {
      cur = -1;
      render();
    };
    $(".al", el).onclick = () => {
      cur = steps.length - 1;
      render();
    };
    render();
  }

  /* ---------------- 3. 日志侦探 ---------------- */
  function buildLogs(el) {
    const list = LOGS[el.dataset.logs] || [];
    el.innerHTML = list
      .map(
        (x) =>
          `<div class="logline ${x.w === "u" ? "u" : ""}">${esc(x.text)}<div class="reveal-box">` +
          `<span class="who ${esc(x.w)}">${esc(WHO[x.w] || x.w)}</span><b>${esc(x.ref)}</b><br>${x.why}</div></div>`
      )
      .join("");
    $$(".logline", el).forEach((l) => l.addEventListener("click", () => l.classList.toggle("open")));
  }

  /* ---------------- 4. 小测验 ---------------- */
  function buildQuiz(q) {
    const id = q.dataset.q;
    const ans = +q.dataset.ans;
    const lis = $$("ul.opts li", q);
    if (st.q[id]) {
      q.classList.add("solved");
      if (lis[ans]) lis[ans].classList.add("right");
    }
    lis.forEach((li, i) =>
      li.addEventListener("click", () => {
        if (q.classList.contains("solved")) return;
        if (i === ans) {
          lis.forEach((x) => x.classList.remove("wrong"));
          li.classList.add("right");
          q.classList.add("solved");
          st.q[id] = true;
          save();
        } else {
          li.classList.remove("wrong");
          void li.offsetWidth;
          li.classList.add("wrong");
        }
      })
    );
  }

  /* ---------------- 5. 侧边栏与掌握度进度 ---------------- */
  const chapters = $$("section.chapter");
  const nav = $("#sidebar nav");
  chapters.forEach((c) => {
    const a = document.createElement("a");
    a.href = "#" + c.id;
    a.dataset.ch = c.id;
    a.innerHTML = `<span class="tick">✓</span><span>${esc(c.dataset.title || c.id)}</span>`;
    nav.appendChild(a);
  });

  $$(".done-btn").forEach((b) => {
    b.addEventListener("click", () => {
      const id = b.dataset.ch;
      st.ch[id] = !st.ch[id];
      save();
    });
  });

  $$("ul.checklist input[data-k]").forEach((cb) => {
    cb.checked = !!st.k[cb.dataset.k];
    cb.addEventListener("change", () => {
      st.k[cb.dataset.k] = cb.checked;
      save();
    });
  });

  function refresh() {
    const quizzes = $$(".quiz");
    const kcb = $$("ul.checklist input[data-k]");
    const chDone = chapters.filter((c) => st.ch[c.id]).length;
    const qDone = quizzes.filter((q) => st.q[q.dataset.q]).length;
    const kDone = kcb.filter((c) => st.k[c.dataset.k]).length;

    // 掌握度按模块加权（章节 40% + 测验 50% + 精选清单 10%，无清单/无测验时自动归一化）
    const parts = [];
    if (chapters.length) parts.push({ w: 40, ratio: chDone / chapters.length });
    if (quizzes.length) parts.push({ w: 50, ratio: qDone / quizzes.length });
    if (kcb.length) parts.push({ w: 10, ratio: kDone / kcb.length });
    const wSum = parts.reduce((acc, p) => acc + p.w, 0);
    const all = chDone === chapters.length && qDone === quizzes.length && kDone === kcb.length;
    let pct = 0;
    if (wSum > 0) {
      const raw = (parts.reduce((acc, p) => acc + p.w * p.ratio, 0) / wSum) * 100;
      pct = all ? 100 : Math.min(99, Math.round(raw));
    }

    const bar = $("#topbar-fill");
    if (bar) bar.style.width = pct + "%";
    const mp = $("#meter-pct");
    if (mp) mp.textContent = pct + "%";
    const md = $("#meter-detail");
    if (md) {
      const segs = [];
      if (chapters.length) segs.push(`章节 ${chDone}/${chapters.length}`);
      if (quizzes.length) segs.push(`小测 ${qDone}/${quizzes.length}`);
      if (kcb.length) segs.push(`清单 ${kDone}/${kcb.length}`);
      md.textContent = segs.join(" · ");
    }
    $$("#sidebar nav a").forEach((a) => a.classList.toggle("done", !!st.ch[a.dataset.ch]));
    $$(".done-btn").forEach((b) => {
      const d = !!st.ch[b.dataset.ch];
      b.classList.toggle("is-done", d);
      b.textContent = d ? "✓ 已吃透（再点一下可取消）" : "✓ 这一章我吃透了";
    });
    const cert = $("#cert");
    if (cert) cert.classList.toggle("show", all);
    const remain = $("#remain");
    if (remain) {
      const miss = [];
      if (chapters.length - chDone > 0) miss.push(`${chapters.length - chDone} 章没打勾`);
      if (quizzes.length - qDone > 0) miss.push(`${quizzes.length - qDone} 道小测没答对`);
      if (kcb.length - kDone > 0) miss.push(`${kcb.length - kDone} 条核心清单没勾选`);
      remain.textContent = all ? "" : `距离毕业还差：${miss.join("，")}。`;
    }
  }

  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((en) => {
          if (en.isIntersecting) {
            $$("#sidebar nav a").forEach((a) => a.classList.toggle("current", a.dataset.ch === en.target.id));
          }
        });
      },
      { rootMargin: "-30% 0px -60% 0px" }
    );
    chapters.forEach((c) => io.observe(c));
  }

  /* ---------------- 6. 正文字体切换 & 重置 ---------------- */
  // 整页（标题、正文、代码、便签、草稿框、SVG 文字、按钮）统一切换
  const FONTS = [
    { id: "hand", name: "手写体" },
    { id: "kai", name: "楷体" },
    { id: "hei", name: "黑体" },
  ];
  let handOK = true; // 手写体是否可用（检测后更新；不可用时静默跳过，不弹提示）
  const bft = $("#bodyFontToggle");
  function availFonts() {
    return FONTS.filter((f) => f.id !== "hand" || handOK);
  }
  function curFont() {
    const list = availFonts();
    return list.find((f) => f.id === st.font) || list[0];
  }
  function applyBodyFont() {
    const f = curFont();
    document.body.classList.toggle("font-kai", f.id === "kai");
    document.body.classList.toggle("font-hei", f.id === "hei");
    if (bft) bft.textContent = `正文字体：${f.name}（点我切换）`;
  }
  if (bft) {
    bft.addEventListener("click", () => {
      const list = availFonts();
      const i = list.indexOf(curFont());
      st.font = list[(i + 1) % list.length].id;
      save();
      applyBodyFont();
    });
  }

  const rb = $("#resetBtn");
  if (rb) {
    rb.addEventListener("click", () => {
      if (confirm("确定清空本节的全部学习进度和手写草稿吗？")) {
        st = { ch: {}, q: {}, k: {}, font: st.font };
        save();
        try {
          localStorage.removeItem(LS + "-talk");
        } catch (e) {}
        location.reload();
      }
    });
  }

  /* ---------------- 6.5 开口试讲手写草稿与自查勾选持久化 ---------------- */
  function initTalkDrafts() {
    const textareas = $$("textarea[data-talk]");
    const checks = $$("input[data-tchk]");
    if (!textareas.length && !checks.length) return;

    const TALK_LS = LS + "-talk";
    let talkData = { text: {}, chk: {} };
    try {
      const raw = JSON.parse(localStorage.getItem(TALK_LS) || "null");
      if (raw) {
        talkData.text = raw.text || {};
        talkData.chk = raw.chk || {};
      }
    } catch (e) {}

    function saveTalk() {
      try {
        localStorage.setItem(TALK_LS, JSON.stringify(talkData));
      } catch (e) {}
    }

    textareas.forEach((ta) => {
      const id = ta.dataset.talk;
      if (talkData.text[id]) ta.value = talkData.text[id];
      let timer = null;
      ta.addEventListener("input", () => {
        talkData.text[id] = ta.value;
        saveTalk();
        const tip = $(`[data-saved="${id}"]`);
        if (tip) {
          tip.classList.add("show");
          clearTimeout(timer);
          timer = setTimeout(() => tip.classList.remove("show"), 1600);
        }
      });
    });

    checks.forEach((cb) => {
      const id = cb.dataset.tchk;
      cb.checked = !!talkData.chk[id];
      cb.addEventListener("change", () => {
        talkData.chk[id] = cb.checked;
        saveTalk();
      });
    });

    const clearBtn = $("#clearTalkBtn");
    if (clearBtn) {
      clearBtn.addEventListener("click", () => {
        if (!confirm("确定清空所有手写草稿和试讲勾选吗？")) return;
        talkData = { text: {}, chk: {} };
        saveTalk();
        textareas.forEach((ta) => {
          ta.value = "";
        });
        checks.forEach((cb) => {
          cb.checked = false;
        });
      });
    }
  }

  /* ---------------- 7. 初始化所有组件 ---------------- */
  $$("pre.py").forEach((p) => {
    const lang = detectLang("", p.dataset.lang || "py");
    const lines = p.textContent.replace(/^\n/, "").replace(/\s+$/, "").split("\n");
    p.innerHTML = hlLines(lines, lang).join("\n");
  });

  $$(".code-reader").forEach(buildReader);
  $$(".seq").forEach(buildSeq);
  $$(".logbox").forEach(buildLogs);
  $$(".quiz").forEach(buildQuiz);
  initTalkDrafts();
  applyBodyFont();
  refresh();

  // 静默检测手写体：没装就自动用楷体，并从切换列表里去掉手写体（不弹任何提示）
  if (document.fonts && document.fonts.load) {
    const noHand = () => {
      handOK = false;
      applyBodyFont();
    };
    document.fonts
      .load('21px "HandFont"', "手写")
      .then((list) => {
        if (!list.length) noHand();
      })
      .catch(noHand);
  }
  if ($$(".code-reader").length > 0 && !window.SOURCE) {
    alert("没有找到 assets/code-data.js，代码点读器无法显示源码。请先运行 build_code_data.py。");
  }
})();
