const TTL_VISTOS_MS = 48 * 3600 * 1000;

const QUICK_URLS = {
  banpresto: "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/banpresto_OrderId_PRICE_PriceRange_0-39999_NoIndex_True_SHIPPING*ORIGIN_10215068#applied_filter_id%3DITEM_CONDITION%26applied_filter_name%3DCondici%C3%B3n%26applied_filter_order%3D7%26applied_value_id%3D2230284%26applied_value_name%3DNuevo%26applied_value_order%3D1%26applied_value_results%3D294%26is_custom%3Dfalse",
  funko: "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/funko-pop_OrderId_PRICE_PriceRange_6000-19999_NoIndex_True",
  mcfarlane: "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/mcfarlane_OrderId_PRICE_PriceRange_10000-29999_NoIndex_True",
  minico: "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/minico-iron-studios_OrderId_PRICE_PriceRange_8000-27999_NoIndex_True",
  aire: "https://listado.mercadolibre.com.ar/electrodomesticos/climatizacion/aires-acondicionados/split/nuevo/aire-acondicionado-split-inverter_OrderId_PRICE_PriceRange_280000-699999_NoIndex_True",
};

const PRESETS = {
  libre: { label: "MERCADO LIBRE", precioMax: "", soloOficial: false, incluir: [], excluirExtra: [] },
  banpresto: { label: "BANPRESTO ORIGINALES", precioMax: 39999, soloOficial: true, incluir: ["banpresto", "bandai"], excluirExtra: [] },
  funko: { label: "FUNKO POP ORIGINALES", precioMax: 19999, soloOficial: true, incluir: ["funko", "pop"], excluirExtra: ["llavero", "keychain", "pocket pop", "bitty pop", "protector", "funda", "caja dañada"] },
  mcfarlane: { label: "MCFARLANE", precioMax: 29999, soloOficial: true, incluir: ["mcfarlane"], excluirExtra: [] },
  blokees: { label: "BLOKEES", precioMax: 17999, soloOficial: false, incluir: ["blokees"], excluirExtra: [] },
  minico: { label: "MINICO IRON STUDIOS", precioMax: 27999, soloOficial: true, incluir: ["minico", "iron studios"], excluirExtra: [] },
  aire: { label: "AIRE SPLIT INVERTER", precioMax: 699999, soloOficial: false, incluir: ["inverter"], excluirExtra: ["portatil", "portátil", "ventana", "solo frio", "control remoto", "placa", "motor", "turbina", "repuesto", "soporte", "mensula", "ménsula", "reacondicionado"] },
};

const EXCLUIR_BASE = [
  "bootleg", "replica", "réplica", "generico", "genérico",
  "sin caja", "impreso 3d", "impresion 3d", "impresión 3d",
  "usado", "usada", "exhibicion", "exhibición", "reacondicionado",
];

let rawItems = [];
let filteredItems = [];
let selectedUids = new Set();
let vistosMap = {};
let tgConfig = { token: "", chatId: "" };

const els = {};

function $(id) {
  return document.getElementById(id);
}

