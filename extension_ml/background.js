// Service Worker MV3 — Bot Ofertas AR (Mercado Libre) v1.4.4
// Escanea hasta 4 páginas seguidas SIN abrir NI cerrar pestañas o ventanas del navegador.
// Usa: 1) DOM/estado de la pestaña actual, 2) fetch() same-origin con parser Nordic (_n.ctx.r) + __PRELOADED_STATE__ + JSON-LD + DOM,
//      3) fallback de iframe oculto temporal dentro de la misma pestaña (siempre eliminado en finally).

const CACHE_TTL_MS = 3 * 60 * 1000;
const activeScans = new Map();     // scanKey -> Promise
const activeTabScans = new Map();  // tabId -> Promise

function normalizeScanKey(rawUrl) {
  return String(rawUrl || "").split("#")[0].trim();
}

function stripDesdeFromUrl(rawUrl) {
  const s = normalizeScanKey(rawUrl);
  if (!s) return "";
  return s.replace(/_Desde_\d+/gi, "").replace(/__+/g, "_").replace(/\/_+$/, "/");
}

function currentOffsetFromUrl(rawUrl) {
  const m = String(rawUrl || "").match(/_Desde_(\d+)/i);
  return m ? parseInt(m[1], 10) : 1;
}

function buildNextDesdeUrl(curUrl, nextOffset) {
  const raw = normalizeScanKey(curUrl);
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

// Helper reutilizable (serializado dentro de executeScript) para extraer ítems desde HTML/scripts Nordic (_n.ctx.r) o __PRELOADED_STATE__
function parseStateObjectsFromDoc(doc, helpers) {
  const { cleanLink, extractMla, hashStr } = helpers;
  const items = [];
  const seen = new Set();
  let nextUrl = "";

  const extractBalancedJson = (raw, anchorIdx) => {
    const start = raw.indexOf("{", anchorIdx);
    if (start < 0) return "";
    let depth = 0;
    let inStr = false;
    let esc = false;
    for (let i = start; i < raw.length; i++) {
      const ch = raw[i];
      if (inStr) {
        if (esc) esc = false;
        else if (ch === "\\") esc = true;
        else if (ch === '"') inStr = false;
      } else {
        if (ch === '"') inStr = true;
        else if (ch === "{") depth++;
        else if (ch === "}") {
          depth--;
          if (depth === 0) return raw.slice(start, i + 1);
        }
      }
    }
    return "";
  };

  const findResultsContainer = (root, maxDepth = 6) => {
    if (!root || typeof root !== "object") return null;
    const directCandidates = [
      root && root.appProps && root.appProps.pageProps && root.appProps.pageProps.initialState,
      root && root.pageProps && root.pageProps.initialState,
      root && root.pageState && root.pageState.initialState,
      root && root.initialState,
      root,
    ];
    for (const c of directCandidates) {
      if (c && typeof c === "object" && Array.isArray(c.results) && c.results.length > 0) {
        const first = c.results[0];
        if (first && typeof first === "object" && (first.polycard || first.title || first.permalink || first.id)) {
          return c;
        }
      }
    }
    const queue = [{ obj: root, depth: 0 }];
    const visited = new Set();
    while (queue.length > 0) {
      const { obj, depth } = queue.shift();
      if (!obj || typeof obj !== "object" || depth > maxDepth || visited.has(obj)) continue;
      visited.add(obj);
      if (Array.isArray(obj.results) && obj.results.length > 0) {
        const f = obj.results[0];
        if (f && typeof f === "object" && (f.polycard || f.title || f.permalink || f.id)) {
          return obj;
        }
      }
      if (depth < maxDepth) {
        const keys = Object.keys(obj);
        for (let i = 0; i < keys.length && i < 40; i++) {
          const val = obj[keys[i]];
          if (val && typeof val === "object" && !Array.isArray(val)) {
            queue.push({ obj: val, depth: depth + 1 });
          }
        }
      }
    }
    return null;
  };

  const pushResultObj = (r) => {
    if (!r || typeof r !== "object") return;
    let titulo = String(
      r.title ||
      (r.polycard && r.polycard.metadata && r.polycard.metadata.title) ||
      ""
    ).replace(/\s+/g, " ").trim();
    let rawUrl =
      r.permalink ||
      (r.polycard && r.polycard.metadata && r.polycard.metadata.url) ||
      "";
    if (rawUrl && !/^https?:\/\//i.test(rawUrl)) {
      if (rawUrl.startsWith("/")) rawUrl = "https://www.mercadolibre.com.ar" + rawUrl;
      else if (rawUrl.includes("mercadolibre.com")) rawUrl = "https://" + rawUrl.replace(/^\/+/, "");
    }
    let precio = Number(r.price && (typeof r.price === "object" ? (r.price.amount || r.price.value) : r.price)) || 0;
    let precio_lista = Number(r.original_price && (typeof r.original_price === "object" ? (r.original_price.amount || r.original_price.value) : r.original_price)) || precio;
    let vendedor = String(r.official_store_name || (r.seller && r.seller.nickname) || "").trim();
    let es_tienda_oficial = Boolean(r.official_store_id || r.official_store_name);
    if (r.polycard && Array.isArray(r.polycard.components)) {
      for (const c of r.polycard.components) {
        if (!c || typeof c !== "object") continue;
        if (!titulo && c.title && c.title.text) {
          titulo = String(c.title.text).replace(/\s+/g, " ").trim();
        }
        if (c.price) {
          if (!precio && c.price.current_price && c.price.current_price.value) {
            precio = Number(c.price.current_price.value) || 0;
          }
          if (c.price.previous_price && c.price.previous_price.value) {
            const pl = Number(c.price.previous_price.value) || 0;
            if (pl > precio_lista) precio_lista = pl;
          }
        }
        if (c.seller && c.seller.text) {
          if (!vendedor) {
            vendedor = String(c.seller.text)
              .replace(/^\s*por\s+/i, "")
              .replace(/\{icon_cockade\}/gi, "")
              .trim();
          }
          if (/icon_cockade|verified|oficial/i.test(JSON.stringify(c.seller))) {
            es_tienda_oficial = true;
          }
        }
      }
    }
    const link = cleanLink(rawUrl);
    if (!titulo || !link || precio <= 0) return;
    const mla = extractMla(link) || String(r.id || (r.polycard && r.polycard.metadata && r.polycard.metadata.id) || "").toUpperCase();
    const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
    if (seen.has(uid)) return;
    precio = Math.round(precio);
    precio_lista = Math.max(precio, Math.round(precio_lista || precio));
    const descuento = precio_lista > precio ? Math.round(((precio_lista - precio) / precio_lista) * 100) : 0;
    let imagen = String(r.thumbnail || (r.pictures && r.pictures[0] && r.pictures[0].url) || "").trim();
    if (!imagen && r.polycard && r.polycard.pictures && Array.isArray(r.polycard.pictures.pictures) && r.polycard.pictures.pictures[0]) {
      const pic0 = r.polycard.pictures.pictures[0];
      if (pic0.id) imagen = `https://http2.mlstatic.com/D_NQ_NP_${pic0.id}-O.webp`;
      else if (pic0.url) imagen = String(pic0.url);
    }
    seen.add(uid);
    items.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor });
  };

  const scripts = Array.from(doc.querySelectorAll("script#__NORDIC_RENDERING_CTX__, script#__PRELOADED_STATE__, script"));
  for (const sc of scripts) {
    const raw = sc.textContent || "";
    if (!raw || raw.length < 30) continue;
    let jsonTxt = "";
    if (sc.id === "__PRELOADED_STATE__" && raw.trim().startsWith("{")) {
      jsonTxt = raw.trim();
    } else if (sc.id === "__NORDIC_RENDERING_CTX__" || raw.includes("_n.ctx.r")) {
      const idx = raw.indexOf("_n.ctx.r");
      jsonTxt = idx >= 0 ? extractBalancedJson(raw, idx) : (raw.trim().startsWith("{") ? raw.trim() : "");
    } else if (raw.includes("__PRELOADED_STATE__")) {
      jsonTxt = extractBalancedJson(raw, raw.indexOf("__PRELOADED_STATE__"));
    }
    if (!jsonTxt) continue;
    let st;
    try { st = JSON.parse(jsonTxt); } catch (_) { continue; }
    const init = findResultsContainer(st);
    if (!init || !Array.isArray(init.results)) continue;
    for (const r of init.results) pushResultObj(r);
    if (!nextUrl) {
      if (init.pagination && init.pagination.next_page && init.pagination.next_page.url) {
        nextUrl = String(init.pagination.next_page.url).split("#")[0].trim();
      } else if (init.pagination && typeof init.pagination.next === "string") {
        nextUrl = init.pagination.next.split("#")[0].trim();
      } else if (init.paging && typeof init.paging.next === "string") {
        nextUrl = init.paging.next.split("#")[0].trim();
      }
    }
    if (items.length > 0) break;
  }

  return { items, nextUrl };
}

