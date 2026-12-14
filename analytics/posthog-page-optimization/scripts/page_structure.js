// Captures how a page is built, as JSON: its headings, calls to action, forms,
// proof, pricing, FAQ, embeds, and how much text it has, each with its position
// as a share of the page's height. Run it with the browser's JavaScript tool on
// the page, by pasting the whole file, ideally with the window about 1,440
// pixels wide and after scrolling to the bottom once so lazy content loads.
// It returns a JSON string; save it as-is for compare_structure.py.
//
// It reads the page only. It never clicks, types, or submits anything.
// Header, navigation, and footer content is left out, so the counts describe
// the page's own content.
(() => {
  window.scrollTo(0, 0);
  const H = Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0, 1);
  const VH = window.innerHeight;
  const clean = s => (s || "").replace(/\s+/g, " ").trim();
  const top = el => el.getBoundingClientRect().top + window.scrollY;
  const pos = el => +Math.min(1, Math.max(0, top(el) / H)).toFixed(3);
  const visible = el => {
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return false;
    // Slides parked off to the side in a carousel aren't on screen.
    if (r.right <= 0 || r.left >= window.innerWidth) return false;
    const s = getComputedStyle(el);
    return s.display !== "none" && s.visibility !== "hidden" && +s.opacity !== 0;
  };
  // Site header, navigation, and footer, including builders that use classes
  // (Webflow's w-nav, "navbar", "footer") instead of the HTML elements.
  const CHROME = "header, nav, footer, [role=banner], [role=navigation], [role=contentinfo], [aria-modal=true], [role=dialog], .w-nav, [class*=navbar], [class*=nav-bar], [class*=site-header], [class*=site-footer], [class^=footer], [class*=' footer'], [id*=footer]";
  const inChrome = el => !!el.closest(CHROME);
  const content = el => visible(el) && !inChrome(el);

  const out = {
    url: location.href,
    captured_at: new Date().toISOString(),
    method: "browser",
    viewport: { width: window.innerWidth, height: VH },
    page_height: H,
    title: document.title,
    meta_description: (document.querySelector('meta[name="description"]') || {}).content || "",
    h1: [...document.querySelectorAll("h1")].filter(content).map(h => clean(h.innerText).slice(0, 160)),
  };

  // Headings in page order.
  out.headings = [...document.querySelectorAll("h1, h2, h3")]
    .filter(content)
    .map(h => ({ level: +h.tagName[1], text: clean(h.innerText).slice(0, 160), position: pos(h), top_px: Math.round(top(h)) }))
    .filter(h => h.text);

  // Calls to action: buttons, and links styled as buttons, with action wording.
  // Question-style tabs and article links ("How to hire...?") aren't counted.
  const ACTION = /\b(get|start|book|request|schedule|talk|contact|try|demo|quote|hire|sign ?up|join|download|buy|order|apply|chat|call|claim|see (pricing|plans|how)|find|post a job|subscribe|let'?s|send)\b/i;
  const NOT_ACTION = /^(how|why|what|when|where|who|which|interview questions)\b|\?$/i;
  const looksLikeButton = el => {
    if (el.tagName === "BUTTON" || el.getAttribute("role") === "button") return true;
    const cls = (el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className) || "";
    if (/\b(btn|button|cta)/i.test(cls)) return true;
    const s = getComputedStyle(el);
    const bg = s.backgroundColor;
    const hasBg = bg && !/rgba?\(0, 0, 0, 0\)|transparent/.test(bg);
    return hasBg && parseFloat(s.paddingLeft) >= 8 && parseFloat(s.paddingTop) >= 4;
  };
  const seenCta = new Set();
  out.ctas = [...document.querySelectorAll("a, button, [role=button], input[type=submit]")]
    .filter(content)
    .map(el => ({ el, text: clean(el.innerText || el.value || el.getAttribute("aria-label")).slice(0, 80) }))
    .filter(c => c.text && c.text.length <= 60 && ACTION.test(c.text) && !NOT_ACTION.test(c.text) && looksLikeButton(c.el) && !c.el.closest("form"))
    .map(c => ({ text: c.text, href: c.el.getAttribute("href") || "", position: pos(c.el), top_px: Math.round(top(c.el)) }))
    .filter(c => { const k = c.text + "|" + c.position; if (seenCta.has(k)) return false; seenCta.add(k); return true; });

  // Forms on the page, with their visible fields.
  const labelOf = f => {
    if (f.id) {
      const l = document.querySelector(`label[for="${CSS.escape(f.id)}"]`);
      if (l) return clean(l.innerText);
    }
    const wrap = f.closest("label");
    return clean((wrap && wrap.innerText) || f.getAttribute("aria-label") || f.getAttribute("placeholder") || f.name || "");
  };
  out.forms = [...document.querySelectorAll("form")]
    .filter(content)
    .map(form => {
      const fields = [...form.querySelectorAll("input, select, textarea")]
        .filter(f => !/^(hidden|submit|button|image|reset)$/i.test(f.type || "") && visible(f))
        .map(f => ({ type: f.tagName === "INPUT" ? (f.type || "text") : f.tagName.toLowerCase(), label: labelOf(f).slice(0, 80), required: !!(f.required || f.getAttribute("aria-required") === "true") }));
      const submit = form.querySelector("button[type=submit], input[type=submit], button:not([type])");
      return { position: pos(form), top_px: Math.round(top(form)), fields, submit_text: submit ? clean(submit.innerText || submit.value).slice(0, 60) : "" };
    })
    .filter(f => f.fields.length > 0);

  // Embedded forms, schedulers, and video.
  const EMBED = [
    [/calendly|hubspot.*meetings|chilipiper|savvycal|cal\.com|youcanbook/i, "scheduler"],
    [/hsforms|hubspot|typeform|jotform|tally\.so|forms\.gle|docs\.google\.com\/forms|marketo|pardot/i, "form"],
    [/youtube|youtu\.be|vimeo|wistia|loom|vidyard/i, "video"],
  ];
  out.embeds = [...document.querySelectorAll("iframe, video")]
    .filter(content)
    .map(el => {
      const src = el.src || el.currentSrc || "";
      const hit = EMBED.find(([re]) => re.test(src));
      return { kind: el.tagName === "VIDEO" ? "video" : (hit ? hit[1] : "other"), src: src.slice(0, 120), position: pos(el), top_px: Math.round(top(el)) };
    })
    .filter(e => e.kind !== "other");

  // Proof: testimonials, reviews and ratings, client logos, case studies, awards.
  const PROOF_CLASS = /testimonial|review|rating|stars?\b|logo-?(wall|strip|grid|row)|clients?\b|trusted|case-?stud|award|badge|g2|trustpilot|clutch|capterra/i;
  const PROOF_TEXT = /(\b[1-5](\.\d)?\s*(\/\s*5|out of 5|stars?)\b)|(\b\d[\d,.]*\+?\s*(reviews|ratings|clients|customers|companies|projects|engineers|developers|experts|freelancers)\b)|(trusted by|as seen in|what (our )?(clients|customers) say|case stud(y|ies))/i;
  const proofSeen = new Set();
  out.proof = [];
  for (const el of document.querySelectorAll("section, div, li, blockquote, figure, p, h2, h3, h4, span")) {
    if (!content(el)) continue;
    const cls = (el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className) || "";
    const t = clean(el.innerText);
    if (!t && !/logo/i.test(cls)) continue;
    let kind = null;
    if (el.tagName === "BLOCKQUOTE" || /testimonial/i.test(cls)) kind = "testimonial";
    else if (/review|rating|stars?\b|g2|trustpilot|clutch|capterra/i.test(cls) || /\b[1-5](\.\d)?\s*(\/\s*5|out of 5|stars?)\b/i.test(t) && t.length < 200) kind = "rating";
    else if (/logo/i.test(cls) || /trusted by|as seen in/i.test(t) && t.length < 120) kind = "logos";
    else if (/case-?stud/i.test(cls) || /case stud(y|ies)/i.test(t) && t.length < 120) kind = "case study";
    else if (PROOF_TEXT.test(t) && t.length < 160) kind = "number";
    else if (PROOF_CLASS.test(cls)) kind = "other";
    if (!kind) continue;
    const p = pos(el);
    const key = kind + "|" + Math.round(p * 50);
    if (proofSeen.has(key)) continue;
    proofSeen.add(key);
    out.proof.push({ kind, text: t.slice(0, 100), position: p });
  }

  // Words of body text outside the header, navigation, and footer.
  const blocks = [...document.querySelectorAll("p, li, blockquote, td, th, h1, h2, h3, h4, h5, h6, dt, dd, figcaption")]
    .filter(el => content(el) && !el.querySelector("p, li, blockquote, td, h1, h2, h3, h4"));
  const bodyText = blocks.map(el => clean(el.innerText)).join(" ");
  out.words = bodyText.split(" ").filter(Boolean).length;

  // Prices or rates ($, euro, pound) and FAQ.
  const PRICE = /(\$|\u20AC|\u00A3)\s?\d[\d,]*(\.\d+)?\s*(\/\s?(hr|hour|mo|month|yr|year))?|\b\d[\d,]*\s?(USD|EUR|GBP)\b|\bper (hour|month|year)\b|\/hr\b/gi;
  const priceMatches = (bodyText.match(PRICE) || []).slice(0, 20);
  out.pricing = { mentions: priceMatches.length, examples: [...new Set(priceMatches.map(clean))].slice(0, 5) };
  const faqHeading = out.headings.find(h => /\bfaqs?\b|frequently asked|common questions/i.test(h.text));
  const details = [...document.querySelectorAll("details")].filter(content);
  const faqSchema = [...document.querySelectorAll('script[type="application/ld+json"]')].some(s => /FAQPage/.test(s.textContent));
  out.faq = { heading: faqHeading ? faqHeading.text : "", position: faqHeading ? faqHeading.position : null, details_count: details.length, faq_schema: faqSchema };

  out.images = [...document.querySelectorAll("img")].filter(content).length;
  out.tables = [...document.querySelectorAll("table")].filter(content).length;

  // The first screen: what shows before any scrolling.
  out.first_screen = {
    height_px: VH,
    headings: out.headings.filter(h => h.top_px < VH).map(h => h.text),
    ctas: out.ctas.filter(c => c.top_px < VH).map(c => c.text),
    form: out.forms.some(f => f.top_px < VH) || out.embeds.some(e => e.kind !== "video" && e.top_px < VH),
  };
  return JSON.stringify(out);
})()
