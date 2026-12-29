// Service Worker MV3 — Bot Ofertas AR (Mercado Libre) v1.4.0
// Escanea hasta 4 páginas en segundo plano SIN abrir pestañas en la ventana del usuario
// ni cerrar el popup. Usa fast-path fetch() + fallback de ventana minimizada (siempre se cierra).

const CACHE_TTL_MS = 3 * 60 * 1000;
const activeScans = new Map(); // scanKey -> Promise

function normalizeScanKey(rawUrl) {
  return String(rawUrl || "").split("#")[0].trim();
}

function buildNextDesdeUrl(curUrl, nextOffset) {
  const raw = String(curUrl || "").split("#")[0].trim();
  if (!raw) return "";
  if (/_Desde_\d+/i.test(raw)) {
    return raw.replace(/_Desde_\d+/i, `_Desde_${nextOffset}`);
  }
  const m = raw.match(/_(OrderId|PriceRange|NoIndex|SHIPPING|ITEM_CONDITION)/i);
  if (m && typeof m.index === "number") {
    return `${raw.slice(0, m.index)}_Desde_${nextOffset}${raw.slice(m.index)}`;
  }
  try {
    const u = new URL(raw);
    const cleanPath = u.pathname.replace(/\/+$/, "");
    u.pathname = `${cleanPath}_Desde_${nextOffset}_NoIndex_True`;
    return u.toString();
  } catch (_) {
    return `${raw.replace(/\/+$/, "")}_Desde_${nextOffset}_NoIndex_True`;
  }
}

function currentOffsetFromUrl(rawUrl) {
  const m = String(rawUrl || "").match(/_Desde_(\d+)/i);
  return m ? parseInt(m[1], 10) : 1;
}

function esperarCargaPestana(tabId, prevUrl = "", timeoutMs = 15000) {
  return new Promise((resolve) => {
    let done = false;
    let sawLoading = false;
    const prevNorm = String(prevUrl || "").split("#")[0];
    const esUrlValida = (u) => {
      const s = String(u || "").split("#")[0];
      if (!s || s === "about:blank" || !s.includes("mercadolibre.com.ar")) return false;
      if (prevNorm && s === prevNorm && !sawLoading) return false;
      return true;
    };
    const finish = (ok) => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      try { chrome.tabs.onUpdated.removeListener(onUpd); } catch (_) {}
      resolve(ok);
    };
    const onUpd = (id, info, tabObj) => {
      if (id !== tabId) return;
      if (info.status === "loading") sawLoading = true;
      if (info.status === "complete" && esUrlValida(tabObj && tabObj.url)) {
        setTimeout(() => finish(true), 450);
      }
    };
    const timer = setTimeout(() => finish(false), timeoutMs);
    chrome.tabs.onUpdated.addListener(onUpd);
    chrome.tabs.get(tabId, (t) => {
      if (!chrome.runtime.lastError && t) {
        if (t.status === "loading") sawLoading = true;
        else if (t.status === "complete" && esUrlValida(t.url)) {
          setTimeout(() => finish(true), 450);
        }
      }
    });
  });
}

async function esperarCardsEnDOM(maxMs = 8000) {
  const tieneContenido = () => Boolean(
    document.querySelector(".poly-card, li.ui-search-layout__item, div.ui-search-result__wrapper, h1.ui-pdp-title")
    || (location.href || "").toLowerCase().includes("account-verification")
    || (location.href || "").toLowerCase().includes("/login")
  );
  try { window.scrollTo(0, 600); } catch (_) {}
  if (tieneContenido()) return true;
  const fin = Date.now() + maxMs;
  while (Date.now() < fin) {
    await new Promise((r) => setTimeout(r, 250));
    try { window.scrollTo(0, 600); } catch (_) {}
    if (tieneContenido()) return true;
  }
  return false;
}