function pesos(val) {
  return "$" + Math.round(Number(val) || 0).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function setStatus(msg, kind = "info") {
  if (!msg) {
    els.statusBar.classList.add("hidden");
    return;
  }
  els.statusBar.textContent = msg;
  els.statusBar.className = "status-bar" + (kind === "err" ? " err" : kind === "ok" ? " ok" : "");
}

function buildTextForX(item) {
  const vendedorTxt = item.vendedor ? ` (${item.vendedor})` : "";
  const lines = [
    `🔥 En Mercado Libre${vendedorTxt}`,
    item.titulo,
  ];
  if (item.precio_lista > item.precio && item.descuento >= 5) {
    lines.push(`💰 ${pesos(item.precio)} (antes ${pesos(item.precio_lista)}, -${item.descuento}%)`);
  } else {
    lines.push(`💰 ${pesos(item.precio)}`);
  }
  if (item.link) {
    lines.push(item.link);
  }
  return lines.join("\n");
}

function buildTelegramHtml(item) {
  const preset = PRESETS[els.presetSelect.value] || PRESETS.libre;
  const lines = [
    `🛒 <b>Hallazgo Mercado Libre</b>`,
    `📂 ${escapeHtml(preset.label)}`,
    ``,
    `📦 <b>${escapeHtml(item.titulo)}</b>`,
  ];
  if (item.precio_lista > item.precio) {
    lines.push(`💸 Antes: <s>${pesos(item.precio_lista)}</s> (-${item.descuento}%)`);
  }
  lines.push(`💰 <b>Precio: ${pesos(item.precio)}</b>`);
  if (item.vendedor) {
    const badge = item.es_tienda_oficial ? "✔ Tienda Oficial" : "Vendedor";
    lines.push(`🏪 ${badge}: ${escapeHtml(item.vendedor)}`);
  }
  lines.push(``);
  lines.push(`🔗 <a href='${escapeHtml(item.link)}'>Ver en Mercado Libre</a>`);
  return lines.join("\n");
}

function detectPresetFromUrl(url) {
  const low = (url || "").toLowerCase();
  if (low.includes("banpresto")) return "banpresto";
  if (low.includes("funko")) return "funko";
  if (low.includes("mcfarlane")) return "mcfarlane";
  if (low.includes("blokees")) return "blokees";
  if (low.includes("minico") || low.includes("iron-studios") || low.includes("iron studios")) return "minico";
  if (low.includes("inverter")) return "aire";
  return "libre";
}

function applyPresetInputs(presetKey) {
  const p = PRESETS[presetKey] || PRESETS.libre;
  els.precioMaxInput.value = p.precioMax !== "" ? String(p.precioMax) : "";
  els.soloOficialCheck.checked = Boolean(p.soloOficial);
}

// Función inyectada en la pestaña activa de Mercado Libre
function extraerDePaginaML() {
  const host = location.hostname.toLowerCase();
  if (!host.includes("mercadolibre.com.ar")) {
    return { error: "Abrí primero una búsqueda o publicación en mercadolibre.com.ar.", items: [] };
  }

  const parseIntPrice = (txt) => {
    const digs = String(txt || "").replace(/[^\d]/g, "");
    return digs ? parseInt(digs, 10) : 0;
  };

  const cleanLink = (href) => {
    if (!href) return "";
    let out = href;
    try {
      out = new URL(href, location.origin).href;
    } catch (_) {}
    return out.split("#")[0].split("?")[0].trim();
  };

  const extractMla = (url) => {
    const m = String(url || "").match(/(MLA-?\d+)/i);
    return m ? m[1].toUpperCase().replace("-", "") : "";
  };

  const hashStr = (str) => {
    let h = 0;
    for (let i = 0; i < str.length; i++) {
      h = ((h << 5) - h) + str.charCodeAt(i);
      h |= 0;
    }
    return Math.abs(h).toString(36);
  };

  const detectOfficial = (el) => {
    const sellerEl = el.querySelector(
      ".poly-component__seller, .ui-search-official-store-label, .poly-component__brand, .ui-pdp-seller__header__title, .ui-pdp-media__title"
    );
    const sellerTxt = sellerEl ? sellerEl.innerText.replace(/\s+/g, " ").trim() : "";
    const vendedor = sellerTxt.replace(/^\s*por\s+/i, "").replace(/tienda oficial/i, "").trim();
    const sellerHtml = sellerEl ? sellerEl.innerHTML.toLowerCase() : "";
    const fullHtml = el.innerHTML.toLowerCase();

    let isOfficial = [
      "poly-component__verified",
      "verified-badge",
      "official-store",
      "official_store",
      "tienda oficial",
      "ui-search-official-store-label",
      "poly_verified",
      "icon-verified",
    ].some((tok) => sellerHtml.includes(tok) || fullHtml.includes(tok));

    if (!isOfficial && sellerEl) {
      if (sellerEl.querySelector("svg, img[alt*='oficial' i], img[alt*='verific' i]")) {
        isOfficial = true;
      }
    }
    return { es_tienda_oficial: isOfficial, vendedor };
  };

  const items = [];
  const seen = new Set();

  // Modo 1: Listado de búsqueda
  const cards = Array.from(document.querySelectorAll(".poly-card, li.ui-search-layout__item, div.ui-search-result__wrapper"));
  for (const card of cards) {
    const titleEl = card.querySelector("a.poly-component__title, .poly-component__title, h2.ui-search-item__title, h3.poly-component__title-wrapper a, h3 a");
    if (!titleEl) continue;
    const titulo = (titleEl.innerText || titleEl.textContent || "").replace(/\s+/g, " ").trim();
    if (!titulo) continue;

    const linkEl = (titleEl.tagName === "A" && titleEl.href)
      ? titleEl
      : card.querySelector("a[href*='mercadolibre.com.ar']");
    if (!linkEl) continue;
    const link = cleanLink(linkEl.href);
    const mla = extractMla(link);
    const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
    if (seen.has(uid)) continue;

    // Precio actual (evitar bloques de cuotas)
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
        if (frac) {
          precio = parseIntPrice(frac.textContent);
          if (precio > 0) break;
        }
      }
    }
    if (precio <= 0) continue;

    // Precio anterior y descuento
    let precio_lista = precio;
    const oldEl = card.querySelector("s.andes-money-amount .andes-money-amount__fraction, .andes-money-amount--previous .andes-money-amount__fraction");
    if (oldEl) {
      const pl = parseIntPrice(oldEl.textContent);
      if (pl > precio) precio_lista = pl;
    }
    let descuento = 0;
    if (precio_lista > precio) {
      descuento = Math.round(((precio_lista - precio) / precio_lista) * 100);
    } else {
      const dEl = card.querySelector(".andes-money-amount__discount, .poly-price__disc_label");
      if (dEl) {
        const md = (dEl.textContent || "").match(/(\d+)\s*%/);
        if (md) descuento = parseInt(md[1], 10);
      }
    }

    // Imagen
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

  // Modo 2: Publicación individual (si no había cards de listado)
  if (items.length === 0) {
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
        if (oldEl) {
          const pl = parseIntPrice(oldEl.textContent);
          if (pl > precio) precio_lista = pl;
        }
        const descuento = precio_lista > precio ? Math.round(((precio_lista - precio) / precio_lista) * 100) : 0;
        const imgEl = document.querySelector(".ui-pdp-gallery__figure__image");
        const imagen = imgEl && (imgEl.src || "").startsWith("http") ? imgEl.src : "";
        const { es_tienda_oficial, vendedor } = detectOfficial(document.querySelector(".ui-pdp-seller, .ui-pdp-header__info-container") || document.body);
        items.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor });
      }
    }
  }

  return { error: "", items };
}