// Inyectada en la pestaña actual de ML (o evaluada sobre un frame hijo)
function extraerDePaginaMLBg() {
  const host = location.hostname.toLowerCase();
  if (!host.includes("mercadolibre.com.ar")) {
    return { error: "Abrí primero una búsqueda o publicación en mercadolibre.com.ar.", items: [], isListing: false, nextUrl: "", pageUrls: {}, stoppedReason: "", noMoreResults: false };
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
  const isEmptyPage = (doc) => {
    if (doc.querySelector(".ui-search-rescue, .ui-search-empty, .ui-search-zrp")) return true;
    const bodyTxt = doc.body ? (doc.body.textContent || "") : "";
    return /no hay publicaciones que coincidan|us[aá] t[eé]rminos m[aá]s generales/i.test(bodyTxt);
  };

  const items = [];
  const seen = new Set();
  const cards = Array.from(document.querySelectorAll(".poly-card, li.ui-search-layout__item, div.ui-search-result__wrapper"));
  for (const card of cards) {
    const titleEl = card.querySelector("a.poly-component__title, .poly-component__title, h2.ui-search-item__title, h3.poly-component__title-wrapper a, h3 a");
    if (!titleEl) continue;
    const titulo = (titleEl.innerText || titleEl.textContent || "").replace(/\s+/g, " ").trim();
    if (!titulo) continue;
    const linkEl = (titleEl.tagName === "A" && titleEl.getAttribute("href"))
      ? titleEl
      : (titleEl.querySelector && titleEl.querySelector("a[href]")
        ? titleEl.querySelector("a[href]")
        : card.querySelector("a.poly-component__title[href], a[href*='MLA'], a[href*='mercadolibre'], a[href^='/']"));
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
  let noMoreResults = false;

  if (items.length === 0) {
    // Fallback Nordic (_n.ctx.r) + __PRELOADED_STATE__
    const scripts = Array.from(document.querySelectorAll("script#__NORDIC_RENDERING_CTX__, script#__PRELOADED_STATE__, script"));
    const extractBal = (raw, anchorIdx) => {
      const start = raw.indexOf("{", anchorIdx);
      if (start < 0) return "";
      let depth = 0, inStr = false, esc = false;
      for (let i = start; i < raw.length; i++) {
        const ch = raw[i];
        if (inStr) { if (esc) esc = false; else if (ch === "\\") esc = true; else if (ch === '"') inStr = false; }
        else { if (ch === '"') inStr = true; else if (ch === "{") depth++; else if (ch === "}") { depth--; if (depth === 0) return raw.slice(start, i + 1); } }
      }
      return "";
    };
    const findInit = (root, maxD = 6) => {
      if (!root || typeof root !== "object") return null;
      const ds = [
        root.appProps && root.appProps.pageProps && root.appProps.pageProps.initialState,
        root.pageProps && root.pageProps.initialState,
        root.pageState && root.pageState.initialState,
        root.initialState,
        root,
      ];
      for (const c of ds) {
        if (c && typeof c === "object" && Array.isArray(c.results) && c.results.length > 0) return c;
      }
      const q = [{ obj: root, d: 0 }], vis = new Set();
      while (q.length) {
        const { obj, d } = q.shift();
        if (!obj || typeof obj !== "object" || d > maxD || vis.has(obj)) continue;
        vis.add(obj);
        if (Array.isArray(obj.results) && obj.results.length > 0 && (obj.results[0].polycard || obj.results[0].title || obj.results[0].permalink)) return obj;
        if (d < maxD) for (const k of Object.keys(obj).slice(0, 40)) { const v = obj[k]; if (v && typeof v === "object" && !Array.isArray(v)) q.push({ obj: v, d: d + 1 }); }
      }
      return null;
    };
    for (const sc of scripts) {
      const raw = sc.textContent || "";
      let jsonTxt = "";
      if (sc.id === "__PRELOADED_STATE__" && raw.trim().startsWith("{")) jsonTxt = raw.trim();
      else if (sc.id === "__NORDIC_RENDERING_CTX__" || raw.includes("_n.ctx.r")) jsonTxt = extractBal(raw, Math.max(0, raw.indexOf("_n.ctx.r")));
      else if (raw.includes("__PRELOADED_STATE__")) jsonTxt = extractBal(raw, raw.indexOf("__PRELOADED_STATE__"));
      if (!jsonTxt) continue;
      let st;
      try { st = JSON.parse(jsonTxt); } catch (_) { continue; }
      const init = findInit(st);
      if (!init) continue;
      for (const r of init.results) {
        if (!r || typeof r !== "object") continue;
        let titulo = String(r.title || (r.polycard && r.polycard.metadata && r.polycard.metadata.title) || "").replace(/\s+/g, " ").trim();
        let rawUrl = r.permalink || (r.polycard && r.polycard.metadata && r.polycard.metadata.url) || "";
        if (rawUrl && !/^https?:\/\//i.test(rawUrl)) rawUrl = rawUrl.startsWith("/") ? "https://www.mercadolibre.com.ar" + rawUrl : "https://" + rawUrl.replace(/^\/+/, "");
        let precio = Number(r.price && (typeof r.price === "object" ? (r.price.amount || r.price.value) : r.price)) || 0;
        let precio_lista = Number(r.original_price && (typeof r.original_price === "object" ? (r.original_price.amount || r.original_price.value) : r.original_price)) || precio;
        let vendedor = String(r.official_store_name || (r.seller && r.seller.nickname) || "").trim();
        let es_tienda_oficial = Boolean(r.official_store_id || r.official_store_name);
        if (r.polycard && Array.isArray(r.polycard.components)) {
          for (const c of r.polycard.components) {
            if (!c || typeof c !== "object") continue;
            if (!titulo && c.title && c.title.text) titulo = String(c.title.text).replace(/\s+/g, " ").trim();
            if (c.price) {
              if (!precio && c.price.current_price && c.price.current_price.value) precio = Number(c.price.current_price.value) || 0;
              if (c.price.previous_price && c.price.previous_price.value) precio_lista = Math.max(precio_lista, Number(c.price.previous_price.value) || 0);
            }
            if (c.seller && c.seller.text) {
              if (!vendedor) vendedor = String(c.seller.text).replace(/^\s*por\s+/i, "").replace(/\{icon_cockade\}/gi, "").trim();
              if (/icon_cockade|verified|oficial/i.test(JSON.stringify(c.seller))) es_tienda_oficial = true;
            }
          }
        }
        const link = cleanLink(rawUrl);
        if (!titulo || !link || precio <= 0) continue;
        const mla = extractMla(link) || String(r.id || "").toUpperCase();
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
      if (!nextUrl && init.pagination && init.pagination.next_page && init.pagination.next_page.url) nextUrl = String(init.pagination.next_page.url).split("#")[0].trim();
      else if (!nextUrl && init.paging && init.paging.next) nextUrl = String(init.paging.next).split("#")[0].trim();
      if (items.length > 0) break;
    }
  }

  let stoppedReason = "";
  const curLow = (location.href || "").toLowerCase();
  if (items.length === 0 && (curLow.includes("account-verification") || curLow.includes("/login") || curLow.includes("captcha"))) {
    stoppedReason = "ML pidió verificación";
  } else if (items.length === 0 && isEmptyPage(document)) {
    noMoreResults = true;
  }

  if (items.length === 0 && !stoppedReason && !noMoreResults) {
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
  return { error: "", items, isListing: items.length > 0 && !document.querySelector("h1.ui-pdp-title"), cardsCount: items.length, nextUrl, pageUrls, stoppedReason, noMoreResults };
}

// Fast-path vía fetch() same-origin (DOM + JSON-LD + Nordic _n.ctx.r + __PRELOADED_STATE__)
async function extraerUrlPorFetchBg(absUrl) {
  try {
    const resp = await fetch(absUrl, {
      credentials: "include",
      headers: { Accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" },
    });
    const finalLow = (resp.url || "").toLowerCase();
    if (finalLow.includes("account-verification") || finalLow.includes("/login") || finalLow.includes("captcha")) {
      return { blocked: true, reason: "ML pidió verificación", items: [], nextUrl: "", pageUrls: {}, cardsCount: 0, noMoreResults: false };
    }
    if (!resp.ok || resp.status === 403 || resp.status === 429) {
      return { blocked: resp.status === 403 || resp.status === 429, reason: `HTTP ${resp.status}`, items: [], nextUrl: "", pageUrls: {}, cardsCount: 0, noMoreResults: false };
    }
    const htmlText = await resp.text();
    if (/account-verification|suspicious_traffic|g-recaptcha|hcaptcha|cf-turnstile/i.test(htmlText) && !htmlText.includes("poly-card") && !htmlText.includes("_n.ctx.r")) {
      return { blocked: true, reason: "ML pidió verificación", items: [], nextUrl: "", pageUrls: {}, cardsCount: 0, noMoreResults: false };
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
      const linkEl = (titleEl.tagName === "A" && titleEl.getAttribute("href"))
        ? titleEl
        : (titleEl.querySelector && titleEl.querySelector("a[href]")
          ? titleEl.querySelector("a[href]")
          : card.querySelector("a.poly-component__title[href], a[href*='MLA'], a[href*='mercadolibre'], a[href^='/']"));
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

    // Fallback Nordic (_n.ctx.r) + __PRELOADED_STATE__
    if (items.length === 0) {
      const extractBal = (raw, anchorIdx) => {
        const start = raw.indexOf("{", anchorIdx);
        if (start < 0) return "";
        let depth = 0, inStr = false, esc = false;
        for (let i = start; i < raw.length; i++) {
          const ch = raw[i];
          if (inStr) { if (esc) esc = false; else if (ch === "\\") esc = true; else if (ch === '"') inStr = false; }
          else { if (ch === '"') inStr = true; else if (ch === "{") depth++; else if (ch === "}") { depth--; if (depth === 0) return raw.slice(start, i + 1); } }
        }
        return "";
      };
      const findInit = (root, maxD = 6) => {
        if (!root || typeof root !== "object") return null;
        const ds = [
          root.appProps && root.appProps.pageProps && root.appProps.pageProps.initialState,
          root.pageProps && root.pageProps.initialState,
          root.pageState && root.pageState.initialState,
          root.initialState,
          root,
        ];
        for (const c of ds) {
          if (c && typeof c === "object" && Array.isArray(c.results) && c.results.length > 0) return c;
        }
        const q = [{ obj: root, d: 0 }], vis = new Set();
        while (q.length) {
          const { obj, d } = q.shift();
          if (!obj || typeof obj !== "object" || d > maxD || vis.has(obj)) continue;
          vis.add(obj);
          if (Array.isArray(obj.results) && obj.results.length > 0 && (obj.results[0].polycard || obj.results[0].title || obj.results[0].permalink)) return obj;
          if (d < maxD) for (const k of Object.keys(obj).slice(0, 40)) { const v = obj[k]; if (v && typeof v === "object" && !Array.isArray(v)) q.push({ obj: v, d: d + 1 }); }
        }
        return null;
      };
      const scripts = Array.from(doc.querySelectorAll("script#__NORDIC_RENDERING_CTX__, script#__PRELOADED_STATE__, script"));
      for (const sc of scripts) {
        const raw = sc.textContent || "";
        let jsonTxt = "";
        if (sc.id === "__PRELOADED_STATE__" && raw.trim().startsWith("{")) jsonTxt = raw.trim();
        else if (sc.id === "__NORDIC_RENDERING_CTX__" || raw.includes("_n.ctx.r")) jsonTxt = extractBal(raw, Math.max(0, raw.indexOf("_n.ctx.r")));
        else if (raw.includes("__PRELOADED_STATE__")) jsonTxt = extractBal(raw, raw.indexOf("__PRELOADED_STATE__"));
        if (!jsonTxt) continue;
        let st;
        try { st = JSON.parse(jsonTxt); } catch (_) { continue; }
        const init = findInit(st);
        if (!init) continue;
        for (const r of init.results) {
          if (!r || typeof r !== "object") continue;
          let titulo = String(r.title || (r.polycard && r.polycard.metadata && r.polycard.metadata.title) || "").replace(/\s+/g, " ").trim();
          let rawUrl = r.permalink || (r.polycard && r.polycard.metadata && r.polycard.metadata.url) || "";
          if (rawUrl && !/^https?:\/\//i.test(rawUrl)) rawUrl = rawUrl.startsWith("/") ? "https://www.mercadolibre.com.ar" + rawUrl : "https://" + rawUrl.replace(/^\/+/, "");
          let precio = Number(r.price && (typeof r.price === "object" ? (r.price.amount || r.price.value) : r.price)) || 0;
          let precio_lista = Number(r.original_price && (typeof r.original_price === "object" ? (r.original_price.amount || r.original_price.value) : r.original_price)) || precio;
          let vendedor = String(r.official_store_name || (r.seller && r.seller.nickname) || "").trim();
          let es_tienda_oficial = Boolean(r.official_store_id || r.official_store_name);
          if (r.polycard && Array.isArray(r.polycard.components)) {
            for (const c of r.polycard.components) {
              if (!c || typeof c !== "object") continue;
              if (!titulo && c.title && c.title.text) titulo = String(c.title.text).replace(/\s+/g, " ").trim();
              if (c.price) {
                if (!precio && c.price.current_price && c.price.current_price.value) precio = Number(c.price.current_price.value) || 0;
                if (c.price.previous_price && c.price.previous_price.value) precio_lista = Math.max(precio_lista, Number(c.price.previous_price.value) || 0);
              }
              if (c.seller && c.seller.text) {
                if (!vendedor) vendedor = String(c.seller.text).replace(/^\s*por\s+/i, "").replace(/\{icon_cockade\}/gi, "").trim();
                if (/icon_cockade|verified|oficial/i.test(JSON.stringify(c.seller))) es_tienda_oficial = true;
              }
            }
          }
          const link = cleanLink(rawUrl);
          if (!titulo || !link || precio <= 0) continue;
          const mla = extractMla(link) || String(r.id || "").toUpperCase();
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
        if (!nextUrl && init.pagination && init.pagination.next_page && init.pagination.next_page.url) nextUrl = String(init.pagination.next_page.url).split("#")[0].trim();
        else if (!nextUrl && init.paging && init.paging.next) nextUrl = String(init.paging.next).split("#")[0].trim();
        if (items.length > 0) break;
      }
    }

    const bodyTxt = doc.body ? (doc.body.textContent || "") : "";
    const noMoreResults = items.length === 0 && (
      Boolean(doc.querySelector(".ui-search-rescue, .ui-search-empty, .ui-search-zrp"))
      || /no hay publicaciones que coincidan|us[aá] t[eé]rminos m[aá]s generales/i.test(bodyTxt)
    );
    return { blocked: false, reason: "", items, nextUrl, pageUrls, cardsCount: items.length, noMoreResults };
  } catch (_) {
    return { blocked: false, reason: "error de red", items: [], nextUrl: "", pageUrls: {}, cardsCount: 0, noMoreResults: false };
  }
}

// Fallback CERO pestañas: iframe oculto temporal dentro de la misma pestaña ML (same-origin)
async function cargarIframeOcultoEnTab(absUrl, waitMs = 5500) {
  const FRAME_ID = "__bot_ofertas_ml_frame__";
  let fr = document.getElementById(FRAME_ID);
  if (!fr) {
    fr = document.createElement("iframe");
    fr.id = FRAME_ID;
    fr.style.cssText = "position:fixed;width:420px;height:520px;opacity:0.001;pointer-events:none;z-index:-9999;bottom:0;right:0;border:0;";
    document.body.appendChild(fr);
  }
  await new Promise((resolve) => {
    let done = false;
    const finish = () => { if (!done) { done = true; clearTimeout(t); resolve(); } };
    const t = setTimeout(finish, waitMs);
    fr.onload = () => setTimeout(finish, 750);
    fr.onerror = finish;
    fr.src = absUrl;
  });
  return true;
}

function quitarIframeOcultoEnTab() {
  try {
    const fr = document.getElementById("__bot_ofertas_ml_frame__");
    if (fr && fr.parentNode) fr.parentNode.removeChild(fr);
  } catch (_) {}
}

function extraerDeFrameMLBg() {
  if (window === window.top) return null;
  const host = (location.hostname || "").toLowerCase();
  if (!host.includes("mercadolibre.com.ar")) return null;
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
  const items = [];
  const seen = new Set();
  for (const card of document.querySelectorAll(".poly-card, li.ui-search-layout__item, div.ui-search-result__wrapper")) {
    const titleEl = card.querySelector("a.poly-component__title, .poly-component__title, h2.ui-search-item__title, h3 a");
    if (!titleEl) continue;
    const titulo = (titleEl.innerText || titleEl.textContent || "").replace(/\s+/g, " ").trim();
    if (!titulo) continue;
    const linkEl = (titleEl.tagName === "A" && titleEl.getAttribute("href"))
      ? titleEl
      : card.querySelector("a.poly-component__title[href], a[href*='MLA'], a[href*='mercadolibre'], a[href^='/']");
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
    if (precio <= 0) continue;
    let precio_lista = precio;
    const oldEl = card.querySelector("s.andes-money-amount .andes-money-amount__fraction, .andes-money-amount--previous .andes-money-amount__fraction");
    if (oldEl) { const pl = parseIntPrice(oldEl.textContent); if (pl > precio) precio_lista = pl; }
    const descuento = precio_lista > precio ? Math.round(((precio_lista - precio) / precio_lista) * 100) : 0;
    let imagen = "";
    const imgEl = card.querySelector("img.poly-component__picture, img.ui-search-result-image__element, img");
    if (imgEl) {
      const cand = imgEl.getAttribute("data-src") || imgEl.getAttribute("src") || "";
      if (cand.startsWith("http")) imagen = cand;
    }
    const sellerEl = card.querySelector(".poly-component__seller, .ui-search-official-store-label");
    const vendedor = sellerEl ? (sellerEl.innerText || sellerEl.textContent || "").replace(/^\s*por\s+/i, "").replace(/tienda oficial/i, "").trim() : "";
    const es_tienda_oficial = Boolean(sellerEl && /oficial|verified|cockade/i.test(sellerEl.innerHTML));
    seen.add(uid);
    items.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor });
  }
  const pageUrls = {};
  const nextEl = document.querySelector("li.andes-pagination__button--next a[href], a[rel='next']");
  const nextUrl = nextEl ? (nextEl.getAttribute("href") || "").split("#")[0].trim() : "";
  for (const a of document.querySelectorAll(".andes-pagination a[href], a[href*='_Desde_']")) {
    const h = (a.getAttribute("href") || "").split("#")[0].trim();
    const txt = (a.textContent || "").trim();
    if (/^[2-9]$/.test(txt) && !pageUrls[txt] && h) pageUrls[txt] = h;
  }
  const bodyTxt = document.body ? (document.body.textContent || "") : "";
  const noMoreResults = items.length === 0 && (
    Boolean(document.querySelector(".ui-search-rescue, .ui-search-empty, .ui-search-zrp"))
    || /no hay publicaciones que coincidan|us[aá] t[eé]rminos m[aá]s generales/i.test(bodyTxt)
  );
  return { items, nextUrl, pageUrls, cardsCount: items.length, noMoreResults, stoppedReason: "" };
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
  let usedIframe = false;

  try {
    const res1 = await chrome.scripting.executeScript({
      target: { tabId },
      func: extraerDePaginaMLBg,
    });
    let p1 = res1 && res1[0] ? res1[0].result : null;
    if (!p1 || p1.error) {
      return { ok: false, error: (p1 && p1.error) || "Abrí una búsqueda en mercadolibre.com.ar." };
    }

    // Auto-recuperación si el usuario abrió una pestaña caída en _Desde_241_ sin resultados
    let effectiveStartUrl = scanKey;
    if ((!p1.items || p1.items.length === 0) && /_Desde_\d+/i.test(scanKey)) {
      const recoveredUrl = stripDesdeFromUrl(scanKey);
      if (recoveredUrl && recoveredUrl !== scanKey) {
        try {
          const rf = await chrome.scripting.executeScript({
            target: { tabId },
            func: extraerUrlPorFetchBg,
            args: [recoveredUrl],
          });
          const rd = rf && rf[0] ? rf[0].result : null;
          if (rd && rd.items && rd.items.length > 0) {
            p1 = {
              error: "",
              items: rd.items,
              isListing: true,
              cardsCount: rd.cardsCount,
              nextUrl: rd.nextUrl,
              pageUrls: rd.pageUrls || {},
              stoppedReason: "",
              noMoreResults: false,
            };
            effectiveStartUrl = recoveredUrl;
          }
        } catch (_) {}
      }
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
      let curUrl = effectiveStartUrl;
      const startOffset = currentOffsetFromUrl(curUrl);
      const knownPageUrls = Object.assign({}, p1.pageUrls || {});
      let nextUrl = p1.nextUrl || knownPageUrls["2"] || (p1.cardsCount >= 24 ? buildNextDesdeUrl(curUrl, startOffset + 48) : "");
      const visitedUrls = new Set([curUrl]);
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

        // 1) Fast-path: fetch() same-origin con parser DOM + JSON-LD + Nordic (_n.ctx.r) + __PRELOADED_STATE__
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
          if (fd && fd.noMoreResults) {
            stoppedReason = `fin de resultados en pág ${p}`;
            break;
          }
          if (fd && fd.cardsCount > 0) {
            pageData = fd;
          }
        } catch (_) {}

        // 2) Fallback CERO pestañas: iframe oculto temporal dentro de la misma pestaña (NO abre ni cierra pestañas)
        if (!pageData || pageData.cardsCount === 0) {
          usedIframe = true;
          try {
            await chrome.scripting.executeScript({
              target: { tabId },
              func: cargarIframeOcultoEnTab,
              args: [absNext, 5500],
            });
            const frRes = await chrome.scripting.executeScript({
              target: { tabId, allFrames: true },
              func: extraerDeFrameMLBg,
            });
            const hit = (frRes || []).map((x) => x && x.result).find((r) => r && (r.cardsCount > 0 || r.noMoreResults));
            if (hit && hit.noMoreResults) {
              stoppedReason = `fin de resultados en pág ${p}`;
              break;
            }
            if (hit && hit.cardsCount > 0) {
              pageData = hit;
            } else {
              stoppedReason = `sin más resultados en pág ${p}`;
              break;
            }
          } catch (_) {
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
    if (usedIframe) {
      try {
        await chrome.scripting.executeScript({
          target: { tabId },
          func: quitarIframeOcultoEnTab,
        });
      } catch (_) {}
    }
  }
}

const AUTO_ML_ALARM_NAME = "AUTO_ML_SCAN";

async function runAutoMlBadgeCheck() {
  try {
    const store = await chrome.storage.local.get(["autoMlUrls", "autoMlPages"]);
    const rawLines = String(store.autoMlUrls || "")
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter((l) => l.startsWith("http") && l.toLowerCase().includes("mercadolibre.com.ar"));
    if (rawLines.length === 0) return;

    const maxPages = Math.min(3, Math.max(1, parseInt(store.autoMlPages, 10) || 2));
    const seenIds = new Set();
    let blocked = false;
    for (const urlBase of rawLines.slice(0, 8)) {
      if (blocked) break;
      const cleanBase = urlBase.split("#")[0];
      for (let p = 0; p < maxPages; p++) {
        const pageUrl = p === 0 ? cleanBase : buildNextDesdeUrl(cleanBase, currentOffsetFromUrl(cleanBase) + p * 48);
        try {
          const resp = await fetch(pageUrl, {
            credentials: "include",
            headers: { Accept: "text/html,application/xhtml+xml" },
          });
          const fLow = (resp.url || "").toLowerCase();
          if (resp.status === 403 || resp.status === 429 || fLow.includes("account-verification") || fLow.includes("/login")) {
            blocked = true;
            break;
          }
          if (!resp.ok) break;
          const htmlText = await resp.text();
          if (/account-verification|suspicious_traffic|g-recaptcha|hcaptcha|cf-turnstile/i.test(htmlText) && !htmlText.includes("poly-card")) {
            blocked = true;
            break;
          }
          const matches = htmlText.match(/MLA-?\d{8,12}/gi) || [];
          for (const m of matches) seenIds.add(m.toUpperCase().replace("-", ""));
        } catch (_) {
          break;
        }
        await new Promise((r) => setTimeout(r, 700));
      }
    }
    if (blocked) {
      chrome.action.setBadgeText({ text: "!" });
      chrome.action.setBadgeBackgroundColor({ color: "#dc2626" });
    } else if (seenIds.size > 0) {
      chrome.action.setBadgeText({ text: seenIds.size > 99 ? "99+" : String(seenIds.size) });
      chrome.action.setBadgeBackgroundColor({ color: "#0ea5e9" });
    } else {
      chrome.action.setBadgeText({ text: "" });
    }
  } catch (_) {}
}

if (typeof chrome !== "undefined" && chrome.alarms && chrome.alarms.onAlarm) {
  chrome.alarms.onAlarm.addListener((alarm) => {
    if (alarm && alarm.name === AUTO_ML_ALARM_NAME) {
      runAutoMlBadgeCheck();
    }
  });
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!msg) return false;
  if (msg.action === "CONFIG_AUTO_ML_ALARM") {
    const mins = parseInt(msg.intervalMinutes, 10) || 0;
    if (typeof chrome !== "undefined" && chrome.alarms) {
      chrome.alarms.clear(AUTO_ML_ALARM_NAME, () => {
        if (mins >= 15) {
          chrome.alarms.create(AUTO_ML_ALARM_NAME, { periodInMinutes: mins });
        }
        sendResponse({ ok: true, intervalMinutes: mins });
      });
      return true;
    }
    sendResponse({ ok: false });
    return false;
  }
  if (msg.action !== "SCAN_4_PAGES") return false;
  const scanKey = normalizeScanKey(msg.baseUrl);
  const tabId = msg.tabId;
  if (activeTabScans.has(tabId)) {
    activeTabScans.get(tabId).then(sendResponse).catch((e) => sendResponse({ ok: false, error: String(e) }));
    return true;
  }
  if (activeScans.has(scanKey) && !msg.forceRefresh) {
    activeScans.get(scanKey).then(sendResponse).catch((e) => sendResponse({ ok: false, error: String(e) }));
    return true;
  }
  const p = runScan4Pages(msg);
  activeScans.set(scanKey, p);
  activeTabScans.set(tabId, p);
  p.then(sendResponse)
    .catch((e) => sendResponse({ ok: false, error: e && e.message ? e.message : String(e) }))
    .finally(() => {
      if (activeScans.get(scanKey) === p) activeScans.delete(scanKey);
      if (activeTabScans.get(tabId) === p) activeTabScans.delete(tabId);
    });
  return true;
});

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    stripDesdeFromUrl,
    buildNextDesdeUrl,
    currentOffsetFromUrl,
    parseStateObjectsFromDoc,
  };
}
