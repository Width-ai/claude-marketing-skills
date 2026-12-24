// GEO page reader for the Claude app. Paste the whole file into the browser's
// JavaScript tool on a page of the site. To read other pages instead, first run
// window.GEO_OPTS = { mode: "pages", urls: ["/about", "/pricing"] } as its own
// call. See references/reading-pages.md for the modes and options. Read only:
// GETs to the open site. Returns a JSON string and keeps it in window.GEO_RESULT.
(async () => {
  const O = Object.assign({ mode: "page", text: 0, blocks: "summary" }, window.GEO_OPTS || {});
  const origin = location.origin;
  const clean = s => (s || "").replace(/\s+/g, " ").trim();
  const cap = (s, n) => (s && s.length > n ? s.slice(0, n) : s);
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const count = (t, re) => (t.match(re) || []).length;
  // Text with a space between elements, as the toolkit's get_text(separator=" ").
  const textOf = n => {
    if (!n) return "";
    const out = [], tw = n.ownerDocument.createTreeWalker(n, NodeFilter.SHOW_TEXT);
    while (tw.nextNode()) { const t = tw.currentNode.nodeValue.trim(); if (t) out.push(t); }
    return clean(out.join(" "));
  };
  async function get(url) {
    const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 30000), t0 = performance.now();
    try {
      const r = await fetch(url, { redirect: "follow", cache: "no-store", credentials: "omit", signal: ctl.signal });
      const ms = Math.round(performance.now() - t0), body = await r.text(), headers = {};
      r.headers.forEach((v, k) => { headers[k] = v; });
      return { status: r.status, url: r.url, redirected: r.redirected, headers, body, ms };
    } catch (e) { return { status: null, url, headers: {}, body: "", error: String(e.message || e) }; }
    finally { clearTimeout(timer); }
  }
  const isHtml = res => /text\/html/i.test(res.headers["content-type"] || "") || /^\s*<(!doctype|html)/i.test(res.body);

  // Citability: the same rules as the Claude Code toolkit's citability_scorer.py.
  function score(text, heading) {
    const w = text.split(/\s+/).filter(Boolean), wc = w.length, s = {};
    const sentences = text.split(/[.!?]+/);
    let a = 0;
    if ([/\b\w+\s+is\s+(?:a|an|the)\s/i, /\b\w+\s+refers?\s+to\s/i, /\b\w+\s+means?\s/i, /\b\w+\s+(?:can be |are )?defined\s+as\s/i, /\bin\s+(?:simple|other)\s+(?:terms|words)\s*,/i].some(re => re.test(text))) a += 15;
    const first60 = w.slice(0, 60).join(" ");
    if ([/\b(?:is|are|was|were|means?|refers?)\b/i, /\d+%/, /\$[\d,]+/, /\d+\s+(?:million|billion|thousand)/i].some(re => re.test(first60))) a += 15;
    if (heading && heading.trim().endsWith("?")) a += 10;
    a += Math.floor(sentences.filter(x => { const n = x.split(/\s+/).filter(Boolean).length; return n >= 5 && n <= 25; }).length / sentences.length * 10);
    if (/(?:according to|research shows|studies? (?:show|indicate|suggest|found)|data (?:shows|indicates|suggests))/i.test(text)) a += 10;
    s.answer_block_quality = Math.min(a, 30);
    let b = wc >= 134 && wc <= 167 ? 10 : wc >= 100 && wc <= 200 ? 7 : wc >= 80 && wc <= 250 ? 4 : wc < 30 || wc > 400 ? 0 : 2;
    const pr = wc ? count(text, /\b(?:it|they|them|their|this|that|these|those|he|she|his|her)\b/gi) / wc : 1;
    b += pr < 0.02 ? 8 : pr < 0.04 ? 5 : pr < 0.06 ? 3 : 0;
    const proper = count(text, /\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b/g);
    b += proper >= 3 ? 7 : proper >= 1 ? 4 : 0;
    s.self_containment = Math.min(b, 25);
    const avg = wc / sentences.length;
    let c = avg >= 10 && avg <= 20 ? 8 : avg >= 8 && avg <= 25 ? 5 : 2;
    if (/(?:first|second|third|finally|additionally|moreover|furthermore)/i.test(text)) c += 4;
    if (/(?:\d+[.)]\s|\b(?:step|tip|point)\s+\d+)/i.test(text)) c += 4;
    if (text.includes("\n")) c += 4;
    s.structural_readability = Math.min(c, 20);
    let d = Math.min(count(text, /\d+(?:\.\d+)?%/g) * 3, 6) + Math.min(count(text, /\$[\d,]+(?:\.\d+)?(?:\s*(?:million|billion|M|B|K))?/g) * 3, 5)
      + Math.min(count(text, /\b\d+(?:,\d{3})*(?:\.\d+)?\s+(?:users|customers|pages|sites|companies|businesses|people|percent|times|x\b)/gi) * 2, 4);
    if (/\b20(?:2[3-6]|1\d)\b/.test(text)) d += 2;
    for (const re of [/(?:according to|per|from|by)\s+[A-Z]/, /(?:Gartner|Forrester|McKinsey|Harvard|Stanford|MIT|Google|Microsoft|OpenAI|Anthropic)/, /\([A-Z][a-z]+(?:\s+\d{4})?\)/]) if (re.test(text)) d += 2;
    s.statistical_density = Math.min(d, 15);
    let u = 0;
    if (/(?:our (?:research|study|data|analysis|survey|findings)|we (?:found|discovered|analyzed|surveyed|measured))/i.test(text)) u += 5;
    if (/(?:case study|for example|for instance|in practice|real-world|hands-on)/i.test(text)) u += 3;
    if (/(?:using|with|via|through)\s+[A-Z][a-z]+/.test(text)) u += 2;
    s.uniqueness_signals = Math.min(u, 10);
    const total = Object.values(s).reduce((x, y) => x + y, 0);
    const [grade, label] = total >= 80 ? ["A", "Highly Citable"] : total >= 65 ? ["B", "Good Citability"] : total >= 50 ? ["C", "Moderate Citability"] : total >= 35 ? ["D", "Low Citability"] : ["F", "Poor Citability"];
    return { heading, word_count: wc, total_score: total, grade, label, breakdown: s, preview: w.slice(0, 30).join(" ") + (wc > 30 ? "..." : "") };
  }
  function citability(doc, mode) {
    const d = doc.cloneNode(true), blocks = [];
    d.querySelectorAll("script, style, nav, footer, header, aside, form, noscript, template").forEach(e => e.remove());
    let heading = "Introduction", paras = [];
    const flush = () => { const t = paras.join(" "); if (t.split(/\s+/).filter(Boolean).length >= 20) blocks.push({ heading, content: t }); };
    for (const el of d.querySelectorAll("h1, h2, h3, h4, p, ul, ol, table")) {
      if (/^H\d$/.test(el.tagName)) { flush(); heading = clean(el.textContent); paras = []; }
      else { const t = clean(el.textContent); if (t.split(" ").length >= 5) paras.push(t); }
    }
    flush();
    const scored = blocks.map(x => Object.assign(score(x.content, x.heading), mode === "all" ? { content: x.content } : {}));
    const dist = { A: 0, B: 0, C: 0, D: 0, F: 0 };
    scored.forEach(x => { dist[x.grade] += 1; });
    const sorted = [...scored].sort((x, y) => y.total_score - x.total_score);
    const out = {
      total_blocks_analyzed: scored.length,
      average_citability_score: scored.length ? Math.round(scored.reduce((x, y) => x + y.total_score, 0) / scored.length * 10) / 10 : 0,
      optimal_length_passages: scored.filter(x => x.word_count >= 134 && x.word_count <= 167).length,
      grade_distribution: dist, top_5_citable: sorted.slice(0, 5), bottom_5_citable: sorted.slice(-5).reverse(),
    };
    if (mode === "all") out.all_blocks = scored;
    return out;
  }

  // Page facts from one HTML document, with fetch_page.py's field names.
  function facts(doc, url, res) {
    const r = { url, status_code: res ? res.status : null, final_url: res ? res.url : url, redirected: res ? res.redirected : false, meta_tags: {} };
    r.title = doc.title ? clean(doc.title) : null;
    doc.querySelectorAll("meta").forEach(m => {
      const n = (m.getAttribute("name") || m.getAttribute("property") || "").toLowerCase(), c = m.getAttribute("content");
      if (n && c && Object.keys(r.meta_tags).length < 80) r.meta_tags[n] = cap(c, 500);
    });
    r.description = r.meta_tags.description || null;
    const canon = doc.querySelector('link[rel="canonical"]');
    r.canonical = canon ? canon.getAttribute("href") : null;
    r.lang = doc.documentElement.getAttribute("lang");
    r.hreflang = [...doc.querySelectorAll('link[rel="alternate"][hreflang]')].slice(0, 30).map(l => l.getAttribute("hreflang") + " " + l.getAttribute("href"));
    r.heading_structure = [...doc.querySelectorAll("h1, h2, h3, h4, h5, h6")].map(h => ({ level: +h.tagName[1], text: cap(clean(h.textContent), 200) })).filter(h => h.text);
    r.h1_tags = r.heading_structure.filter(h => h.level === 1).map(h => h.text);
    if (r.heading_structure.length > 80) { r.heading_count = r.heading_structure.length; r.heading_structure.length = 80; }
    r.structured_data = [];
    r.structured_data_errors = 0;
    doc.querySelectorAll('script[type="application/ld+json"]').forEach(s => {
      try {
        const data = JSON.parse(s.textContent);
        for (const n of [].concat(data)) { if (n && Array.isArray(n["@graph"])) r.structured_data.push(...n["@graph"]); else r.structured_data.push(n); }
      } catch (e) { r.structured_data_errors += 1; }
    });
    r.structured_data_types = [...new Set(r.structured_data.flatMap(n => (n && n["@type"] ? [].concat(n["@type"]) : [])))];
    const micro = [...doc.querySelectorAll("[itemscope][itemtype]")];
    r.microdata_types = [...new Set(micro.map(e => e.getAttribute("itemtype")))].slice(0, 20);
    r.rdfa_items = doc.querySelectorAll("[typeof], [vocab]").length;
    const roots = [...doc.querySelectorAll("[id]")].filter(e => /(app|root|__next|__nuxt)/i.test(e.id)).slice(0, 5).map(e => ({ id: e.id, text_length: clean(e.textContent).length }));
    const d = doc.cloneNode(true);
    d.querySelectorAll("script, style, nav, footer, header, noscript, template").forEach(e => e.remove());
    r._text = textOf(d.body);
    r.word_count = r._text ? r._text.split(" ").length : 0;
    r.js_app_roots = roots;
    r.has_ssr_content = !roots.some(x => x.text_length < 50 && r.word_count < 200);
    const host = new URL(url).host, internal = new Map(), external = new Map();
    doc.querySelectorAll("a[href]").forEach(a => {
      let h;
      try { h = new URL(a.getAttribute("href"), url); } catch (e) { return; }
      if (!/^https?:$/.test(h.protocol)) return;
      h.hash = "";
      if (h.host === host) { if (!internal.has(h.href)) internal.set(h.href, cap(clean(a.textContent), 80)); }
      else external.set(h.host, (external.get(h.host) || 0) + 1);
    });
    r.internal_link_count = internal.size;
    r.internal_links = [...internal].slice(0, 150).map(([u, t]) => ({ url: u, text: t }));
    r.external_link_domains = [...external].sort((x, y) => y[1] - x[1]).slice(0, 40).map(([h, n]) => h + " " + n);
    const imgs = [...doc.querySelectorAll("img")];
    r.images = {
      count: imgs.length, missing_alt: imgs.filter(i => !i.hasAttribute("alt")).length,
      empty_alt: imgs.filter(i => i.hasAttribute("alt") && !i.getAttribute("alt").trim()).length,
      no_dimensions: imgs.filter(i => !i.getAttribute("width") || !i.getAttribute("height")).length,
      lazy: imgs.filter(i => i.getAttribute("loading") === "lazy").length,
      no_alt_examples: imgs.filter(i => !(i.getAttribute("alt") || "").trim()).slice(0, 6).map(i => cap(i.getAttribute("src") || "", 160)),
    };
    r.authorship = {
      published: r.meta_tags["article:published_time"] || null, modified: r.meta_tags["article:modified_time"] || null, meta_author: r.meta_tags.author || null,
      time_elements: [...doc.querySelectorAll("time[datetime]")].slice(0, 5).map(t => t.getAttribute("datetime")),
      bylines: [...doc.querySelectorAll('[rel="author"], [class*="author" i], [class*="byline" i]')].slice(0, 5).map(e => cap(clean(e.textContent), 120)).filter(Boolean),
    };
    if (res) {
      r.headers = {};
      for (const k of ["content-type", "content-encoding", "cache-control", "x-robots-tag", "server", "x-powered-by", "cf-cache-status", "age", "last-modified", "link"]) if (res.headers[k]) r.headers[k] = cap(res.headers[k], 300);
      r.security_headers = {};
      for (const k of ["strict-transport-security", "content-security-policy", "x-frame-options", "x-content-type-options", "referrer-policy", "permissions-policy"]) r.security_headers[k] = res.headers[k] ? cap(res.headers[k], 300) : null;
      r.html_bytes = res.body.length;
      r.fetch_ms = res.ms;
    }
    return r;
  }
  function finish(r, withSchema) {
    if (O.text > 0) r.text_content = cap(r._text, Math.min(O.text, 60000));
    delete r._text;
    if (!withSchema) delete r.structured_data;
    else if (JSON.stringify(r.structured_data).length > 40000) { r.structured_data_truncated = true; r.structured_data = r.structured_data.slice(0, 15); }
    return r;
  }
  const parse = html => new DOMParser().parseFromString(html, "text/html");

  // The open page: what crawlers get (its HTML fetched again, no JavaScript)
  // against what the browser shows, plus a rough speed reading.
  async function page() {
    const res = await get(location.href);
    if (!res.body) return { url: location.href, errors: ["Couldn't fetch the page's HTML: " + (res.error || res.status)] };
    const raw = parse(res.body), r = facts(raw, location.href, res), live = facts(document, location.href, null);
    r.citability = citability(raw, O.blocks);
    const rawH = new Set(r.heading_structure.map(h => h.text.toLowerCase())), liveH = live.heading_structure.map(h => h.text.toLowerCase());
    r.rendering = {
      raw_word_count: r.word_count, rendered_word_count: live.word_count,
      raw_share_of_rendered_words: live.word_count ? Math.round(r.word_count / live.word_count * 100) / 100 : null,
      rendered_headings_missing_from_raw: liveH.filter(h => !rawH.has(h)).slice(0, 15),
      raw_internal_links: r.internal_link_count, rendered_internal_links: live.internal_link_count,
      json_ld_added_by_javascript: live.structured_data_types.filter(t => !r.structured_data_types.includes(t)),
    };
    const nav = performance.getEntriesByType("navigation")[0], res2 = performance.getEntriesByType("resource"), perf = {};
    if (nav) Object.assign(perf, {
      ttfb_ms: Math.round(nav.responseStart - nav.startTime), server_response_ms: Math.round(nav.responseStart - nav.requestStart),
      dom_content_loaded_ms: Math.round(nav.domContentLoadedEventEnd - nav.startTime), load_ms: Math.round(nav.loadEventEnd - nav.startTime),
      document_transfer_bytes: nav.transferSize || null, protocol: nav.nextHopProtocol || null,
    });
    perf.resource_count = res2.length;
    perf.resource_bytes_measured = res2.reduce((x, e) => x + (e.transferSize || 0), 0);
    const observe = type => new Promise(done => {
      const got = [];
      try { const po = new PerformanceObserver(l => got.push(...l.getEntries())); po.observe({ type, buffered: true }); setTimeout(() => { po.disconnect(); done(got); }, 300); }
      catch (e) { done(null); }
    });
    const lcp = await observe("largest-contentful-paint"), shifts = await observe("layout-shift");
    if (lcp && lcp.length) perf.lcp_ms = Math.round(lcp[lcp.length - 1].startTime);
    if (shifts) perf.cls = Math.round(shifts.filter(e => !e.hadRecentInput).reduce((x, e) => x + e.value, 0) * 1000) / 1000;
    perf.measured_in = innerWidth + "x" + innerHeight + " window, one load: a rough reading. Resource bytes count only files that report their size.";
    r.performance = perf;
    return finish(r, O.schema !== false);
  }

  // Other pages on the same site: their HTML only, one per second, up to 50.
  async function pages(urls) {
    const out = [], skipped = [];
    for (const u of (urls || []).slice(0, 50)) {
      let abs;
      try { abs = new URL(u, origin).href; } catch (e) { skipped.push({ url: u, reason: "not a URL" }); continue; }
      if (new URL(abs).origin !== origin) { skipped.push({ url: abs, reason: "another host: open it and read it there" }); continue; }
      const res = await get(abs);
      if (!res.body || !isHtml(res)) out.push({ url: abs, status_code: res.status, error: res.error || "not an HTML page" });
      else {
        const doc = parse(res.body), r = facts(doc, abs, res), c = citability(doc, "summary");
        out.push(finish({
          url: abs, status_code: r.status_code, final_url: r.final_url, title: r.title, description: r.description, canonical: r.canonical,
          robots_meta: r.meta_tags.robots || null, x_robots_tag: r.headers["x-robots-tag"] || null, h1_tags: r.h1_tags,
          headings: r.heading_structure.slice(0, 25), word_count: r.word_count, has_ssr_content: r.has_ssr_content,
          structured_data_types: r.structured_data_types, structured_data: r.structured_data, structured_data_errors: r.structured_data_errors,
          microdata_types: r.microdata_types, internal_link_count: r.internal_link_count,
          images: { count: r.images.count, missing_alt: r.images.missing_alt, empty_alt: r.images.empty_alt },
          og: ["og:title", "og:description", "og:image"].filter(k => r.meta_tags[k]), authorship: r.authorship, html_bytes: r.html_bytes, fetch_ms: r.fetch_ms,
          citability: { blocks: c.total_blocks_analyzed, average: c.average_citability_score, optimal_length: c.optimal_length_passages, grades: c.grade_distribution,
            weakest: c.bottom_5_citable.slice(0, 2).map(x => ({ heading: x.heading, score: x.total_score, words: x.word_count })) },
          _text: r._text,
        }, O.schema === true));
      }
      await sleep(1000);
    }
    return { pages: out, skipped };
  }

  let result;
  try { result = O.mode === "pages" ? { mode: "pages", origin, ...(await pages(O.urls)) } : { mode: "page", origin, page: await page() }; }
  catch (e) { result = { mode: O.mode, origin, error: String(e.stack || e) }; }
  Object.assign(result, { captured_at: new Date().toISOString(), method: "browser" });
  window.GEO_RESULT = result;
  return JSON.stringify(result);
})()
