/* Capy 桌面客户端简体中文汉化 · 运行时 DOM 翻译层
 * 由汉化补丁注入，不属于 Capy 官方代码。
 * 只翻译界面文字（文本节点 + placeholder/title/aria-label/alt/aria-description），
 * 跳过消息正文、代码块、编辑器、终端等区域。
 */
(() => {
  "use strict";
  if (window.__CAPY_ZH_LOADED__) return;
  window.__CAPY_ZH_LOADED__ = true;

  const DICT = /*__DICT__*/ {};
  const PATTERNS = [
    [/^from (.+) on capy\.ai, opens in a new tab$/, "来自 $1（capy.ai），在新标签页中打开"],
    [/^from (.+) on capy\.ai$/, "来自 $1（capy.ai）"],
    [/^Read the story from (.+)$/, "阅读来自 $1 的故事"],
    [/^Model: (.+)$/, "模型：$1"],
    [/^Capy \(process (\d+)\) is using this Mac for threads: quit it, then reopen Capy$/, "Capy（进程 $1）正在使用此 Mac 运行线程：请退出它，然后重新打开 Capy"],
  ];
  const ATTRS = ["placeholder", "title", "aria-label", "alt", "aria-description"];
  const SKIP_SELECTOR = [
    "script", "style", "noscript", "textarea", "code", "pre", "kbd", "samp", "var",
    "svg", "math", "canvas",
    "[contenteditable='true']", "[contenteditable='']",
    "[data-bubble-body]", "[data-markdown-block]", "[data-markdown-plain]", "[data-markdown-inline-code]",
    "[data-capy-zh-skip]", "[translate='no']",
    ".cm-editor", ".monaco-editor", ".xterm", ".ProseMirror", ".cm-content",
  ].join(",");

  const cache = new Map();
  const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);

  function normalize(s) {
    return s
      .replace(/\u00a0/g, " ")
      .replace(/[\u2018\u2019]/g, "'")
      .replace(/[\u201c\u201d]/g, '"')
      .replace(/\s+/g, " ")
      .trim();
  }

  function lookup(raw) {
    if (!raw) return null;
    const key = normalize(raw);
    if (!key) return null;
    if (cache.has(key)) return cache.get(key);
    let out = null;
    if (has(DICT, key)) {
      out = DICT[key];
    } else if (key.indexOf("...") !== -1) {
      const alt = key.replace(/\.\.\./g, "\u2026");
      if (has(DICT, alt)) out = DICT[alt];
    } else if (key.indexOf("\u2026") !== -1) {
      const alt = key.replace(/\u2026/g, "...");
      if (has(DICT, alt)) out = DICT[alt];
    }
    if (out == null) {
      const m = /^(.*?)(\u2026|\.\.\.)$/.exec(key);
      if (m) {
        const base = m[1].trim();
        let baseHit = null;
        if (has(DICT, base)) baseHit = DICT[base];
        else {
          const altBase = base.replace(/\.\.\./g, "\u2026");
          if (has(DICT, altBase)) baseHit = DICT[altBase];
        }
        if (baseHit != null) out = baseHit + "\u2026";
      }
    }
    if (out == null) {
      for (let i = 0; i < PATTERNS.length; i++) {
        const m = PATTERNS[i][0].exec(key);
        if (m) {
          out = PATTERNS[i][1].replace(/\$(\d+)/g, (_, n) => m[Number(n)] || "");
          break;
        }
      }
    }
    cache.set(key, out);
    return out;
  }

  function isSkipped(node) {
    const el = node.nodeType === 1 ? node : node.parentElement;
    if (!el || typeof el.closest !== "function") return false;
    return el.closest(SKIP_SELECTOR) !== null;
  }

  function translateTextNode(node) {
    const raw = node.nodeValue;
    if (!raw) return;
    const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(raw);
    if (!m) return;
    const core = m[2];
    if (!core) return;
    if (core === "Continue") {
      let next = node.nextSibling;
      while (next && next.nodeType !== 1 && next.nodeType !== 3) next = next.nextSibling;
      const sib = next ? (next.textContent || "").trim() : "";
      if (/^with (Google|GitHub|a passkey)$/.test(sib)) {
        node.nodeValue = "";
        return;
      }
    }
    const hit = lookup(core);
    if (hit == null || hit === core) return;
    const next = m[1] + hit + m[3];
    if (next !== raw) node.nodeValue = next;
  }

  function translateAttr(el, name) {
    if (!el.getAttribute) return;
    const val = el.getAttribute(name);
    if (!val) return;
    const hit = lookup(val);
    if (hit == null || hit === val) return;
    el.setAttribute(name, hit);
  }

  function processElement(el) {
    if (!el) return;
    const type = el.nodeType;
    if (type === 3) {
      if (!isSkipped(el)) translateTextNode(el);
      return;
    }
    if (type !== 1 && type !== 9 && type !== 11) return;
    if (type === 1) {
      if (el.matches && el.matches(SKIP_SELECTOR)) return;
      for (let i = 0; i < ATTRS.length; i++) translateAttr(el, ATTRS[i]);
    }
    let child = el.firstChild;
    while (child) {
      const next = child.nextSibling;
      if (child.nodeType === 3) {
        translateTextNode(child);
      } else if (child.nodeType === 1) {
        processElement(child);
      }
      child = next;
    }
    if (el.shadowRoot) processElement(el.shadowRoot);
  }

  function onMutations(records) {
    for (let i = 0; i < records.length; i++) {
      const r = records[i];
      if (r.type === "childList") {
        for (let j = 0; j < r.addedNodes.length; j++) {
          const n = r.addedNodes[j];
          if (n.nodeType === 3) {
            if (!isSkipped(n)) translateTextNode(n);
          } else if (n.nodeType === 1) {
            processElement(n);
          }
        }
      } else if (r.type === "characterData") {
        if (!isSkipped(r.target)) translateTextNode(r.target);
      } else if (r.type === "attributes") {
        if (r.target.nodeType === 1 && !(r.target.matches && r.target.matches(SKIP_SELECTOR))) {
          translateAttr(r.target, r.attributeName);
        }
      }
    }
  }

  const observer = new MutationObserver(onMutations);

  function start() {
    observer.observe(document.documentElement, {
      subtree: true,
      childList: true,
      characterData: true,
      attributes: true,
      attributeFilter: ATTRS,
    });
    processElement(document.documentElement);
    if (document.body) processElement(document.body);
  }

  if (document.documentElement) {
    start();
  } else {
    document.addEventListener("DOMContentLoaded", start, { once: true });
  }

  window.__CAPY_ZH__ = {
    version: "1.0.0",
    size: Object.keys(DICT).length,
    lookup,
    translate: (text) => lookup(text) || text,
  };
})();