// Inyectada en pestaña ML real (DOM + fallback __PRELOADED_STATE__ + JSON-LD)
function extraerDePaginaMLBg() {
  const host = location.hostname.toLowerCase();
  if (!host.includes("mercadolibre.com.ar")) {
    return { error: "Abrí primero una búsqueda o publicación en mercadolibre.com.ar.", items: [], isListing: false, nextUrl: "", pageUrls: {}, stoppedReason: "" };
  }
  const parseIntPrice = (txt) => {
    const digs = String(txt || "").replace(/[^\d]/g, "");
    return digs ? parseInt(digs, 10) : 0;
  };
  const cleanLink = (href) => {
    if (!href) return "";
    let out = href;
    try { out = new URL(href, location.origin).href; } catch (_) {}
    return out.split("#")[0].split("?")[0].trim();
  };
  const extractMla = (url) => {
    const m = String(url || "").match(/(MLA-?\d+)/i);
    return m ? m[1].toUpperCase().replace("-", "") : "";
  };
  const hashStr = (str) => {
    let h = 0;
    for (let i = 0; i < str.length; i++) { h = ((h << 5) - h) + str.charCodeAt(i); h |= 0; }
    return Math.abs(h).toString(36);
  };
  const detectOfficial = (el) => {
    const sellerEl = el.querySelector(".poly-component__seller, .ui-search-official-store-label, .ui-pdp-seller__header__title, .ui-pdp-media__title");
    const brandEl = el.querySelector(".poly-component__brand");
    const sellerTxt = sellerEl ? (sellerEl.innerText || sellerEl.textContent || "").replace(/\s+/g, " ").trim() : "";
    const brandTxt = brandEl ? (brandEl.innerText || brandEl.textContent || "").replace(/\s+/g, " ").trim() : "";
    const vendedor = (sellerTxt || brandTxt).replace(/^\s*por\s+/i, "").replace(/tienda oficial/i, "").trim();
    const sellerHtml = sellerEl ? sellerEl.innerHTML.toLowerCase() : "";
    const fullHtml = (el.innerHTML || "").toLowerCase();
    let isOfficial = [
      "poly-component__verified", "poly-verified", "verified-badge",
      "official-store", "official_store", "tienda oficial",
      "ui-search-official-store-label", "poly_verified", "icon-verified", "verified_icon",
    ].some((tok) => sellerHtml.includes(tok) || fullHtml.includes(tok));
    if (!isOfficial && sellerEl && sellerEl.querySelector("svg, use, img")) isOfficial = true;
    if (!isOfficial && el.querySelector && el.querySelector("[aria-label*='oficial' i], [aria-label*='verific' i], [class*='verified' i]")) isOfficial = true;
    return { es_tienda_oficial: isOfficial, vendedor };
  };
  const parsePreloadedState = (doc) => {
    const out = [];
    let nextUrl = "";
    const scripts = Array.from(doc.querySelectorAll("script#__PRELOADED_STATE__, script"));
    for (const sc of scripts) {
      let jsonTxt = sc.id === "__PRELOADED_STATE__" ? (sc.textContent || "").trim() : "";
      if (!jsonTxt) {
        const raw = sc.textContent || "";
        const idx = raw.indexOf("__PRELOADED_STATE__");
        if (idx >= 0) {
          const start = raw.indexOf("{", idx);
          if (start >= 0) {
            let depth = 0, inStr = false, esc = false, end = -1;
            for (let i = start; i < raw.length; i++) {
              const ch = raw[i];
              if (inStr) {
                if (esc) esc = false;
                else if (ch === "\\") esc = true;
                else if (ch === "\"") inStr = false;
              } else {
                if (ch === "\"") inStr = true;
                else if (ch === "{") depth++;
                else if (ch === "}") { depth--; if (depth === 0) { end = i + 1; break; } }
              }
            }
            if (end > start) jsonTxt = raw.slice(start, end);
          }
        }
      }
      if (!jsonTxt) continue;
      let st;
      try { st = JSON.parse(jsonTxt); } catch (_) { continue; }
      const init = (st && st.pageState && st.pageState.initialState) || (st && st.initialState) || st;
      const results = Array.isArray(init && init.results) ? init.results : [];
      if (results.length === 0) continue;
      for (const r of results) {
        if (!r || typeof r !== "object") continue;
        let titulo = String(r.title || (r.polycard && r.polycard.metadata && r.polycard.metadata.title) || "").replace(/\s+/g, " ").trim();
        let rawUrl = r.permalink || (r.polycard && r.polycard.metadata && r.polycard.metadata.url) || "";
        if (rawUrl && !/^https?:\/\//i.test(rawUrl) && rawUrl.includes("mercadolibre.com")) {
          rawUrl = "https://" + rawUrl.replace(/^\/+/, "");
        }
        let precio = Number(r.price && (typeof r.price === "object" ? r.price.amount : r.price)) || 0;
        let precio_lista = Number(r.original_price && (typeof r.original_price === "object" ? r.original_price.amount : r.original_price)) || precio;
        let vendedor = String(r.official_store_name || (r.seller && r.seller.nickname) || "").trim();
        let es_tienda_oficial = Boolean(r.official_store_id || r.official_store_name);
        if (r.polycard && Array.isArray(r.polycard.components)) {
          for (const c of r.polycard.components) {
            if (!c || typeof c !== "object") continue;
            if (!titulo && c.title && c.title.text) titulo = String(c.title.text).replace(/\s+/g, " ").trim();
            if (!precio && c.price && c.price.current_price && c.price.current_price.value) {
              precio = Number(c.price.current_price.value) || 0;
              if (c.price.previous_price && c.price.previous_price.value) {
                precio_lista = Number(c.price.previous_price.value) || precio;
              }
            }
            if (c.seller && c.seller.text) {
              if (!vendedor) vendedor = String(c.seller.text).replace(/^\s*por\s+/i, "").replace(/\{icon_cockade\}/gi, "").trim();
              if (/icon_cockade|verified|oficial/i.test(JSON.stringify(c.seller))) es_tienda_oficial = true;
            }
          }
        }
        const link = cleanLink(rawUrl);
        if (!titulo || !link || precio <= 0) continue;
        const mla = extractMla(link) || String(r.id || (r.polycard && r.polycard.metadata && r.polycard.metadata.id) || "").toUpperCase();
        const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
        precio = Math.round(precio);
        precio_lista = Math.max(precio, Math.round(precio_lista || precio));
        const descuento = precio_lista > precio ? Math.round(((precio_lista - precio) / precio_lista) * 100) : 0;
        let imagen = String(r.thumbnail || (r.pictures && r.pictures[0] && r.pictures[0].url) || "").trim();
        if (!imagen && r.polycard && r.polycard.pictures && Array.isArray(r.polycard.pictures.pictures) && r.polycard.pictures.pictures[0] && r.polycard.pictures.pictures[0].id) {
          imagen = `https://http2.mlstatic.com/D_NQ_NP_${r.polycard.pictures.pictures[0].id}-O.webp`;
        }
        out.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor });
      }
      if (init && init.paging && init.paging.next) nextUrl = String(init.paging.next).split("#")[0].trim();
      if (out.length > 0) break;
    }
    return { items: out, nextUrl };
  };
  const extractPagination = (doc) => {
    const pageUrls = {};
    let nextUrl = "";
    const nextEl = doc.querySelector(
      "li.andes-pagination__button--next a[href], a.andes-pagination__link[title*='Siguiente' i], a.andes-pagination__link[aria-label*='Siguiente' i], a.andes-pagination__link[rel='next'], a[rel='next']"
    );
    if (nextEl) {
      const h = (nextEl.getAttribute("href") || "").split("#")[0].trim();
      if (h && !h.startsWith("javascript:")) nextUrl = h;
    }
    for (const a of doc.querySelectorAll(".andes-pagination a[href], nav[aria-label*='Pagin' i] a[href], a[href*='_Desde_']")) {
      const h = (a.getAttribute("href") || "").split("#")[0].trim();
      if (!h || h.startsWith("javascript:")) continue;
      const txt = (a.textContent || "").trim();
      if (/^[2-9]$/.test(txt) && !pageUrls[txt]) pageUrls[txt] = h;
      if (!nextUrl && /siguiente/i.test(`${txt} ${a.getAttribute("title") || ""} ${a.getAttribute("aria-label") || ""}`)) nextUrl = h;
    }
    if (!nextUrl && pageUrls["2"]) nextUrl = pageUrls["2"];
    return { nextUrl, pageUrls };
  };

  const items = [];
  const seen = new Set();
  const cards = Array.from(document.querySelectorAll(".poly-card, li.ui-search-layout__item, div.ui-search-result__wrapper"));
  for (const card of cards) {
    const titleEl = card.querySelector("a.poly-component__title, .poly-component__title, h2.ui-search-item__title, h3.poly-component__title-wrapper a, h3 a");
    if (!titleEl) continue;
    const titulo = (titleEl.innerText || titleEl.textContent || "").replace(/\s+/g, " ").trim();
    if (!titulo) continue;
    const linkEl = (titleEl.tagName === "A" && titleEl.getAttribute("href")) ? titleEl : card.querySelector("a[href*='mercadolibre.com.ar']");
    if (!linkEl) continue;
    const link = cleanLink(linkEl.getAttribute("href") || linkEl.href);
    const mla = extractMla(link);
    const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
    if (seen.has(uid)) continue;
    let precio = 0;
    const curEl = card.querySelector(".poly-price__current, .ui-search-price__second-line");
    if (curEl) {
      const frac = curEl.querySelector(".andes-money-amount__fraction");
      if (frac) precio = parseIntPrice(frac.textContent);
    }
    if (!precio) {
      for (const amt of card.querySelectorAll(".andes-money-amount")) {
        if (amt.closest("[class*='installment'], [class*='cuota'], [class*='previous'], [class*='discount'], s")) continue;
        const frac = amt.querySelector(".andes-money-amount__fraction");
        if (frac) { precio = parseIntPrice(frac.textContent); if (precio > 0) break; }
      }
    }
    if (precio <= 0) continue;
    let precio_lista = precio;
    const oldEl = card.querySelector("s.andes-money-amount .andes-money-amount__fraction, .andes-money-amount--previous .andes-money-amount__fraction");
    if (oldEl) { const pl = parseIntPrice(oldEl.textContent); if (pl > precio) precio_lista = pl; }
    let descuento = precio_lista > precio ? Math.round(((precio_lista - precio) / precio_lista) * 100) : 0;
    if (!descuento) {
      const dEl = card.querySelector(".andes-money-amount__discount, .poly-price__disc_label");
      if (dEl) { const md = (dEl.textContent || "").match(/(\d+)\s*%/); if (md) descuento = parseInt(md[1], 10); }
    }
    let imagen = "";
    const imgEl = card.querySelector("img.poly-component__picture, img.ui-search-result-image__element, img");
    if (imgEl) {
      const cand = imgEl.getAttribute("data-src") || imgEl.getAttribute("src") || "";
      if (cand.startsWith("http")) imagen = cand;
    }
    const { es_tienda_oficial, vendedor } = detectOfficial(card);
    seen.add(uid);
    items.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor });
  }

  const { nextUrl: domNextUrl, pageUrls } = extractPagination(document);
  let nextUrl = domNextUrl;
  if (items.length === 0) {
    const pre = parsePreloadedState(document);
    if (pre.items.length > 0) {
      return { error: "", items: pre.items, isListing: true, cardsCount: pre.items.length, nextUrl: nextUrl || pre.nextUrl, pageUrls, stoppedReason: "" };
    }
  }
  let stoppedReason = "";
  const curLow = (location.href || "").toLowerCase();
  if (items.length === 0 && (curLow.includes("account-verification") || curLow.includes("/login") || curLow.includes("captcha"))) {
    stoppedReason = "ML pidió verificación";
  }
  if (items.length === 0 && !stoppedReason) {
    const h1 = document.querySelector("h1.ui-pdp-title");
    if (h1) {
      const titulo = h1.innerText.replace(/\s+/g, " ").trim();
      const link = cleanLink(location.href);
      const mla = extractMla(link);
      const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
      let precio = 0;
      const pEl = document.querySelector(".ui-pdp-price__second-line .andes-money-amount__fraction, .ui-pdp-price__main-container .andes-money-amount__fraction");
      if (pEl) precio = parseIntPrice(pEl.textContent);
      if (precio > 0) {
        let precio_lista = precio;
        const oldEl = document.querySelector(".ui-pdp-price__original-value .andes-money-amount__fraction, s.andes-money-amount .andes-money-amount__fraction");
        if (oldEl) { const pl = parseIntPrice(oldEl.textContent); if (pl > precio) precio_lista = pl; }
        const descuento = precio_lista > precio ? Math.round(((precio_lista - precio) / precio_lista) * 100) : 0;
        const imgEl = document.querySelector(".ui-pdp-gallery__figure__image");
        const imagen = imgEl && (imgEl.src || "").startsWith("http") ? imgEl.src : "";
        const { es_tienda_oficial, vendedor } = detectOfficial(document.querySelector(".ui-pdp-seller, .ui-pdp-header__info-container") || document.body);
        items.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor });
      }
    }
  }
  return { error: "", items, isListing: items.length > 0, cardsCount: items.length, nextUrl, pageUrls, stoppedReason };
}

