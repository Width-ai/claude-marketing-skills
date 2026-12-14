// Lists the results on a Google search results page, in order, as JSON.
// Run it with the browser's JavaScript tool on a google.com/search page, by
// pasting the whole file. It returns a JSON string.
//
// Each result has its rank among the results found (and organic_rank among the
// organic ones), its title, URL, domain, whether it looks like a forum thread,
// and the block it sits in: "organic" for a normal result, or the label Google
// gives the block around it ("Sponsored", "People also ask", "Videos",
// "Discussions and forums", "Top stories", and so on). Blocks are found by
// their visible labels, not by Google's class names, which change often.
//
// When Google sends a result through its own redirect, url is null and
// click_url holds the redirect: open that to reach the page, then read the
// page's own address.
//
// It also reports blocked_by_captcha and consent_page. If either is true, stop
// and ask the person to deal with it in the browser. Never try to get around
// a CAPTCHA.
(() => {
  const out = {
    page_url: location.href,
    query: new URLSearchParams(location.search).get("q"),
    blocked_by_captcha: false,
    consent_page: false,
    ai_overview_shown: false,
    results: [],
  };
  const bodyText = document.body ? document.body.innerText : "";
  if (/\/sorry\//.test(location.pathname) || /unusual traffic from your computer|I'm not a robot/i.test(bodyText)) {
    out.blocked_by_captcha = true;
    return JSON.stringify(out);
  }
  if (/consent\.google\./.test(location.host) || /Before you continue to Google/i.test(bodyText)) {
    out.consent_page = true;
    return JSON.stringify(out);
  }
  out.ai_overview_shown = [...document.querySelectorAll("h1, h2, [role=heading]")]
    .some(h => /^AI Overview$/i.test((h.innerText || "").trim()));

  const BLOCKS = /^(Sponsored( results?)?|Ads?|People also ask|Videos|Short videos|Top stories|News|Discussions and forums|Images|Perspectives|Things to know|What people are saying|Places|Local results|Products|Shopping|Jobs|Events|Recipes|Scholarly articles|Twitter|X \(Twitter\)|Latest posts|Related searches|People also search for)\b/i;
  const RESULT = "a h3, a [role=heading][aria-level='3']";
  const root = document.querySelector("#rso") || document.querySelector("#search") || document.querySelector("main") || document.body;

  // The label of the SERP block a result sits in. Ads are found by their region;
  // other blocks by a labelled heading inside a small container around the
  // result (one that holds 6 results or fewer), so the organic list, which
  // holds more, is never mistaken for a block.
  const blockOf = el => {
    if (el.closest('#tads, #tadsb, #bottomads, [data-text-ad], [aria-label="Ads"], [aria-label="Sponsored"], [aria-label="Sponsored results"]')) return "Sponsored";
    let node = el.parentElement;
    for (let depth = 0; node && node !== root && depth < 10; depth++, node = node.parentElement) {
      if (node.querySelectorAll(RESULT).length > 6) break;
      for (const h of node.querySelectorAll("h2, [role=heading]")) {
        if (h.contains(el) || h.closest("a")) continue;
        if (!(h.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
        const t = (h.innerText || "").trim();
        if (t.length <= 40 && BLOCKS.test(t)) return t.replace(/\s+/g, " ");
      }
    }
    return "organic";
  };

  // Google sometimes sends result links through its own redirect (/url, /goto,
  // /aclk). Use the direct address when the link carries it; otherwise keep the
  // redirect as click_url, to open the page through, and read the domain from
  // the address Google shows under the title ("https://www.site.com > path").
  const SEP = "\u203A";  // the arrow Google puts between parts of the address
  const DOT = " \u00B7 "; // the dot between a source's name and its details
  const SHOWN = new RegExp("https?://[^\\s" + SEP + "]+(\\s" + SEP + "\\s[^" + SEP + "]+)*");
  const FORUM = /(^|\.)(reddit|quora|stackexchange|stackoverflow)\.com$|\bforums?\b|\b\d+\+? (comments|answers|posts)\b|^Reddit\b|^Quora\b/i;
  const seen = new Set();
  let rank = 0, organicRank = 0;
  for (const h3 of root.querySelectorAll(RESULT)) {
    const a = h3.closest("a");
    if (!a || !a.href || !/^https?:/.test(a.href)) continue;
    let url = a.href, clickUrl = a.href, viaGoogle = false;
    try {
      const u = new URL(a.href);
      if (/(^|\.)google\./.test(u.hostname)) {
        const direct = u.searchParams.get("q") || u.searchParams.get("url") || u.searchParams.get("adurl");
        if (direct && /^https?:/.test(direct)) url = direct;
        else if (/^\/(url|goto|aclk)$/.test(u.pathname)) { url = ""; viaGoogle = true; }
        else continue;
      }
    } catch (e) { continue; }
    const linkText = (a.innerText || "").replace(/\s+/g, " ").trim();
    const shown = (linkText.match(SHOWN) || [""])[0].trim();
    let domain = "";
    try { domain = new URL(url || (shown.split(" ")[0] || "")).hostname.replace(/^www\./, ""); } catch (e) { domain = ""; }
    const key = url || clickUrl;
    if (seen.has(key)) continue;
    seen.add(key);
    rank += 1;
    const title = (h3.innerText || "").trim();
    const block = blockOf(h3);
    const rest = linkText.replace(title, "").trim();
    const source = domain || rest.split(DOT)[0].slice(0, 60);
    const forum = FORUM.test(domain) || FORUM.test(rest);
    if (block === "organic") organicRank += 1;
    out.results.push({
      rank,
      organic_rank: block === "organic" ? organicRank : null,
      looks_like_forum: forum,
      title: title.slice(0, 160),
      url: url || null,
      click_url: viaGoogle ? clickUrl : null,
      shown_address: shown.slice(0, 160),
      source,
      domain,
      block,
    });
  }
  return JSON.stringify(out);
})()