function isSentRecently(uid) {
  const rec = vistosMap[uid];
  return Boolean(rec && rec.exp && rec.exp > Date.now());
}

function applyFiltersAndRender() {
  const presetKey = els.presetSelect.value;
  const preset = PRESETS[presetKey] || PRESETS.libre;
  const precioMax = parseInt(els.precioMaxInput.value, 10) || 0;
  const soloOficial = els.soloOficialCheck.checked;
  const excluirBasura = els.excluirBasuraCheck.checked;
  const kwRaw = (els.keywordInput.value || "").trim().toLowerCase();
  const kwTerms = kwRaw ? kwRaw.split(/\s+/).filter(Boolean) : [];

  const exclList = excluirBasura ? [...EXCLUIR_BASE, ...(preset.excluirExtra || [])] : [];

  filteredItems = rawItems.filter((it) => {
    const tLow = it.titulo.toLowerCase();
    if (precioMax > 0 && it.precio > precioMax) return false;
    if (soloOficial && !it.es_tienda_oficial) return false;
    if (exclList.some((bad) => tLow.includes(bad))) return false;
    if (preset.incluir.length > 0 && !preset.incluir.some((inc) => tLow.includes(inc))) return false;
    if (kwTerms.length > 0 && !kwTerms.every((k) => tLow.includes(k))) return false;
    return true;
  });

  filteredItems.sort((a, b) => a.precio - b.precio);

  // Mantener selección solo de visibles
  const visibleUids = new Set(filteredItems.map((i) => i.uid));
  for (const uid of Array.from(selectedUids)) {
    if (!visibleUids.has(uid)) selectedUids.delete(uid);
  }

  renderList();
}