// Fast-path vía fetch() same-origin (DOM + __PRELOADED_STATE__ + JSON-LD)
async function extraerUrlPorFetchBg(absUrl) {
  try {
    const resp = await fetch(absUrl, {
      credentials: "include",
      headers: { Accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" },
    });
    const finalLow = (resp.url || "").toLowerCase();
    if (finalLow.includes("account-verification") || finalLow.includes("/login") || finalLow.includes("captcha")) {
      return { blocked: true, reason: "ML pidió verificación", items: [], nextUrl: "", pageUrls: {}, cardsCount: 0 };
    }
    if (!resp.ok || resp.status === 403 || resp.status === 429) {
      return { blocked: resp.status === 403 || resp.status === 429, reason: `HTTP ${resp.status}`, items: [], nextUrl: "", pageUrls: {}, cardsCount: 0 };
    }
    const htmlText = await resp.text();
    if (/account-verification|suspicious_traffic|g-recaptcha|hcaptcha|cf-turnstile/i.test(htmlText) && !htmlText.includes("poly-card")) {
      return { blocked: true, reason: "ML pidió verificación", items: [], nextUrl: "", pageUrls: {}, cardsCount: 0 };
    }
    const doc = new DOMParser().parseFromString(htmlText, "text/html");
    const parseIntPrice = (txt) => {
      const digs = String(txt || "").replace(/[^\d]/g, "");
      return digs ? parseInt(digs, 10) : 0;
    };
    const cleanLink = (href) => {
      if (!href) return "";
      let out = href;
      try { out = new URL(href, location.origin).href; } catch (_) {}
      return out.split("#")[0].split("?")[0].trim();
    };
    const extractMla = (url) => {
      const m = String(url || "").match(/(MLA-?\d+)/i);
      return m ? m[1].toUpperCase().replace("-", "") : "";
    };
    const hashStr = (str) => {
      let h = 0;
      for (let i = 0; i < str.length; i++) { h = ((h << 5) - h) + str.charCodeAt(i); h |= 0; }
      return Math.abs(h).toString(36);
    };
    const detectOfficial = (el) => {
      const sellerEl = el.querySelector(".poly-component__seller, .ui-search-official-store-label, .ui-pdp-seller__header__title, .ui-pdp-media__title");
      const brandEl = el.querySelector(".poly-component__brand");
      const sellerTxt = sellerEl ? (sellerEl.innerText || sellerEl.textContent || "").replace(/\s+/g, " ").trim() : "";
      const brandTxt = brandEl ? (brandEl.innerText || brandEl.textContent || "").replace(/\s+/g, " ").trim() : "";
      const vendedor = (sellerTxt || brandTxt).replace(/^\s*por\s+/i, "").replace(/tienda oficial/i, "").trim();
      const sellerHtml = sellerEl ? sellerEl.innerHTML.toLowerCase() : "";
      const fullHtml = (el.innerHTML || "").toLowerCase();
      let isOfficial = [
        "poly-component__verified", "poly-verified", "verified-badge",
        "official-store", "official_store", "tienda oficial",
        "ui-search-official-store-label", "poly_verified", "icon-verified", "verified_icon",
      ].some((tok) => sellerHtml.includes(tok) || fullHtml.includes(tok));
      if (!isOfficial && sellerEl && sellerEl.querySelector("svg, use, img")) isOfficial = true;
      if (!isOfficial && el.querySelector && el.querySelector("[aria-label*='oficial' i], [aria-label*='verific' i], [class*='verified' i]")) isOfficial = true;
      return { es_tienda_oficial: isOfficial, vendedor };
    };

    const items = [];
    const seen = new Set();
    const cards = Array.from(doc.querySelectorAll(".poly-card, li.ui-search-layout__item, div.ui-search-result__wrapper"));
    for (const card of cards) {
      const titleEl = card.querySelector("a.poly-component__title, .poly-component__title, h2.ui-search-item__title, h3.poly-component__title-wrapper a, h3 a");
      if (!titleEl) continue;
      const titulo = (titleEl.innerText || titleEl.textContent || "").replace(/\s+/g, " ").trim();
      if (!titulo) continue;
      const linkEl = (titleEl.tagName === "A" && titleEl.getAttribute("href")) ? titleEl : card.querySelector("a[href*='mercadolibre.com.ar']");
      if (!linkEl) continue;
      const link = cleanLink(linkEl.getAttribute("href") || linkEl.href);
      const mla = extractMla(link);
      const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
      if (seen.has(uid)) continue;
      let precio = 0;
      const curEl = card.querySelector(".poly-price__current, .ui-search-price__second-line");
      if (curEl) {
        const frac = curEl.querySelector(".andes-money-amount__fraction");
        if (frac) precio = parseIntPrice(frac.textContent);
      }
      if (!precio) {
        for (const amt of card.querySelectorAll(".andes-money-amount")) {
          if (amt.closest("[class*='installment'], [class*='cuota'], [class*='previous'], [class*='discount'], s")) continue;
          const frac = amt.querySelector(".andes-money-amount__fraction");
          if (frac) { precio = parseIntPrice(frac.textContent); if (precio > 0) break; }
        }
      }
      if (precio <= 0) continue;
      let precio_lista = precio;
      const oldEl = card.querySelector("s.andes-money-amount .andes-money-amount__fraction, .andes-money-amount--previous .andes-money-amount__fraction");
      if (oldEl) { const pl = parseIntPrice(oldEl.textContent); if (pl > precio) precio_lista = pl; }
      let descuento = precio_lista > precio ? Math.round(((precio_lista - precio) / precio_lista) * 100) : 0;
      if (!descuento) {
        const dEl = card.querySelector(".andes-money-amount__discount, .poly-price__disc_label");
        if (dEl) { const md = (dEl.textContent || "").match(/(\d+)\s*%/); if (md) descuento = parseInt(md[1], 10); }
      }
      let imagen = "";
      const imgEl = card.querySelector("img.poly-component__picture, img.ui-search-result-image__element, img");
      if (imgEl) {
        const cand = imgEl.getAttribute("data-src") || imgEl.getAttribute("src") || "";
        if (cand.startsWith("http")) imagen = cand;
      }
      const { es_tienda_oficial, vendedor } = detectOfficial(card);
      seen.add(uid);
      items.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor });
    }

    const pageUrls = {};
    const nextEl = doc.querySelector("li.andes-pagination__button--next a[href], a.andes-pagination__link[title*='Siguiente' i], a.andes-pagination__link[aria-label*='Siguiente' i], a.andes-pagination__link[rel='next'], a[rel='next']");
    let nextUrl = nextEl ? (nextEl.getAttribute("href") || "").split("#")[0].trim() : "";
    for (const a of doc.querySelectorAll(".andes-pagination a[href], nav[aria-label*='Pagin' i] a[href], a[href*='_Desde_']")) {
      const h = (a.getAttribute("href") || "").split("#")[0].trim();
      if (!h || h.startsWith("javascript:")) continue;
      const txt = (a.textContent || "").trim();
      if (/^[2-9]$/.test(txt) && !pageUrls[txt]) pageUrls[txt] = h;
      if (!nextUrl && /siguiente/i.test(`${txt} ${a.getAttribute("title") || ""} ${a.getAttribute("aria-label") || ""}`)) nextUrl = h;
    }

    // Fallback JSON-LD
    if (items.length === 0) {
      for (const sc of doc.querySelectorAll('script[type="application/ld+json"]')) {
        try {
          const data = JSON.parse(sc.textContent || "{}");
          const nodes = Array.isArray(data) ? data : (data["@graph"] || [data]);
          for (const node of nodes) {
            if (!node || typeof node !== "object") continue;
            const list = node["@type"] === "ItemList" && Array.isArray(node.itemListElement)
              ? node.itemListElement.map((x) => x.item || x)
              : [node];
            for (const p of list) {
              if (!p || p["@type"] !== "Product") continue;
              const titulo = String(p.name || "").trim();
              const offer = Array.isArray(p.offers) ? p.offers[0] : (p.offers || {});
              const link = cleanLink(offer.url || p.url || "");
              const precio = Math.round(Number(offer.price) || 0);
              if (!titulo || !link || precio <= 0) continue;
              const mla = extractMla(link);
              const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
              if (seen.has(uid)) continue;
              seen.add(uid);
              const imagen = Array.isArray(p.image) ? (p.image[0] || "") : String(p.image || "");
              items.push({ uid, titulo, precio, precio_lista: precio, descuento: 0, link, imagen, es_tienda_oficial: false, vendedor: "" });
            }
          }
        } catch (_) {}
      }
    }

    // Fallback __PRELOADED_STATE__
    if (items.length === 0) {
      const scripts = Array.from(doc.querySelectorAll("script#__PRELOADED_STATE__, script"));
      for (const sc of scripts) {
        let jsonTxt = sc.id === "__PRELOADED_STATE__" ? (sc.textContent || "").trim() : "";
        if (!jsonTxt) {
          const raw = sc.textContent || "";
          const idx = raw.indexOf("__PRELOADED_STATE__");
          if (idx >= 0) {
            const start = raw.indexOf("{", idx);
            if (start >= 0) {
              let depth = 0, inStr = false, esc = false, end = -1;
              for (let i = start; i < raw.length; i++) {
                const ch = raw[i];
                if (inStr) {
                  if (esc) esc = false;
                  else if (ch === "\\") esc = true;
                  else if (ch === "\"") inStr = false;
                } else {
                  if (ch === "\"") inStr = true;
                  else if (ch === "{") depth++;
                  else if (ch === "}") { depth--; if (depth === 0) { end = i + 1; break; } }
                }
              }
              if (end > start) jsonTxt = raw.slice(start, end);
            }
          }
        }
        if (!jsonTxt) continue;
        let st;
        try { st = JSON.parse(jsonTxt); } catch (_) { continue; }
        const init = (st && st.pageState && st.pageState.initialState) || (st && st.initialState) || st;
        const results = Array.isArray(init && init.results) ? init.results : [];
        for (const r of results) {
          if (!r || typeof r !== "object") continue;
          let titulo = String(r.title || (r.polycard && r.polycard.metadata && r.polycard.metadata.title) || "").replace(/\s+/g, " ").trim();
          let rawUrl = r.permalink || (r.polycard && r.polycard.metadata && r.polycard.metadata.url) || "";
          if (rawUrl && !/^https?:\/\//i.test(rawUrl) && rawUrl.includes("mercadolibre.com")) rawUrl = "https://" + rawUrl.replace(/^\/+/, "");
          let precio = Number(r.price && (typeof r.price === "object" ? r.price.amount : r.price)) || 0;
          let precio_lista = Number(r.original_price && (typeof r.original_price === "object" ? r.original_price.amount : r.original_price)) || precio;
          let vendedor = String(r.official_store_name || (r.seller && r.seller.nickname) || "").trim();
          let es_tienda_oficial = Boolean(r.official_store_id || r.official_store_name);
          if (r.polycard && Array.isArray(r.polycard.components)) {
            for (const c of r.polycard.components) {
              if (!c || typeof c !== "object") continue;
              if (!titulo && c.title && c.title.text) titulo = String(c.title.text).replace(/\s+/g, " ").trim();
              if (!precio && c.price && c.price.current_price && c.price.current_price.value) {
                precio = Number(c.price.current_price.value) || 0;
                if (c.price.previous_price && c.price.previous_price.value) precio_lista = Number(c.price.previous_price.value) || precio;
              }
              if (c.seller && c.seller.text) {
                if (!vendedor) vendedor = String(c.seller.text).replace(/^\s*por\s+/i, "").replace(/\{icon_cockade\}/gi, "").trim();
                if (/icon_cockade|verified|oficial/i.test(JSON.stringify(c.seller))) es_tienda_oficial = true;
              }
            }
          }
          const link = cleanLink(rawUrl);
          if (!titulo || !link || precio <= 0) continue;
          const mla = extractMla(link) || String(r.id || (r.polycard && r.polycard.metadata && r.polycard.metadata.id) || "").toUpperCase();
          const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
          if (seen.has(uid)) continue;
          precio = Math.round(precio);
          precio_lista = Math.max(precio, Math.round(precio_lista || precio));
          const descuento = precio_lista > precio ? Math.round(((precio_lista - precio) / precio_lista) * 100) : 0;
          let imagen = String(r.thumbnail || (r.pictures && r.pictures[0] && r.pictures[0].url) || "").trim();
          if (!imagen && r.polycard && r.polycard.pictures && Array.isArray(r.polycard.pictures.pictures) && r.polycard.pictures.pictures[0] && r.polycard.pictures.pictures[0].id) {
            imagen = `https://http2.mlstatic.com/D_NQ_NP_${r.polycard.pictures.pictures[0].id}-O.webp`;
          }
          seen.add(uid);
          items.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor });
        }
        if (!nextUrl && init && init.paging && init.paging.next) nextUrl = String(init.paging.next).split("#")[0].trim();
        if (items.length > 0) break;
      }
    }
    return { blocked: false, reason: "", items, nextUrl, pageUrls, cardsCount: items.length };
  } catch (_) {
    return { blocked: false, reason: "error de red", items: [], nextUrl: "", pageUrls: {}, cardsCount: 0 };
  }
}

