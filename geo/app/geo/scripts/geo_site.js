// GEO site files reader for the Claude app. Paste the whole file into the
// browser's JavaScript tool on any page of the site. It reads robots.txt (with
// each AI crawler's access), llms.txt, llms-full.txt, ai.txt, ai-plugin.json and
// the sitemap. Optional, as its own call first: window.GEO_OPTS = { max_urls: 200 }.
// See references/reading-pages.md. Read only. Returns a JSON string and keeps it
// in window.GEO_RESULT.
(async () => {
  const O = Object.assign({ max_urls: 200 }, window.GEO_OPTS || {});
  const origin = location.origin;
  const cap = (s, n) => (s && s.length > n ? s.slice(0, n) : s);
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  async function get(url) {
    const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 15000);
    try {
      const r = await fetch(url, { redirect: "follow", cache: "no-store", credentials: "omit", signal: ctl.signal });
      return { status: r.status, url: r.url, type: r.headers.get("content-type") || "", body: await r.text() };
    } catch (e) { return { status: null, url, type: "", body: "", error: String(e.message || e) }; }
    finally { clearTimeout(timer); }
  }
  // Many sites answer a missing file with their HTML page and status 200.
  const isHtml = res => /text\/html/i.test(res.type) || /^\s*<(!doctype|html)/i.test(res.body);
  const value = line => line.split(":").slice(1).join(":").trim();

  // robots.txt, with the same AI crawler list and statuses as fetch_page.py.
  const CRAWLERS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "anthropic-ai", "PerplexityBot", "CCBot", "Bytespider", "cohere-ai", "Google-Extended", "GoogleOther", "Applebot-Extended", "FacebookBot", "Amazonbot"];
  async function robots() {
    const res = await get(origin + "/robots.txt");
    const r = { url: origin + "/robots.txt", status: res.status, exists: false, content: "", ai_crawler_status: {}, cloudflare_managed: false, sitemaps: [], crawl_delays: {}, content_signals: [], errors: [] };
    if (res.error) r.errors.push("Error fetching robots.txt: " + res.error);
    if (res.status === 200 && !isHtml(res)) {
      r.exists = true;
      r.content = cap(res.body, 30000);
      if (res.body.length > 30000) r.content_truncated = true;
      r.cloudflare_managed = res.body.toLowerCase().includes("# begin cloudflare managed content");
      const rules = {};
      let agent = null;
      for (const raw of res.body.split("\n")) {
        const line = raw.trim(), low = line.toLowerCase();
        if (low.startsWith("user-agent:")) { agent = value(line); rules[agent] = rules[agent] || []; }
        else if (low.startsWith("disallow:") && agent) rules[agent].push({ directive: "Disallow", path: value(line) });
        else if (low.startsWith("allow:") && agent) rules[agent].push({ directive: "Allow", path: value(line) });
        else if (low.startsWith("crawl-delay:") && agent) r.crawl_delays[agent] = value(line);
        else if (low.startsWith("sitemap:")) r.sitemaps.push(value(line));
        else if (low.startsWith("content-signal:")) r.content_signals.push(value(line));
      }
      for (const c of CRAWLERS) {
        const rs = rules[c];
        if (rs) r.ai_crawler_status[c] = rs.some(x => x.directive === "Disallow" && x.path === "/") ? "BLOCKED" : rs.some(x => x.directive === "Disallow" && x.path) ? "PARTIALLY_BLOCKED" : "ALLOWED";
        else if (rules["*"]) r.ai_crawler_status[c] = rules["*"].some(x => x.directive === "Disallow" && x.path === "/") ? "BLOCKED_BY_WILDCARD" : "ALLOWED_BY_DEFAULT";
        else r.ai_crawler_status[c] = "NOT_MENTIONED";
      }
    } else if (res.status === 404 || (res.status === 200 && isHtml(res))) {
      r.errors.push(res.status === 404 ? "No robots.txt found (404)" : "robots.txt answers with an HTML page, so crawlers find no robots.txt");
      for (const c of CRAWLERS) r.ai_crawler_status[c] = "NO_ROBOTS_TXT";
    } else if (res.status) r.errors.push("Unexpected status code: " + res.status);
    return r;
  }

  async function file(path, limit) {
    const res = await get(origin + path);
    const exists = res.status === 200 && !isHtml(res) && !!res.body.trim();
    const r = { url: origin + path, status: res.status, exists, content: exists ? cap(res.body, limit) : "" };
    if (exists && res.body.length > limit) Object.assign(r, { content_truncated: true, full_length: res.body.length });
    if (res.status === 200 && !exists) r.note = "Answers with an HTML page or nothing, not the file";
    if (res.error) r.error = res.error;
    return r;
  }

  // The sitemap: the ones robots.txt names, then the usual places, following
  // a sitemap index up to 10 child sitemaps.
  async function sitemap(named) {
    const tried = [], found = new Set(), errors = [];
    const same = u => { try { return new URL(u).origin === origin; } catch (e) { return false; } };
    const xml = async u => {
      const res = await get(u);
      tried.push({ url: u, status: res.status });
      if (res.status !== 200 || !res.body) return null;
      const x = new DOMParser().parseFromString(res.body, "application/xml");
      return x.querySelector("parsererror") ? null : x;
    };
    const add = x => [...x.getElementsByTagName("url")].forEach(e => { const l = e.getElementsByTagName("loc")[0]; if (l && found.size < 5000) found.add(l.textContent.trim()); });
    let children = 0;
    for (const u of [...new Set([...named, origin + "/sitemap.xml", origin + "/sitemap_index.xml", origin + "/sitemap/"])]) {
      if (!same(u)) { errors.push(u + " is on another host: open it in the browser to read it"); continue; }
      const x = await xml(u);
      if (!x) continue;
      for (const sm of x.getElementsByTagName("sitemap")) {
        const loc = sm.getElementsByTagName("loc")[0];
        if (!loc || children >= 10) continue;
        const child = loc.textContent.trim();
        if (!same(child)) { errors.push("Child sitemap on another host: " + child); continue; }
        children += 1;
        const cx = await xml(child);
        if (cx) add(cx);
        await sleep(300);
      }
      add(x);
      if (found.size) break;
    }
    const list = [...found];
    return { tried, child_sitemaps_read: children, count: list.length, pages: list.slice(0, O.max_urls), errors };
  }

  let result;
  try {
    const rb = await robots();
    result = {
      origin, robots: rb,
      llms: { llms_txt: await file("/llms.txt", 20000), llms_full_txt: await file("/llms-full.txt", 4000) },
      ai_txt: await file("/ai.txt", 4000), ai_plugin_json: await file("/.well-known/ai-plugin.json", 4000),
      sitemap: await sitemap(rb.sitemaps),
    };
  } catch (e) { result = { origin, error: String(e.stack || e) }; }
  Object.assign(result, { captured_at: new Date().toISOString(), method: "browser" });
  window.GEO_RESULT = result;
  return JSON.stringify(result);
})()