function updateButtons() {
  const count = selectedUids.size;
  els.copySelectedBtn.textContent = `📋 Copiar (${count})`;
  els.sendTelegramBtn.textContent = `📤 Enviar a Telegram (${count})`;
  els.copySelectedBtn.disabled = count === 0;
  els.sendTelegramBtn.disabled = count === 0;
}

function renderList() {
  els.counterLabel.textContent = `Mostrando ${filteredItems.length} de ${rawItems.length} publicaciones`;
  if (filteredItems.length === 0) {
    els.resultsList.innerHTML = `<div class="empty-msg">No hay publicaciones que coincidan con los filtros.<br/>Probá bajar restricciones o cambiar de preset.</div>`;
    updateButtons();
    return;
  }

  els.resultsList.innerHTML = filteredItems.map((it) => {
    const checked = selectedUids.has(it.uid) ? "checked" : "";
    const sent = isSentRecently(it.uid);
    const oldHtml = it.precio_lista > it.precio
      ? `<span class="price-old">${pesos(it.precio_lista)}</span><span class="badge-off">-${it.descuento}%</span>`
      : "";
    const sellerBadge = it.es_tienda_oficial
      ? `<span class="badge-oficial">✔ Oficial</span>${it.vendedor ? ` <span>${escapeHtml(it.vendedor)}</span>` : ""}`
      : `<span>${escapeHtml(it.vendedor || "Vendedor común")}</span>`;
    const sentBadge = sent ? `<span class="badge-sent">Ya enviado (48h)</span>` : "";
    const thumbHtml = it.imagen
      ? `<img class="thumb" src="${escapeHtml(it.imagen)}" alt="" loading="lazy" />`
      : `<div class="thumb"></div>`;

    return `
      <div class="card${sent ? " sent" : ""}" data-uid="${escapeHtml(it.uid)}">
        <input type="checkbox" class="item-check" data-uid="${escapeHtml(it.uid)}" ${checked} />
        ${thumbHtml}
        <div class="card-body">
          <a class="card-title" href="${escapeHtml(it.link)}" target="_blank" rel="noopener">${escapeHtml(it.titulo)}</a>
          <div class="card-price">
            <span class="price-now">${pesos(it.precio)}</span>
            ${oldHtml}
          </div>
          <div class="card-meta">
            ${sellerBadge}
            ${sentBadge}
          </div>
        </div>
        <button class="btn-copy-one" data-uid="${escapeHtml(it.uid)}" title="Copiar Listo para X">📋</button>
      </div>
    `;
  }).join("");

  els.resultsList.querySelectorAll(".item-check").forEach((cb) => {
    cb.addEventListener("change", () => {
      const uid = cb.dataset.uid;
      if (cb.checked) selectedUids.add(uid);
      else selectedUids.delete(uid);
      updateButtons();
    });
  });

  els.resultsList.querySelectorAll(".btn-copy-one").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const item = filteredItems.find((i) => i.uid === btn.dataset.uid);
      if (!item) return;
      try {
        await navigator.clipboard.writeText(buildTextForX(item));
        setStatus(`Copiado para X: ${item.titulo.slice(0, 42)}...`, "ok");
      } catch (e) {
        setStatus("No se pudo copiar al portapapeles.", "err");
      }
    });
  });

  updateButtons();
}