function broadcast(msg) {
  try {
    chrome.runtime.sendMessage(msg).catch(() => {});
  } catch (_) {}
}

async function runScan4Pages({ tabId, baseUrl, limitPages = 4, forceRefresh = false }) {
  const scanKey = normalizeScanKey(baseUrl);
  const cacheKey = `scan_cache_${scanKey}`;

  if (!forceRefresh && chrome.storage && chrome.storage.session) {
    try {
      const cachedWrap = await chrome.storage.session.get(cacheKey);
      const cached = cachedWrap && cachedWrap[cacheKey];
      if (cached && cached.exp > Date.now() && Array.isArray(cached.items) && cached.items.length > 0) {
        broadcast({
          type: "SCAN_PROGRESS",
          scanKey,
          page: cached.pagesRead,
          limitPages,
          pagesRead: cached.pagesRead,
          items: cached.items,
          stoppedReason: cached.stoppedReason || "",
          done: true,
          fromCache: true,
        });
        return {
          ok: true,
          fromCache: true,
          scanKey,
          items: cached.items,
          pagesRead: cached.pagesRead,
          stoppedReason: cached.stoppedReason || "",
        };
      }
    } catch (_) {}
  }

  const allItems = [];
  const seenUids = new Set();
  const merge = (arr) => {
    let added = 0;
    for (const it of arr || []) {
      if (!it || !it.uid || seenUids.has(it.uid)) continue;
      seenUids.add(it.uid);
      allItems.push(it);
      added++;
    }
    return added;
  };

  let pagesRead = 0;
  let stoppedReason = "";
  let origWinId = null;
  let bgTabId = null;
  let lastBgUrl = "";

  try {
    try {
      const origTab = await chrome.tabs.get(tabId);
      origWinId = origTab && typeof origTab.windowId === "number" ? origTab.windowId : null;
    } catch (_) {}

    const res1 = await chrome.scripting.executeScript({
      target: { tabId },
      func: extraerDePaginaMLBg,
    });
    const p1 = res1 && res1[0] ? res1[0].result : null;
    if (!p1 || p1.error) {
      return { ok: false, error: (p1 && p1.error) || "Abrí una búsqueda en mercadolibre.com.ar." };
    }
    merge(p1.items || []);
    pagesRead = 1;
    stoppedReason = p1.stoppedReason || "";
    broadcast({
      type: "SCAN_PROGRESS",
      scanKey,
      page: 1,
      limitPages,
      pagesRead,
      items: allItems,
      stoppedReason,
      done: limitPages <= 1 || !p1.isListing || Boolean(stoppedReason),
    });

    if (limitPages > 1 && p1.isListing && !stoppedReason) {
      let curUrl = scanKey;
      const startOffset = currentOffsetFromUrl(curUrl);
      const knownPageUrls = Object.assign({}, p1.pageUrls || {});
      let nextUrl = p1.nextUrl || knownPageUrls["2"] || (p1.cardsCount >= 24 ? buildNextDesdeUrl(curUrl, startOffset + 48) : "");
      const visitedUrls = new Set([curUrl]);
      let useBgTabOnly = false;

      const pageCounts = [allItems.length];
      for (let p = 2; p <= limitPages; p++) {
        if (!nextUrl && knownPageUrls[String(p)]) nextUrl = knownPageUrls[String(p)];
        if (!nextUrl) break;
        let absNext = "";
        try {
          absNext = new URL(nextUrl, curUrl).href.split("#")[0];
        } catch (_) {
          break;
        }
        if (visitedUrls.has(absNext)) break;
        visitedUrls.add(absNext);

        broadcast({
          type: "SCAN_PROGRESS",
          scanKey,
          page: p,
          limitPages,
          pagesRead,
          items: allItems,
          stoppedReason: "",
          loadingPage: p,
          done: false,
        });

        let pageData = null;

        // 1) Fast-path: fetch() same-origin desde la pestaña actual (sin abrir nada)
        if (!useBgTabOnly) {
          try {
            const fRes = await chrome.scripting.executeScript({
              target: { tabId },
              func: extraerUrlPorFetchBg,
              args: [absNext],
            });
            const fd = fRes && fRes[0] ? fRes[0].result : null;
            if (fd && fd.blocked) {
              stoppedReason = fd.reason || `ML pidió verificación en pág ${p}`;
              break;
            }
            if (fd && fd.cardsCount > 0) {
              pageData = {
                items: fd.items,
                nextUrl: fd.nextUrl,
                pageUrls: fd.pageUrls || {},
                cardsCount: fd.cardsCount,
                stoppedReason: "",
              };
            }
          } catch (_) {}
        }

        // 2) Fallback robusto Windows: pestaña INACTIVA (active: false) en la misma ventana.
        //    NUNCA roba foco ni cierra el popup, y se borra siempre en finally.
        if (!pageData || pageData.cardsCount === 0) {
          useBgTabOnly = true;
          try {
            if (bgTabId === null) {
              const createOpts = { url: absNext, active: false };
              if (origWinId !== null) createOpts.windowId = origWinId;
              const newTab = await chrome.tabs.create(createOpts);
              bgTabId = newTab && typeof newTab.id === "number" ? newTab.id : null;
              lastBgUrl = "";
            } else {
              await chrome.tabs.update(bgTabId, { url: absNext, active: false });
            }
            if (bgTabId === null) {
              stoppedReason = `no se pudo abrir pestaña auxiliar en pág ${p}`;
              break;
            }
            await esperarCargaPestana(bgTabId, lastBgUrl, 15000);
            lastBgUrl = absNext;
            await chrome.scripting.executeScript({
              target: { tabId: bgTabId },
              func: esperarCardsEnDOM,
              args: [8000],
            }).catch(() => {});
            let bgRes = await chrome.scripting.executeScript({
              target: { tabId: bgTabId },
              func: extraerDePaginaMLBg,
            });
            let bd = bgRes && bgRes[0] ? bgRes[0].result : null;
            if (bd && !bd.stoppedReason && !bd.cardsCount) {
              await new Promise((r) => setTimeout(r, 1500));
              bgRes = await chrome.scripting.executeScript({
                target: { tabId: bgTabId },
                func: extraerDePaginaMLBg,
              });
              bd = bgRes && bgRes[0] ? bgRes[0].result : null;
            }
            if (!bd || bd.stoppedReason) {
              stoppedReason = (bd && bd.stoppedReason) ? `${bd.stoppedReason} en pág ${p}` : `sin respuesta en pág ${p}`;
              break;
            }
            if (!bd.cardsCount) {
              stoppedReason = `sin más resultados en pág ${p}`;
              break;
            }
            pageData = bd;
          } catch (e) {
            stoppedReason = `no se pudo leer pág ${p}`;
            break;
          }
        }

        if (pageData.pageUrls) Object.assign(knownPageUrls, pageData.pageUrls);
        const added = merge(pageData.items || []);
        pageCounts.push(added);
        pagesRead = p;
        broadcast({
          type: "SCAN_PROGRESS",
          scanKey,
          page: p,
          limitPages,
          pagesRead,
          pageCounts,
          items: allItems,
          stoppedReason: "",
          done: false,
        });
        if (added === 0 && pageData.cardsCount === 0) {
          stoppedReason = `sin más resultados en pág ${p}`;
          break;
        }
        curUrl = absNext;
        nextUrl = pageData.nextUrl || knownPageUrls[String(p + 1)] || (pageData.cardsCount >= 24 ? buildNextDesdeUrl(curUrl, startOffset + p * 48) : "");
      }

      // Solo cachear corridas completas (NUNCA cachear un corte en pág 2)
      const cacheValido = allItems.length > 0 && (pagesRead >= limitPages || (pagesRead > 1 && !stoppedReason));
      if (cacheValido && chrome.storage && chrome.storage.session) {
        try {
          await chrome.storage.session.set({
            [cacheKey]: {
              exp: Date.now() + CACHE_TTL_MS,
              items: allItems,
              pagesRead,
              pageCounts,
              stoppedReason,
            },
          });
        } catch (_) {}
      }

      broadcast({
        type: "SCAN_PROGRESS",
        scanKey,
        page: pagesRead,
        limitPages,
        pagesRead,
        pageCounts,
        items: allItems,
        stoppedReason,
        done: true,
      });

      return { ok: true, scanKey, items: allItems, pagesRead, pageCounts, stoppedReason };
    }

    broadcast({
      type: "SCAN_PROGRESS",
      scanKey,
      page: pagesRead,
      limitPages,
      pagesRead,
      pageCounts: [allItems.length],
      items: allItems,
      stoppedReason,
      done: true,
    });

    return { ok: true, scanKey, items: allItems, pagesRead, pageCounts: [allItems.length], stoppedReason };
  } finally {
    if (bgTabId !== null) {
      try { await chrome.tabs.remove(bgTabId); } catch (_) {}
    }
  }
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!msg || msg.action !== "SCAN_4_PAGES") return false;
  const scanKey = normalizeScanKey(msg.baseUrl);
  if (activeScans.has(scanKey) && !msg.forceRefresh) {
    activeScans.get(scanKey).then(sendResponse).catch((e) => sendResponse({ ok: false, error: String(e) }));
    return true;
  }
  const p = runScan4Pages(msg);
  activeScans.set(scanKey, p);
  p.then(sendResponse)
    .catch((e) => sendResponse({ ok: false, error: e && e.message ? e.message : String(e) }))
    .finally(() => {
      if (activeScans.get(scanKey) === p) activeScans.delete(scanKey);
    });
  return true;
});