async function scanActiveTab(autoPreset = false) {
  setStatus("");
  els.counterLabel.textContent = "Leyendo página...";
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab || !tab.id) {
      els.resultsList.innerHTML = `<div class="empty-msg">No se encontró una pestaña activa.</div>`;
      return;
    }
    if (autoPreset) {
      const detected = detectPresetFromUrl(tab.url || "");
      els.presetSelect.value = detected;
      applyPresetInputs(detected);
    }

    const res = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: extraerDePaginaML,
    });
    const payload = res && res[0] ? res[0].result : null;
    if (!payload || payload.error) {
      rawItems = [];
      filteredItems = [];
      els.counterLabel.textContent = "Fuera de Mercado Libre";
      els.resultsList.innerHTML = `<div class="empty-msg">${escapeHtml(payload?.error || "Abrí una búsqueda en mercadolibre.com.ar o usá los botones de arriba.")}</div>`;
      updateButtons();
      return;
    }

    rawItems = payload.items || [];
    selectedUids.clear();
    applyFiltersAndRender();
    // Auto-seleccionar los no enviados si hay hasta 5
    const noEnviados = filteredItems.filter((i) => !isSentRecently(i.uid));
    if (noEnviados.length > 0 && noEnviados.length <= 5) {
      noEnviados.forEach((i) => selectedUids.add(i.uid));
      renderList();
    }
  } catch (err) {
    rawItems = [];
    filteredItems = [];
    els.counterLabel.textContent = "No se pudo leer la pestaña";
    els.resultsList.innerHTML = `<div class="empty-msg">Abrí una página normal de <b>mercadolibre.com.ar</b> y probá de nuevo.</div>`;
    updateButtons();
  }
}

async function sendOneToTelegram(item) {
  const base = `https://api.telegram.org/bot${tgConfig.token}`;
  const captionHtml = buildTelegramHtml(item);
  const listoX = `📋 <b>Listo para X:</b>\n<code>${escapeHtml(buildTextForX(item))}</code>`;

  let ok = false;
  if (item.imagen) {
    try {
      const r = await fetch(`${base}/sendPhoto`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          chat_id: tgConfig.chatId,
          photo: item.imagen,
          caption: captionHtml.slice(0, 1024),
          parse_mode: "HTML",
        }),
      });
      ok = r.ok;
    } catch (_) {
      ok = false;
    }
  }

  if (!ok) {
    const r = await fetch(`${base}/sendMessage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        chat_id: tgConfig.chatId,
        text: captionHtml,
        parse_mode: "HTML",
        disable_web_page_preview: false,
      }),
    });
    if (!r.ok) {
      const errTxt = await r.text().catch(() => "");
      throw new Error(`HTTP ${r.status} ${errTxt.slice(0, 120)}`);
    }
  }

  await fetch(`${base}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      chat_id: tgConfig.chatId,
      text: listoX,
      parse_mode: "HTML",
      disable_web_page_preview: true,
    }),
  });
}

async function handleSendTelegram() {
  if (!tgConfig.token || !tgConfig.chatId) {
    els.configPanel.classList.remove("hidden");
    setStatus("Primero pegá tu TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID arriba y guardá.", "err");
    return;
  }

  const chosen = filteredItems.filter((i) => selectedUids.has(i.uid));
  if (chosen.length === 0) return;

  els.sendTelegramBtn.disabled = true;
  els.copySelectedBtn.disabled = true;
  let okCount = 0;
  let failMsg = "";

  for (let i = 0; i < chosen.length; i++) {
    const item = chosen[i];
    setStatus(`Enviando ${i + 1}/${chosen.length} a Telegram...`);
    try {
      await sendOneToTelegram(item);
      vistosMap[item.uid] = { exp: Date.now() + TTL_VISTOS_MS, precio: item.precio };
      okCount++;
    } catch (e) {
      failMsg = e.message || "error de red";
    }
  }

  await chrome.storage.local.set({ vistos_ml_ext: vistosMap });
  renderList();

  if (failMsg && okCount === 0) {
    setStatus(`Error enviando a Telegram: ${failMsg}`, "err");
  } else if (failMsg) {
    setStatus(`Enviadas ${okCount}/${chosen.length}. Último error: ${failMsg}`, "err");
  } else {
    setStatus(`✅ Enviadas ${okCount} oferta(s) a Telegram con Listo para X.`, "ok");
  }
}

async function handleCopySelected() {
  const chosen = filteredItems.filter((i) => selectedUids.has(i.uid));
  if (chosen.length === 0) return;
  const text = chosen.map(buildTextForX).join("\n\n");
  try {
    await navigator.clipboard.writeText(text);
    setStatus(`✅ Copiadas ${chosen.length} oferta(s) en formato Listo para X.`, "ok");
  } catch (_) {
    setStatus("No se pudo copiar al portapapeles.", "err");
  }
}

async function loadStorage() {
  const data = await chrome.storage.local.get(["tgToken", "tgChatId", "vistos_ml_ext"]);
  tgConfig.token = (data.tgToken || "").trim();
  tgConfig.chatId = (data.tgChatId || "").trim();
  els.tgTokenInput.value = tgConfig.token;
  els.tgChatIdInput.value = tgConfig.chatId;

  const now = Date.now();
  const rawV = data.vistos_ml_ext || {};
  vistosMap = {};
  for (const [k, v] of Object.entries(rawV)) {
    if (v && v.exp > now) vistosMap[k] = v;
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  [
    "toggleConfigBtn", "configPanel", "tgTokenInput", "tgChatIdInput",
    "saveConfigBtn", "clearHistoryBtn", "presetSelect", "precioMaxInput",
    "soloOficialCheck", "excluirBasuraCheck", "keywordInput",
    "counterLabel", "selectAllBtn", "selectNoneBtn", "reloadBtn",
    "resultsList", "statusBar", "copySelectedBtn", "sendTelegramBtn",
  ].forEach((id) => { els[id] = $(id); });

  await loadStorage();

  els.toggleConfigBtn.addEventListener("click", () => {
    els.configPanel.classList.toggle("hidden");
  });

  els.saveConfigBtn.addEventListener("click", async () => {
    tgConfig.token = els.tgTokenInput.value.trim();
    tgConfig.chatId = els.tgChatIdInput.value.trim();
    await chrome.storage.local.set({ tgToken: tgConfig.token, tgChatId: tgConfig.chatId });
    els.configPanel.classList.add("hidden");
    setStatus("✅ Datos de Telegram guardados en el navegador.", "ok");
  });

  els.clearHistoryBtn.addEventListener("click", async () => {
    vistosMap = {};
    await chrome.storage.local.set({ vistos_ml_ext: {} });
    renderList();
    setStatus("🧹 Historial de 48h limpiado.", "ok");
  });

  document.querySelectorAll(".chip[data-quick]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const url = QUICK_URLS[btn.dataset.quick];
      if (url) chrome.tabs.create({ url });
    });
  });

  els.presetSelect.addEventListener("change", () => {
    applyPresetInputs(els.presetSelect.value);
    applyFiltersAndRender();
  });
  els.precioMaxInput.addEventListener("input", applyFiltersAndRender);
  els.soloOficialCheck.addEventListener("change", applyFiltersAndRender);
  els.excluirBasuraCheck.addEventListener("change", applyFiltersAndRender);
  els.keywordInput.addEventListener("input", applyFiltersAndRender);

  els.selectAllBtn.addEventListener("click", () => {
    filteredItems.forEach((i) => selectedUids.add(i.uid));
    renderList();
  });
  els.selectNoneBtn.addEventListener("click", () => {
    selectedUids.clear();
    renderList();
  });
  els.reloadBtn.addEventListener("click", () => scanActiveTab(false));
  els.copySelectedBtn.addEventListener("click", handleCopySelected);
  els.sendTelegramBtn.addEventListener("click", handleSendTelegram);

  await scanActiveTab(true);
});
