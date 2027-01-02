const TTL_VISTOS_MS = 48 * 3600 * 1000;

const QUICK_URLS = {
  banpresto: "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/banpresto_OrderId_PRICE_PriceRange_0-39999_NoIndex_True_SHIPPING*ORIGIN_10215068#applied_filter_id%3DITEM_CONDITION%26applied_filter_name%3DCondici%C3%B3n%26applied_filter_order%3D7%26applied_value_id%3D2230284%26applied_value_name%3DNuevo%26applied_value_order%3D1%26applied_value_results%3D294%26is_custom%3Dfalse",
  funko: "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/funko-pop_OrderId_PRICE_PriceRange_6000-19999_NoIndex_True",
  mcfarlane: "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/mcfarlane_OrderId_PRICE_PriceRange_4000-29999_NoIndex_True",
  minico: "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/minico-iron-studios_OrderId_PRICE_PriceRange_8000-31999_NoIndex_True",
  aire: "https://listado.mercadolibre.com.ar/electrodomesticos/climatizacion/aires-acondicionados/split/nuevo/aire-acondicionado-split-inverter_OrderId_PRICE_PriceRange_250000-899999_NoIndex_True",
  lavaseca: "https://listado.mercadolibre.com.ar/electrodomesticos/lavado/lavasecarropas/nuevo/lavasecarropas_OrderId_PRICE_PriceRange_300000-900000_NoIndex_True",
  heladera: "https://listado.mercadolibre.com.ar/electrodomesticos/refrigeracion/heladeras/nuevo/heladera-no-frost-inverter_OrderId_PRICE_PriceRange_250000-1000000_NoIndex_True",
  monitor: "https://listado.mercadolibre.com.ar/computacion/monitores-accesorios/monitores/nuevo/monitor_OrderId_PRICE_NoIndex_True",
  notebook: "https://listado.mercadolibre.com.ar/computacion/laptops-accesorios/notebooks/nuevo/notebook_OrderId_PRICE_PriceRange_150000-1200000_NoIndex_True",
  nike: "https://listado.mercadolibre.com.ar/ropa-accesorios/calzado/zapatillas/nuevo/zapatillas-nike_OrderId_PRICE_PriceRange_15000-65000_NoIndex_True",
  blokees: "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/blokees_OrderId_PRICE_PriceRange_2000-44999_NoIndex_True",
  tv4k: "https://listado.mercadolibre.com.ar/electronica-audio-video/televisores/nuevo/smart-tv-4k_OrderId_PRICE_PriceRange_180000-1200000_NoIndex_True",
  consolas: "https://listado.mercadolibre.com.ar/consolas-videojuegos/consolas/nuevo/consola_OrderId_PRICE_PriceRange_250000-1500000_NoIndex_True",
  teclados: "https://listado.mercadolibre.com.ar/computacion/perifericos-pc/teclados/nuevo/teclado-mecanico-magnetico_OrderId_PRICE_PriceRange_15000-95000_NoIndex_True",
  mouse: "https://listado.mercadolibre.com.ar/computacion/perifericos-pc/mouses/nuevo/mouse-gamer_OrderId_PRICE_PriceRange_15000-85000_NoIndex_True",
  padel: "https://listado.mercadolibre.com.ar/deportes-fitness/tenis-padel-squash/paletas-padel/nuevo/paleta-padel-carbono_OrderId_PRICE_PriceRange_35000-145000_NoIndex_True",
  colchones: "https://listado.mercadolibre.com.ar/hogar-muebles-jardin/dormitorio/colchones-sommiers/nuevo/colchon_OrderId_PRICE_PriceRange_25000-350000_NoIndex_True",
  celus: "https://listado.mercadolibre.com.ar/celulares-telefonos/celulares-smartphones/nuevo/celular-256gb_OrderId_PRICE_PriceRange_150000-650000_NoIndex_True",
  pendrives: "https://listado.mercadolibre.com.ar/computacion/almacenamiento/pen-drives/nuevo/pendrive_OrderId_PRICE_PriceRange_2000-40000_NoIndex_True",
  auris: "https://listado.mercadolibre.com.ar/computacion/perifericos-pc/headsets-auriculares/nuevo/auricular-gamer_OrderId_PRICE_PriceRange_10000-95000_NoIndex_True",
  sillas: "https://listado.mercadolibre.com.ar/hogar-muebles-jardin/muebles-hogar/sillas-escritorio/nuevo/silla-gamer_OrderId_PRICE_PriceRange_90000-299999_NoIndex_True",
  bicis: "https://listado.mercadolibre.com.ar/deportes-fitness/ciclismo/bicicletas/nuevo/carbono_OrderId_PRICE_PriceRange_800000-2500000_NoIndex_True",
  relojes: "https://listado.mercadolibre.com.ar/joyas-relojes/relojes-pulsera/nuevo/reloj_OrderId_PRICE_PriceRange_20000-240000_NoIndex_True",
  lafavjuguetes: "https://www.mercadolibre.com.ar/pagina/lafavjuguetes",
  impresoras: "https://listado.mercadolibre.com.ar/computacion/impresion/impresoras/nuevo/impresora-wifi-color_OrderId_PRICE_PriceRange_45000-280000_NoIndex_True",
  gabinetes: "https://listado.mercadolibre.com.ar/computacion/componentes-pc/gabinetes/nuevo/gabinete-gamer_OrderId_PRICE_PriceRange_30000-85000_NoIndex_True",
  parlantes: "https://listado.mercadolibre.com.ar/electronica-audio-video/audio/parlantes-bluetooth/nuevo/parlante-bluetooth_OrderId_PRICE_PriceRange_15000-420000_NoIndex_True",
  neumaticos: "https://listado.mercadolibre.com.ar/accesorios-vehiculos/neumaticos/nuevo/neumatico_OrderId_PRICE_PriceRange_28000-160000_NoIndex_True",
  cascos: "https://listado.mercadolibre.com.ar/accesorios-vehiculos/motos/cascos/nuevo/casco-moto-ece-22-06_OrderId_PRICE_PriceRange_25000-195000_NoIndex_True",
  herramientas: "https://listado.mercadolibre.com.ar/herramientas/herramientas-electricas/nuevo/taladro-18v_OrderId_PRICE_PriceRange_35000-165000_NoIndex_True",
  stanley: "https://listado.mercadolibre.com.ar/deportes-fitness/camping-caza-pesca/termos-botellas/termos/nuevo/termo-stanley_OrderId_PRICE_PriceRange_30000-84999_NoIndex_True",
  lavavajillas: "https://listado.mercadolibre.com.ar/electrodomesticos/lavado/lavavajillas/nuevo/lavavajillas_OrderId_PRICE_PriceRange_120000-559999_NoIndex_True",
  termotanque: "https://listado.mercadolibre.com.ar/electrodomesticos/climatizacion/termotanques/electricos/nuevo/termotanque-electrico_OrderId_PRICE_PriceRange_80000-289999_NoIndex_True",
  hidro: "https://listado.mercadolibre.com.ar/herramientas/herramientas-electricas/hidrolavadoras/nuevo/hidrolavadora-inalambrica_OrderId_PRICE_PriceRange_15000-44999_NoIndex_True",
  monopatin: "https://listado.mercadolibre.com.ar/deportes-fitness/monopatines-scooters/monopatines-electricos/nuevo/monopatin-electrico-500w_OrderId_PRICE_PriceRange_180000-449999_NoIndex_True",
  neca: "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/neca-sh-figuarts_OrderId_PRICE_PriceRange_18000-84999_NoIndex_True",
  lego: "https://listado.mercadolibre.com.ar/juegos-juguetes/juegos-construccion/bloques-figuras-armar/nuevo/lego_OrderId_PRICE_PriceRange_10000-39999_NoIndex_True",
};

const PRESETS = {
  auto: { label: "MERCADO LIBRE", precioMax: "", soloOficial: false, soloBot: true, incluir: [], excluirExtra: [] },
  libre: { label: "MERCADO LIBRE", precioMax: "", soloOficial: false, soloBot: false, incluir: [], excluirExtra: [] },
  banpresto: { label: "BANPRESTO ORIGINALES", precioMax: 39999, soloOficial: true, soloBot: false, incluir: ["banpresto", "bandai"], excluirExtra: [] },
  funko: { label: "FUNKO POP ORIGINALES", precioMax: 19999, soloOficial: false, soloBot: true, incluir: ["funko", "pop"], excluirExtra: ["llavero", "keychain", "pocket pop", "pocket", "mini figura", "minifigura", "protector", "funda", "caja dañada", "impreso en 3d", "impresion en 3d", "impresión en 3d", "impreso 3d", "impresion 3d", "resina", "filamento", "artesanal", "hecho a mano", "pintado a mano", "custom", "personalizado", "personalizada", "fan art", "fanart", "imitacion", "imitación", "simil", "símil", "copia", "trucho", "trucha", "no original", "sin marca", "unbranded", "alternativo", "alternativa", "inspirado en", "tipo funko", "estilo funko", "knockoff"] },
  mcfarlane: { label: "MCFARLANE", precioMax: 29999, soloOficial: false, soloBot: true, incluir: ["mcfarlane"], excluirExtra: [] },
  blokees: { label: "BLOKEES", precioMax: 44999, soloOficial: false, soloBot: true, incluir: ["blokees"], excluirExtra: [] },
  minico: { label: "MINICO IRON STUDIOS", precioMax: 31999, soloOficial: true, soloBot: false, incluir: ["minico", "iron studios"], excluirExtra: [] },
  neca: { label: "NECA / SH FIGUARTS", precioMax: 84999, soloOficial: false, soloBot: true, incluir: ["neca", "figuarts", "tamashii"], excluirExtra: ["llavero", "keychain", "taza", "poster", "remera", "gorra", "peluche"] },
  lego: { label: "LEGO < $40k", precioMax: 39999, soloOficial: false, soloBot: false, incluir: ["lego"], excluirExtra: ["tipo lego", "compatible", "alternativo", "generico", "genérico", "imitacion", "imitación", "llavero", "minifigura suelta", "base sola", "caja vacia", "luz led"] },
  lafavjuguetes: { label: "LA FAVJUGUETES", precioMax: "", soloOficial: false, soloBot: true, incluir: [], excluirExtra: [] },
  tv4k: { label: "TV 4K / QLED", precioMax: 1899999, soloOficial: false, soloBot: true, incluir: ["tv", "televisor", "smart"], excluirExtra: ["soporte", "control", "rack", "mesa"] },
  aire: { label: "AIRE SPLIT INVERTER", precioMax: 1349999, soloOficial: false, soloBot: true, incluir: ["inverter"], excluirExtra: ["on-off", "on off", "unidad exterior", "unidad interior", "evaporadora", "condensadora", "compresor", "plaqueta", "reparacion", "reparación", "service", "portatil", "portátil", "ventana", "solo frio", "control remoto", "placa", "motor", "turbina", "repuesto", "soporte", "mensula", "ménsula"] },
  lavarropas: { label: "LAVADO", precioMax: 900000, soloOficial: false, soloBot: true, incluir: ["lavarropas", "lavasecarropas", "lavaseca"], excluirExtra: ["turbina", "reparacion", "reparación", "service", "motor", "plaqueta", "tambor", "fuelle", "correa", "ruleman", "semiautomatico", "semiautomático", "repuesto", "funda", "juguete", "mini", "portatil", "portátil"] },
  lavavajillas: { label: "LAVAVAJILLAS", precioMax: 559999, soloOficial: false, soloBot: true, incluir: ["lavavajilla"], excluirExtra: ["pastilla", "sal ", "abrillantador", "detergente", "canasto", "repuesto", "manguera", "lavarropas", "juguete", "infantil"] },
  termotanque: { label: "TERMOTANQUE ELÉCTRICO", precioMax: 289999, soloOficial: false, soloBot: true, incluir: ["termotanque"], excluirExtra: ["gas ", "multigas", "solar", "repuesto", "resistencia", "anodo", "ánodo", "instalacion", "instalación", "valvula", "válvula"] },
  heladera: { label: "HELADERAS / FRIGOBAR", precioMax: 1299999, soloOficial: false, soloBot: true, incluir: ["heladera", "frigobar"], excluirExtra: ["anaquel", "estante", "repuesto", "burlete", "funda"] },
  colchones: { label: "COLCHONES / SOMMIER", precioMax: 600000, soloOficial: false, soloBot: true, incluir: ["colchon", "colchón", "sommier"], excluirExtra: ["cubrecolchon", "cubrecolchón", "cubresommier", "inflable", "infable", "broksol", "bestway", "intex", "plegable", "camping", "perro", "gato", "mascota", "cuna", "practicuna", "almohada", "protector", "sabana", "sábana"] },
  monitor: { label: "MONITOR", precioMax: 399999, soloOficial: false, soloBot: true, incluir: ["monitor"], excluirExtra: ["portatil", "portátil", "portable"] },
  notebook: { label: "NOTEBOOKS", precioMax: 1549999, soloOficial: false, soloBot: true, incluir: ["notebook", "laptop"], excluirExtra: ["cargador para", "bateria para", "funda para", "repuesto"] },
  celus: { label: "CELULARES", precioMax: 1200000, soloOficial: false, soloBot: true, incluir: [], excluirExtra: ["funda", "vidrio", "templado", "cargador", "cable"] },
  consolas: { label: "CONSOLAS PS5 / XBOX", precioMax: 1500000, soloOficial: false, soloBot: true, incluir: ["ps5", "playstation", "xbox"], excluirExtra: ["joystick", "control", "dualsense", "juego", "funda", "soporte", "reparacion", "reparación"] },
  teclados: { label: "TECLADOS MEC / MAG", precioMax: 95000, soloOficial: false, soloBot: true, incluir: ["teclado"], excluirExtra: ["keycap", "switch", "funda", "cable", "combo"] },
  mouse: { label: "MOUSE GAMER", precioMax: 89999, soloOficial: false, soloBot: true, incluir: ["mouse"], excluirExtra: ["pad", "mousepad", "skate", "grip", "cable", "combo"] },
  auris: { label: "AURICULARES GAMER / TWS", precioMax: 180000, soloOficial: false, soloBot: true, incluir: ["auricular", "headset", "airpods", "buds", "earbud"], excluirExtra: ["soporte", "stand", "almohadilla", "earpad", "cable", "adaptador", "funda", "repuesto"] },
  sillas: { label: "SILLAS GAMER / OFICINA", precioMax: 299999, soloOficial: false, soloBot: true, incluir: ["silla"], excluirExtra: ["rueda", "piston", "base", "funda", "alfombra", "repuesto", "escritorio", "mesa", "infantil", "kids"] },
  relojes: { label: "RELOJES / SMARTWATCH", precioMax: 240000, soloOficial: false, soloBot: true, incluir: ["reloj", "smartwatch", "watch"], excluirExtra: ["malla", "correa", "funda", "protector", "cargador", "cable", "pared", "despertador"] },
  bicis: { label: "BICICLETAS / CARBONO", precioMax: 2500000, soloOficial: false, soloBot: true, incluir: ["bicicleta", "bici", "mtb", "ruta"], excluirExtra: ["casco", "inflador", "pedal", "asiento", "cubierta", "camara", "cadena", "luz", "candado", "repuesto", "guante", "funda"] },
  pendrives: { label: "PENDRIVES", precioMax: 39999, soloOficial: false, soloBot: true, incluir: ["pendrive", "pen drive", "memoria usb"], excluirExtra: ["adaptador", "cable", "hub", "funda"] },
  deportes: { label: "DEPORTES / CALZADO", precioMax: "", soloOficial: false, soloBot: true, incluir: [], excluirExtra: [] },
  impresoras: { label: "IMPRESORAS WIFI COLOR", precioMax: 279999, soloOficial: false, soloBot: true, incluir: ["impresora", "multifuncion", "multifunción"], excluirExtra: ["tinta", "cartucho", "toner", "cabezal", "botella", "repuesto", "monocromatica", "laser"] },
  gabinetes: { label: "GABINETES GAMER TOP", precioMax: 84999, soloOficial: false, soloBot: true, incluir: ["gabinete"], excluirExtra: ["cooler", "fan", "ventilador", "riser", "tira led", "controladora", "filtro"] },
  parlantes: { label: "PARLANTES BLUETOOTH", precioMax: 675000, soloOficial: false, soloBot: true, incluir: ["parlante", "speaker"], excluirExtra: ["radio reloj", "despertador", "horizon", "funda", "repuesto", "auto", "6x9"] },
  neumaticos: { label: "NEUMÁTICOS R13-R17", precioMax: 159999, soloOficial: false, soloBot: true, incluir: ["neumatico", "neumático", "cubierta"], excluirExtra: ["usado", "recapado", "camara", "moto", "alineacion", "balanceo", "servicio"] },
  cascos: { label: "CASCOS MOTO ECE 22.06", precioMax: 194999, soloOficial: false, soloBot: true, incluir: ["casco"], excluirExtra: ["visor", "mica", "bicicleta", "ciclismo", "kids", "infantil", "repuesto", "intercomunicador"] },
  herramientas: { label: "HERRAMIENTAS 18V/20V TOP", precioMax: 165000, soloOficial: false, soloBot: true, incluir: ["taladro", "atornillador", "amoladora", "rotomartillo", "sierra"], excluirExtra: ["sin bateria", "solo cuerpo", "mecha", "disco", "repuesto", "aspiradora"] },
  hidro: { label: "HIDROLAVADORA INALÁMBRICA", precioMax: 44999, soloOficial: false, soloBot: true, incluir: ["hidrolavadora"], excluirExtra: ["sin bateria", "sin batería", "solo cuerpo", "repuesto", "manguera", "lanza", "pico", "acople", "espumera"] },
  stanley: { label: "TERMO STANLEY / PRO", precioMax: 84999, soloOficial: false, soloBot: true, incluir: ["termo"], excluirExtra: ["imitacion", "imitación", "simil", "símil", "replica", "réplica", "tipo stanley", "tapa", "pico", "cebador", "funda", "termotanque"] },
  monopatin: { label: "MONOPATÍN ELÉCTRICO >=500W", precioMax: 449999, soloOficial: false, soloBot: true, incluir: ["monopatin", "monopatín"], excluirExtra: ["infantil", "kids", "niño", "nino", "rueda", "cubierta", "camara", "cargador", "bateria", "repuesto", "funda", "casco"] },
  padel: { label: "PÁDEL / TENIS PRO", precioMax: 170000, soloOficial: false, soloBot: true, incluir: ["paleta", "pala", "raqueta"], excluirExtra: ["funda", "grip", "overgrip", "pelota", "bolso", "paletero", "junior"] },
};

const EXCLUIR_BASE = [
  "bootleg", "replica", "réplica", "generico", "genérico",
  "sin caja", "impreso 3d", "impresion 3d", "impresión 3d",
  "usado", "usada", "exhibicion", "exhibición", "reacondicionado", "refurbished",
];

const KIDS_RE = /\b(kids?|ni[ñn][oa]s?|infantil(?:es)?|beb[eé]s?|junior|jr|toddler|infant|youth|preescolar|colegial|boys?|girls?|gs|ps|td|baby)\b/i;

const MON_ACC_RE = /\b(soporte|brazo|base|elevador|cable|adaptador|funda|protector|filtro|barra\s+de\s+luz|fuente|bebes?|cardiaco|presion|parlante|estudio|monitor\s+de\s+estudio|monitores\s+de\s+estudio|audio|altavoz|studio|switch|kvm|splitter|hub|dock(?:ing)?|selector|conmutador|extensor|conversor|capturadora|matriz|divisor|repetidor|transmisor|receptor|portatil|portable|de\s+viaje|para\s+\d*\s*monitores?|\d+\s+monitores)\b/i;

const EXCLUIR_COL_RE = /\b(bootleg|replica|réplica|alternativ[oa]|impres[oa]\s*(?:en\s*)?3d|impresi[oó]n\s*(?:en\s*)?3d|en\s*3d|3d|resina|resin|filamento|pla|stl|artesanal|hech[oa]\s+a\s+mano|pintad[oa]\s+a\s+mano|custom(?:izad[oa])?|personalizad[oa]|fan\s*art|imitaci[oó]n|s[ií]mil|copia|clon|truch[oa]|fals[oa]|no\s+original|sin\s+marca|unbranded|knockoff|loose|generico|genérico|sin\s+caja|llavero|keychain|pocket\s+pop|ct\s+toys|demoniacal(?:\s+fit)?|legend\s+creation|body[\s\-]*kun|body[\s\-]*chan|maniqui|maniquí|tipo\s+(?:sh|figuarts|nendoroid|figma|neca|funko)|estilo\s+(?:nendoroid|figma|funko)|inspirad[oa]\s+en|modelo\s+funko|protectora?s?|acetato|caja\s+protectora|para\s+pintar|p\/pintar|sin\s+pintar|diy|en\s+blanco|male\s*\/?\s*female|k[\-\s]?pop\s+demon\s+hunters|funda|acrilico|acrílico|base\s+sola|bases?|peanas?|stands?|soportes?|expositores?|accesorios?|diorama\s+vacio|para\s+figuras?|repuestos?|sticker|poster|póster|taza|taz[oó]n(?:es)?|mates?\b|bombillas?|vasos?|botellas?|cantimploras?|c[oó]mics?|mangas?|tomos?|revistas?|libros?|enciclopedias?|retropick|cartucheras?|mochilas?|remeras?|buzos?|medias|pijamas?|gorras?|peluches?|plush|almohad[oó]n|sonajero|mordillo|chupete|mamadera|pelotero|primera\s+infancia)\b/i;
const VENDEDORES_BOOTLEG_RE = /\b(la\s+tiendita\s+de\s+lolo|tiendita\s+de\s+lolo|tiendapimbi|tienda\s+pimbi)\b/i;

const MARCAS_TOP_DEPORTE = ["adidas", "nike", "puma", "under armour", "vans", "salomon"];
const MARCAS_RESTO_DEPORTE = ["asics", "reebok", "new balance", "fila", "converse", "mizuno", "saucony", "olympikus", "kappa", "le coq", "umbro", "diadora", "jordan", "skechers", "dc shoes", "lotto"];

let rawItems = [];
let filteredItems = [];
let selectedUids = new Set();
let vistosMap = {};
let historicoSet = new Set();
let tgConfig = {
  token: "",
  chatId: "",
  autoTopic: true,
  topicElectro: "2",
  topicHardware: "3",
  topicDeportes: "4",
  topicVarios: "5",
  topicMl: "",
};
let affConfig = { mattWord: "", mattTool: "", requireAff: false, autoSec: true };
let activeScanKey = "";

const els = {};

function $(id) {
  return document.getElementById(id);
}

function norm(str) {
  return String(str || "")
    .toLowerCase()
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "");
}

function tieneMarca(tNorm, lista) {
  return lista.some((m) => new RegExp(`\\b${m.replace(/\s+/g, "\\s+")}\\b`, "i").test(tNorm));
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

function extraerFrigorias(tNorm) {
  const mFg = tNorm.match(/\b(\d{4,5})\s*(?:fg|frig(?:orias)?|f)\b/);
  if (mFg) {
    const val = parseInt(mFg[1], 10);
    if (val >= 2000 && val <= 12000) return val;
  }
  const mW = tNorm.match(/\b(\d{4,5})\s*w(?:atts)?\b/);
  if (mW) {
    const watts = parseInt(mW[1], 10);
    if (watts >= 2000 && watts <= 14000) {
      const fg = Math.round(watts * 0.86);
      if (fg >= 2000 && fg <= 12000) return fg;
    }
  }
  return 0;
}

function pulgadasMonitor(tNorm) {
  const m = tNorm.match(/\b(1[0-9]|2[0-9]|3[0-9]|4[0-9])(?:[.,](\d))?\s*(?:"|''|´´|”|″|pulg(?:adas)?\.?|in\b)/);
  if (m) return m[2] ? parseFloat(`${m[1]}.${m[2]}`) : parseFloat(m[1]);
  const m2 = tNorm.match(/\bmonitor\s+(?:gamer\s+|led\s+|ips\s+|va\s+|fhd\s+|curvo\s+){0,3}(1[0-9]|2[0-9]|3[0-9]|4[0-9])(?:[.,](\d))?\b(?!\s*(?:hz|ms|w|v|k|p))/);
  if (m2) return m2[2] ? parseFloat(`${m2[1]}.${m2[2]}`) : parseFloat(m2[1]);
  return null;
}

function esFHD(tNorm) {
  return /\b(fhd|full\s*hd|1080p?|1920\s*x\s*1080)\b/.test(tNorm);
}

// Motor unificado con TODAS las reglas canónicas de los .py del repo
const SW_RE = /\b(smartwatch|reloj\s+inteligente|galaxy\s+watch|apple\s+watch|garmin\s+(?:forerunner|venu|instinct|fenix|vivoactive)|amazfit|huawei\s+watch|xiaomi\s+watch|redmi\s+watch|fitbit|polar\s+(?:ignite|vantage|pacer|grit\s*x|unite|m430|loop))\b/;
const SW_BAD_RE = /\b(malla|correa|funda|carcasa|protector|templado|vidrio|film|cargador|cable|base|soporte|repuesto|infantil|kids|nino|campera|buzo|chaleco|pantalon|calza|remera|pullover|sweater|fleece|indumentaria|ropa|abrigo|microfleece|microchill|half\s*zip|band\b|smart\s*band|mi\s*band|galaxy\s+fit\s*[123]?|redmi\s+watch\s*(?:[123]\b|3\s+active|4\s+active|5\s+active|5\s+lite|lite|active)|mi\s+watch\s+lite|amazfit\s+(?:bip\s*(?:[123u]|lite)\b|gts\s*[12]\b|gtr\s*[12]\b)|galaxy\s+watch\s*[1-4]\b|apple\s+watch\s*(?:series\s*[1-6]\b|s[1-6]\b|se\s*1\b)|haylou|colmi|kieslect|gadnic|noblex|noga|soul|exo|stromberg|zl02|t500|t800|t900|w26|dt\d+|hk\d+)\b/;

const IMP_BAD_RE = /^\s*(?:tinta|botella|kit\s+de\s+tinta|pack\s+tinta|cartucho|toner|cabezal|papel|resma)\b|\b(cartucho|tinta\s+para|botellas?\s+de\s+tinta|kit\s+de?\s+tintas?|pack\s+x?\s*\d*\s*tintas?|toner|resma|papel|cabezal|almohadilla|reset|chip|cable|fuente|transformador|bandeja|rodillo|fusor|drum|tambor|unidad\s+de\s+imagen|correa|engranaje|repuesto|reparacion|service|funda|soporte|mesa|termica|comanda|ticket|etiqueta|etiquetadora|portatil|bolsillo|instantanea|3d|filamento|pla\b|resina|monocromatic[oa]|blanco\s+y\s+negro|laser\s+mono|neverstop|m11\d|m21\d|gm\d{3,4}|hl[\-\s]?\d+|dcp[\-\s]?l\d+|mfc[\-\s]?l\d+|laserjet\s+(?:pro\s+)?m\d+|usad[oa]|reacondicionad[oa]|sin\s+cabezal|para\s+repuesto)\b/;
const GAB_BAD_RE = /^\s*(?:cooler|refrigeracion|ventilador|fan|kit\s+cooler|pack\s+cooler)\b|\b(?:cooler|refrigeracion|ventilador|fan)s?\s+(?:para\s+|de\s+)?gabinete\b|\b(tira\s+led|controladora|hub|filtro\s+antipolvo|soporte\s+gpu|riser|panel\s+lateral|repuesto|kit\s+teclado|combo\s+gabinete)\b/;
const NEU_CAP_STD = { 13: 75000, 14: 85000, 15: 98000, 16: 115000, 17: 135000, 18: 150000 };
const NEU_MIN_STD = { 13: 28000, 14: 32000, 15: 36000, 16: 42000, 17: 50000, 18: 55000 };
const NEU_CAP_TOP = { 13: 95000, 14: 105000, 15: 125000, 16: 145000, 17: 165000, 18: 185000 };
const NEU_MIN_TOP = { 13: 35000, 14: 40000, 15: 45000, 16: 52000, 17: 62000, 18: 70000 };
const NEU_MED_RE = /\b(1[4-9][05]|2[0-9][05]|3[01][05])\s*[\/\- ]\s*([3-8][05])\s*(?:z?r|r\b|\/|\s|-)\s*(1[3-8])(?:\b|c)/;
const NEU_BAD_RE = /\b(banco|rectificador|martillo|pistola|llave|clavadora|amoladora|taladro|compresor|inflador|criquet|gato|silla|alineacion|balanceo|rotacion|colocacion|servicio|camara\b|llanta\s+sola|taza\s+de\s+rueda|cubre\s+rueda|cadenas?\s+(?:de|para)\s+nieve|parche|tarugo|valvula|moto|cuatriciclo|bicicleta|carretilla|tractor|autoelevador|producto\s+test|usad[oa]|recapad[oa]|reconstruid[oa]|vulcanizad[oa]|detalle|falla|outlet|exhibicion)\b|\bdot\s*(?:201\d|202[0-4]|\d{2}(?:1\d|2[0-4])\b)|\b(?:fabricacion|ano)\s*(?:201\d|202[0-4])\b/;
function neumaticoOk(tg) { return NEU_MED_RE.test(tg) && !NEU_BAD_RE.test(tg); }
function neumaticoRod(tg) { const m = NEU_MED_RE.exec(tg); return m ? parseInt(m[3], 10) : 0; }
function neumaticoTop(tg) { return /\b(michelin|bridgestone|pirelli|goodyear|continental|dunlop|yokohama|hankook|firestone|bfgoodrich|kumho|toyo|falken|nexen|fate|cooper|general\s+tire)\b/.test(tg); }
const CASCO_BAD_RE = /^\s*(?:visor|mica|pinlock|intercomunicador|funda|bolso|soporte|mentonera|almohadilla|interior|tornillo|mecanismo|antiparra)\b|\b(?:visor|mica|pinlock|funda|bolso|soporte|mentonera|almohadilla|interior|tornillo|mecanismo)\s+(?:para|de)\s+casco\b|\b(solo\s+visor|visor\s+solo|intercomunicador|repuesto|guante|campera|baul|bicicleta|ciclismo|mtb|skate|ski|obra|industrial|nino|kids|infantil|usad[oa]|exhibicion|detalle|falla|outlet)\b|\b(?:fabricacion|ano)\s*(?:201\d|202[0-4])\b/;
function cascoOk(tg) { return /\bcasco\b/.test(tg) && /(?:\bece\s*(?:r?\s*)?)?22[\.\-\s]*06\b|\bece[\s\-]*r?2206\b/.test(tg) && !CASCO_BAD_RE.test(tg); }
const CASCO_MARCA_CONOCIDA_RE = /\b(ls2|mt\s+helmets|mt|hjc|agv|shoei|arai|shark|nolan|bell|scorpion|kyt|airoh|caberg|nexx|schuberth|icon|alpinestars|hawk|mac\b|vertigo|nzi|peels|smk|axxis|studds|shiro|halcon|pro\s*tork|gp\s*23|gp23|zeus|kyo|vcan|v[\-\s]?can|origo|edge|yohe|bilmola|masei|suomy|x[\-\s]?lite|held|just1|leatt|fox|fly\s+racing|o'?neal|oneal|thor|troy\s+lee|biltwell|roeg|torc|mdr|okinoi|kraft|bieffe|norisk|asx|r7|kov|ich|shaft|bamp)\b/;
function cascoTop(tg) { return /\b(ls2|mt\s+helmets|mt|hjc|agv|shoei|arai|shark|nolan|bell|scorpion|kyt|airoh|caberg|nexx|schuberth|icon|alpinestars)\b/.test(tg); }
function cascoTipo(tg) {
  if (/\b(rebatible|modular|flip[\-\s]?up)\b/.test(tg)) return "rebatible";
  if (/\b(cross|enduro|motocross|off[\-\s]?road|dual)\b/.test(tg)) return "cross";
  if (/\b(abierto|jet\b|open\s+face|retro|vintage|custom|cafe\s+racer|bobber|bowie)\b/.test(tg)) return "jet";
  return "integral";
}
const PARL_RE = /\b(parlante|altavoz|speaker|jbl\s+(?:go|clip|flip|charge|xtreme|boombox|partybox)|marshall\s+(?:willen|emberton|middleton|acton|stanmore)|sony\s+(?:srs|ult\s+field)|bose\s+soundlink)\b/;
const PARL_BAD_RE = /\b(funda|estuche|cargador|cable|soporte|tripode|correa|bateria\s+de\s+repuesto|repuesto|reparacion|placa|radio\s+reloj|despertador|horizon|imitacion|generico|simil|tipo\s+jbl|replica|auricular|barra\s+de\s+sonido|soundbar|techo|embutir|6x9|tweeter|subwoofer\s+auto|para\s+auto)\b/;
function HERR_OK(tg) {
  return /\b(dewalt|makita|bosch|milwaukee|metabo|einhell)\b/.test(tg) && /\b(18\s*v|20\s*v)\b/.test(tg) &&
    /\b(taladro|atornillador|percutor|amoladora|llave\s+de\s+impacto|rotomartillo|sierra\s+circular|sierra\s+caladora)\b/.test(tg) &&
    !/^\s*(?:bateria|cargador|maletin|disco|mecha|hoja)\b|\b(sin\s+bateria|solo\s+cuerpo|bare\s+tool|sin\s+cargador|mechas?|brocas?|discos?|puntas?|set\s+de|bateria\s+sola|cargador\s+de\s+bateria|cargador\s+18v|cargador\s+20v|maletin\s+vacio|bolso|carbon|carbones|mandril|interruptor|rotor|inducido|repuesto|accesorio|hoja\s+de|lija|cadena|espada|carretel|tanza|linterna|soplador|aspiradora|12\s*v|3\.6\s*v|4\s*v)\b/.test(tg);
}
const CELU_VIEJO_RE = /\b(galaxy\s*(?:a0[123]|a1[0-3]|a2[0-2]|a3[0-2]|a5[0-2]|a7[01]|s(?:7|8|9|10|20|21)|note\s*(?:8|9|10|20)|j[2-8])|moto\s*(?:g[6-9]|g2[02]|g3[01]|g41|g51|g60|e[67]|one)|redmi\s*(?:7|8|9|10)\b|redmi\s*note\s*(?:7|8|9|10)\b|iphone\s*(?:6|7|8|x\b|xr|xs|11|12|se\s*2020)|lg\s*(?:k\d+|g[6-8]|v\d+)|alcatel|nokia\s*(?:[1-5]\.\d|2\.|3\.)|huawei\s*(?:p(?:10|20|30)|y[5-9]|mate\s*(?:10|20))|usad[oa]|reacondicionad[oa]|refurbished|exhibicion|seminuev[oa]|caja\s+abierta|detalle)\b/;
const PERFUMES_TOP_RE = /\b(dior|chanel|ysl|yves\s+saint\s+laurent|carolina\s+herrera|paco\s+rabanne|rabanne|jean\s+paul\s+gaultier|versace|giorgio\s+armani|armani|givenchy|lancome|calvin\s+klein|hugo\s+boss|boss\b|kenzo|bvlgari|prada|valentino|tom\s+ford|creed|acqua\s+di\s+gio|invictus|good\s+girl|212\b|sauvage|bleu\b|dolce|gabbana|moschino|nina\s+ricci|mugler|hermes|burberry|montblanc|lacoste|ralph\s+lauren|azzaro|issey\s+miyake|gucci|chloe|marc\s+jacobs|narciso\s+rodriguez|viktor)\b/;
const PILETA_MARCA_TOP_RE = /\b(pelopincho|intex|bestway|mor\b|sol\s+de\s+verano)\b/;
const AUTO_ML_BASURA_COMUN_RE = /\b(?:repuestos?|accesorios?\s+para|para\s+(?:taladro|amoladora|licuadora|cafetera|hidrolavadora|sierra|horno|cocina|heladera|lavarropas)|jarra\s+de\s+repuesto|vaso\s+de\s+repuesto|bateria\s+sola|solo\s+bateria|cargador\s+solo|estuche\s+vacio|decant|tester|muestra|vial|replica|imitacion|simil|usad[oa]|reacondicionad[oa]|refurbished|exhibicion)\b|^\s*(?:funda|cable|adaptador|mechas?|brocas?|disco\s+de\s+corte|lijas?|carbones?|puntas?|boquillas?|mangueras?|filtros?|tapas?|cuchillas?|sellos?|empaques?|bolsas?|esponjas?|perillas?|tornillos?|clavos?|tarugos?|pegamento|juego\s+de\s+(?:mechas|brocas|puntas)|set\s+de\s+(?:mechas|brocas|puntas))\b/;

function evaluarReglasBot(item) {
  const t = norm(item.titulo);
  const p = Number(item.precio) || 0;
  const desc = Number(item.descuento) || 0;
  if (p <= 0) return null;

  // 1. Coleccionables / Juguetes
  if (!EXCLUIR_COL_RE.test(item.titulo)) {
    if (t.includes("funko") && t.includes("bitty")) {
      if (p >= 2000 && p <= 7999) return "Funko Bitty < $8k";
    }
    if (t.includes("funko") && /\bpins?\b/.test(t)) {
      if (p >= 2000 && p <= 9999) return "Funko Pop Pin < $10k";
    } else if (t.includes("funko") && /\bsoda\b/.test(t)) {
      if (p >= 6000 && p <= 18600) return "Funko Soda <= $18.6k";
    } else if (t.includes("funko") && !t.includes("bitty") && !/\bpins?\b/.test(t) && !/\b(mini\s+figura|minifigura|mystery\s+mini|pocket\s+pop|llavero|keychain|peluche|plush)\b/.test(t) && (/\bpop\b/.test(t) || /#\d{2,5}\b/.test(t) || Boolean(item && item.es_tienda_oficial))) {
      const esEdLim = /\b(edicion\s+limitada|limited\s+edition|chase|special\s+edition|exclusive|exclusivo|glow\s+in\s+the\s+dark|gitd|metallic|flocked|diamond|black\s+light|comic\s+cover|deluxe|super\s+sized|jumbo|10\s*pulg|moment|rides|sdcc|nycc|target\s+exclusive|hot\s+topic)\b/.test(t);
      if (esEdLim && p >= 6000 && p <= 20000) return "Funko Pop Ed. Limitada <= $20k";
      if (p >= 6000 && p <= 18600) return "Funko Pop <= $18.6k";
    }
    if (t.includes("banpresto")) {
      const esBanNoLicenciado = /\b(mario(?:\s+bros)?|super\s+mario|koopa|troopa|luigi|bowser|yoshi|toad|peach|wario|waluigi|donkey\s+kong|sonic|minecraft|roblox|fortnite|stumble\s+guys|skibidi|sprunki|labubu|fnaf|five\s+nights|poppy\s+playtime|huggy|ben\s+10|paw\s+patrol|peppa|bluey|pj\s+masks|articulad[oa])\b/.test(t);
      const esMiniBan = /\b(wcf|wci|ewc|awc|world\s+collect[ai]ble(\s+figure)?|collectible\s+figure|mega\s+wcf|piratas?\s+de\s+kaido|beasts?\s+pirates?|sofvime|sofvimate|tinytan|petit|chibi|paldolce|fluffy\s+puffy|mini\s+figure|mini\s+figura|minifigura|gashapon|gacha|capsule|adverge|candy\s+toy|shokugan|super\s+deformed|deformed|sd|1\/24|1\/20|1\/18|1\/16|1\/15|1\/14|1\/12|(?:[4-9]|1[0-2])\s*cm)\b/.test(t);
      if (!esBanNoLicenciado && !esMiniBan) {
        if (/\bq\s*posket\b/.test(t)) {
          if (p >= 8000 && p <= 30000) return "Banpresto Q Posket <= $30k";
        } else if (p >= 8000 && p <= 39999) {
          return "Banpresto < $40k";
        }
      }
    }
    if (t.includes("mcfarlane")) {
      const esBendy = /\b(bendy|estirables?|poppy\s+playtime)\b/.test(t);
      const esGrandeExp = /\b(7|8|9|10|12)\s*(?:"|''|pulg|in\b)|\b(1[7-9]|2\d|3\d)\s*cm\b/.test(t);
      const esChico = /\b(3|4|5)\s*(?:"|''|pulg|in\b)|\b([5-9]|1[0-4])\s*cm\b|\b(mini|pocket|clips?|llavero|keychain|retro\s*66|super\s+powers|dc\s+retro)\b/.test(t)
        || (t.includes("demon slayer") && !esGrandeExp);
      if (esBendy) {
        if (p >= 4000 && p <= 14999) return "McFarlane Bendy/Estirable < $15k";
      } else if (esChico) {
        if (p >= 4000 && p <= 11999) return "McFarlane chico < $12k";
      } else if (p >= 10000 && p <= 29999) {
        return "McFarlane grande < $30k";
      }
    }
    if (t.includes("blokees")) {
      if (/\b(defender|galaxy|blind\s*box|mini|pocket|[5-9]\s*cm|10\s*cm)\b/.test(t)) {
        if (p >= 2000 && p <= 6499) return "Blokees chico < $6.5k";
      } else if (/\b(action\s+edition|master|deluxe|18\s*cm|20\s*cm|22\s*cm)\b/.test(t)) {
        if (p >= 18000 && p <= 44999) return "Blokees grande < $45k";
      } else if (p >= 6500 && p <= 17999) {
        return "Blokees mediano < $18k";
      }
    }
    if (t.includes("ichibansho")) {
      if (p >= 10000 && p <= 59999) return "Ichibansho < $60k";
    }
    if ((t.includes("minico") || t.includes("iron studios")) && p >= 8000 && p <= 31999) {
      return "MiniCo / Iron Studios < $32k";
    }
    if (!t.includes("funko") && !t.includes("blokees")) {
      if (/\b(s\.?\s*h\.?\s*figuarts|shfiguarts|figuarts)\b/.test(t)) {
        if (/\bfiguarts\s+mini\b/.test(t)) {
          if (p >= 12000 && p <= 31999) return "Figuarts Mini < $32k";
        } else if (p >= 48000 && p <= 84999) {
          return "S.H. Figuarts Original < $85k";
        }
      }
      if (t.includes("nendoroid") && !/\b(rubber|mascot|strap|petit|more|face\s+parts|outfit|pouch|plus)\b/.test(t)) {
        if (p >= 42000 && p <= 69999) return "Nendoroid Original < $70k";
      }
      if (/\bfigma\b/.test(t) && !/\b(archetype|he\s+ver|she\s+ver|dibujo|boceto)\b/.test(t)) {
        if (p >= 50000 && p <= 84999) return "Figma Original < $85k";
      }
      if (/\bneca\b/.test(t)) {
        if (/\b(magnet|iman|keychain|llavero|pins?|badge|sticker|calco|taza|mug|vaso|gorra|remera|poster|puzzle|rompecabezas|blanket|manta|toalla|funda|display|stand\s+solo|base\s+sola|accessory\s+set|diorama\s+solo|plush|peluche|squishy|clip|charm|collar|pulsera|anillo|billetera|mochila|bolso|cartuchera|libreta|cuaderno|lampara|velador|reloj|blind\s*box|mystery|sorpresa|surtido|random|3\.75)\b/.test(t)) {
          return null;
        }
        if (/\b(toony\s+(?:terrors?|classics?)|ben\s+cooper|head\s*knocker|scalers?)\b/.test(t)) {
          if (p >= 18000 && p <= 37999) return "NECA Toony < $38k";
        } else if (/\bclassics?\b/.test(t)) {
          if (p >= 18000 && p <= 44999) return "NECA Classics < $45k";
        } else if (/\b(stitch|lilo|sesame\s+street|retro|reaction|re[\-\s]?action|glow\s+in\s+the\s+dark|gitd|mego|bendy|body\s*knocker|pocket|minifig|tiny|chibi|cute|vinyl|toon|(?:4|5|6)\s*(?:\"|pulg)|1[2-5]\s*cm)\b/.test(t)) {
          if (p >= 18000 && p <= 49999) return "NECA Chico/Retro < $50k";
        } else if (p >= 42000 && p <= 74999) {
          return "NECA Original < $75k";
        }
      }
      if (/\bmarvel\s+legends\b/.test(t) && !/\b(titan\s+hero|epic\s+hero|bend\s+and\s+flex|mech\s+strike|stunt\s+squad|3\.75|retro\s+375|casco|helmet|escudo|shield|mascara)\b/.test(t)) {
        if (p >= 10000 && p <= 24999) return "Marvel Legends < $25k";
      }
      if (/\bblack\s+series\b/.test(t) && !/\b(casco|helmet|lightsaber|sable|force\s+fx|micro\s+galaxy|mission\s+fleet|epic\s+hero|credit\s+collection\s+pin)\b/.test(t)) {
        if (p >= 22000 && p <= 49999) return "Star Wars Black Series < $50k";
      }
      if (/\bdomez\b/.test(t)) {
        if (p >= 2000 && p <= 8999) return "Jazwares Domez < $9k";
        return null;
      }
      if (/\btransformers\b/.test(t) && /\b(hasbro|takara|studio\s+series|legacy|generations|war\s+for\s+cybertron|siege|earthrise|kingdom|age\s+of\s+the\s+primes|masterpiece|dramatic\s+capture|titans?\s*returns?|titan\s*master|core|voyager|leader|deluxe|legends)\b/.test(t) &&
          !/\b(domez|jazwares|authentics|cyberverse|earthspark|botbots|rescue\s+bots|one\s+step|1[\s\-]*step|smash|changer|blokees|funko|mochila|lunchera|(?:[89]|1[0-2])\s*cm|mascara|disfraz|llavero|peluche)\b/.test(t)) {
        if (/\b(titans?\s*returns?|titan\s*master|prime\s*master|battle\s*master|micro\s*master|core\s+class|\bcore\b|legends\s+class|legion|scout|targetmaster|headmaster|mini[\s\-]*con|b4697)\b/.test(t)) {
          if (p >= 5000 && p <= 14999) return "Transformers Chico/Titan < $15k";
          return null;
        }
        if (p >= 15000 && p <= 44999) return "Transformers Hasbro < $45k";
      }
      if (/\bplaymobil\b/.test(t) && !/\b(special\s+plus|duo\s*pack|figures|serie\s+\d|1[\.\s]*2[\.\s]*3|junior|starter\s+pack\s+mini)\b/.test(t)) {
        const mPz = t.match(/\b(\d{2,4})\s*(?:piezas?|pzs?|pcs?)\b/);
        const esSetGrande = mPz && parseInt(mPz[1], 10) >= 70;
        const esLicCol = /\b(volver\s+al\s+futuro|back\s+to\s+the\s+future|delorean|ghostbusters|cazafantasmas|star\s+trek|auto\s+fantastico|knight\s+rider|kitt|brigada\s+a|a[\-\s]?team|magnum|naruto|asterix|porsche|ferrari|mercedes|volkswagen|combi|beetle|escarabajo|aston\s+martin|007|james\s+bond)\b/.test(t);
        if ((esSetGrande || esLicCol) && p >= 22000 && p <= 47999) return "Playmobil Set/Licencia < $48k";
      }
    }
    // Otras figuras premium (>= 65% OFF salvo líneas ya aclaradas con tope propio)
    const superaLinea =
      (t.includes("funko") && t.includes("bitty") && p >= 8000) ||
      (t.includes("funko") && t.includes("pop") && !t.includes("bitty") && ((/\b(edicion\s+limitada|limited\s+edition|chase|special\s+edition|exclusive|exclusivo|glow\s+in\s+the\s+dark|gitd|metallic|flocked|diamond|black\s+light|comic\s+cover|deluxe|super\s+sized|jumbo|10\s*pulg|moment|rides|sdcc|nycc|target\s+exclusive|hot\s+topic)\b/.test(t)) ? p > 20000 : p > 18600)) ||
      (t.includes("ichibansho") && p >= 60000) ||
      (t.includes("minico") && p >= 32000) ||
      (t.includes("banpresto") && p > 49999 && !/\b(grandista|masterlise|ichiban\s*kuji|king\s+of\s+artist|maximatic|smsp)\b/.test(t));
    const esOtraPrem = /\b(tamashii|figuarts|bandai|neca|good\s+smile|nendoroid|figma|max\s+factory|kotobukiya|hot\s+toys|mezco|mafex|revoltech|marvel\s+legends|black\s+series|storm\s+collectibles|sideshow|iron\s+studios|hasbro|takara\s*tomy|transformers|playmobil|inart|myth\s+cloth|threezero|zd\s+toys|joytoy|jada\s+toys|super7|hiya)\b/.test(t);
    if (!superaLinea && esOtraPrem && desc >= 65 && p >= 5000) {
      return `Coleccionable -${desc}%`;
    }
  }

  // 2. Monitores (excluye KVM / switches / splitters / portátiles / <18" / "2 monitores" / parlantes estudio)
  if (/\bmonitor\b/.test(t) && !MON_ACC_RE.test(t)) {
    const pulg = pulgadasMonitor(t);
    if (pulg === null || pulg >= 18) {
      const mHz = t.match(/\b(\d{3})\s*hz\b/);
      if (mHz) {
        const hz = parseInt(mHz[1], 10);
        if (hz > 310 && p <= 274999) return `Monitor ${hz}Hz < $275k`;
        if (hz >= 240 && hz <= 309 && p <= 204999) return `Monitor ${hz}Hz < $205k`;
        if (hz >= 180 && hz <= 239 && p <= 174999) return `Monitor ${hz}Hz < $175k`;
      }
      if (!esFHD(t) && /\b(4k|uhd|ultra\s*hd|3840\s*x\s*2160|2160p)\b/.test(t) && p <= 399999) {
        return "Monitor 4K < $400k";
      }
      if (t.includes("27dq721")) {
        if (p <= 225000) return "Monitor KTC 27DQ721 <= $225k";
        return null;
      }
      if (!esFHD(t) && !/\b(?:1440\s*x\s*900|1600\s*x\s*900|1366\s*x\s*768|1280\s*x\s*720)\b/.test(t) && /\b(qhd|wqhd|2k|1440p|2560\s*x\s*1440|3440\s*x\s*1440)\b/.test(t) && p <= 259999) {
        return "Monitor QHD/2K < $260k";
      }
      if (pulg !== null && pulg >= 18 && pulg <= 20.5 && p >= 20000 && p <= 54999) {
        return `Monitor <=20" < $55k`;
      }
      if (pulg !== null && pulg > 20.5 && pulg <= 22.5 && p >= 25000 && p <= 69999) {
        return `Monitor 21"-22" < $70k`;
      }
      if (pulg !== null && pulg > 22.5 && pulg <= 24.5 && p >= 25000 && p <= 84999) {
        return `Monitor 24" < $85k`;
      }
    }
  }

  // 3. Aires Split Inverter por frigorías reales (sin unidad exterior/interior, reparación ni on-off)
  if ((t.includes("aire acondicionado") || t.includes("split")) && t.includes("inverter") &&
      !/\bon[\s\-]?off\b/.test(t) &&
      !/\b(unidad\s+exterior|unidad\s+interior|evaporadora|condensadora|compresor|plaqueta|reparacion|service|mantenimiento|portatil|ventana|control\s+remoto|soporte|mensula|kit\s+(?:de\s+)?instalacion|cano|funda|repuesto|deflector|motor|placa|turbina)\b/.test(t)) {
    const fg = extraerFrigorias(t);
    if (fg >= 5000 && p <= 1349999) return `Aire Inv ${fg}fg < $1.35M`;
    if (fg >= 4500 && fg < 5000 && p <= 1099999) return `Aire Inv ${fg}fg < $1.1M`;
    if (fg >= 4000 && fg < 4500 && p <= 899999) return `Aire Inv ${fg}fg < $900k`;
    if (fg >= 3000 && fg < 4000 && p <= 705000) return `Aire Inv ${fg}fg <= $705k`;
    if (fg >= 2000 && fg < 3000 && p <= 599999) return `Aire Inv ${fg}fg < $600k`;
  }

  // 4. Lavasecarropas (>=8kg) y Lavarropas automático >=5kg (sin turbina/reparación/repuestos)
  if ((t.includes("lavasecarropas") || t.includes("lavaseca")) &&
      !/\b(turbina|reparacion|service|mantenimiento|motor|plaqueta|placa|tambor|fuelle|correa|ruleman|rodamiento|puerta|tapa|resistencia|electrovalvula|presostato|manguera|filtro|bomba|repuesto|funda|cobertor|juguete|mini|portatil|por\s+calor)\b/.test(t)) {
    const mKg = t.match(/\b(\d{1,2}(?:[.,]\d)?)\s*(?:kg|k\b|\/\d)/);
    const kg = mKg ? parseFloat(mKg[1].replace(",", ".")) : null;
    if ((kg === null || kg >= 8.0) && p >= 300000 && p <= 900000) {
      const esLavasecaTop = /\b(samsung|lg|electrolux|whirlpool|drean|midea|candy|philco|hisense|bosch|ariston)\b/.test(t);
      return esLavasecaTop ? "Lavasecarropas Top >=8kg <= $900k" : "Lavasecarropas >=8kg <= $900k";
    }
  }
  if (t.includes("lavarropas") && !t.includes("lavaseca") &&
      !/\b(turbina|reparacion|service|mantenimiento|motor|plaqueta|placa|tambor|fuelle|correa|ruleman|rodamiento|puerta|tapa|resistencia|electrovalvula|presostato|manguera|filtro|bomba|mini|portatil|semiautomatico|semi[\s\-]+automatico|carga\s+manual|manual|clasico|familia|lrdr|ltdr|codini|wanke|steelhome|columbia\s+lsc|paleta|centrifugador|tacho|infantil|juguete|repuesto|funda)\b/.test(t)) {
    const mKgLav = t.match(/\b(\d{1,2}(?:[.,]\d)?)\s*kg\b/);
    const kgLav = mKgLav ? parseFloat(mKgLav[1].replace(",", ".")) : null;
    const tSinDes = t.replace(/desagote\s+auto(?:matico)?/g, " ");
    const esAuto = (kgLav === null || kgLav >= 5.0) &&
      /\b(automatico|inverter|carga\s+frontal|fuzzy|next|concept)\b/.test(tSinDes) &&
      !tSinDes.includes("concept 5.05");
    if (esAuto) {
      if (/\b(carga\s+superior|c\/superior|c\.\s*superior|sup\.|superior|wmcvsl\w*|top\s+load)\b/.test(t)) {
        if (p >= 150000 && p <= 399999) return "Lavarropas Carga Sup < $400k";
      } else {
        if (t.includes("inverter") && p >= 200000 && p <= 515000) return "Lavarropas Inverter <= $515k";
        if (/\b(samsung|lg|whirlpool|bosch)\b/.test(t) && p >= 200000 && p <= 499999) return "Lavarropas Top < $500k";
        if (p >= 180000 && p <= 499999) return "Lavarropas Auto < $500k";
      }
    }
  }

  // Helper interno: medida real sin confundir marca "King Koil" con tamaño King
  const detectarMedidaColchon = (txt) => {
    const s = txt.replace(/\b(king\s+koil|maxi\s*king|maxiking|king\s+rest)\b/g, " ");
    if (/\b(1\s*plaza\s*y\s*media|1\s*1\/2|plaza\s*y\s*media|100\s*x?\s*190|190\s*x?\s*100|100\s*x?\s*200|200\s*x?\s*100|105\s*x?\s*190|190\s*x?\s*105|1[.,]00?\s*x\s*1[.,]90?|1[.,]90?\s*x\s*1[.,]00?|1[.,]00?\s*x\s*2[.,]00?|2[.,]00?\s*x\s*1[.,]00?|1[.,]05\s*x\s*1[.,]90?|1[.,]90?\s*x\s*1[.,]05)\b/.test(s)) return "1pm";
    if (/\b(1\s*plaza|una\s*plaza|1\s*pl\b|0?80\s*x?\s*190|190\s*x?\s*0?80|0?90\s*x?\s*190|190\s*x?\s*0?90|0?80\s*x?\s*200|200\s*x?\s*0?80|0?90\s*x?\s*200|200\s*x?\s*0?90|0?[.,]80?\s*x\s*1[.,]90?|1[.,]90?\s*x\s*0?[.,]80?|0?[.,]90?\s*x\s*1[.,]90?|1[.,]90?\s*x\s*0?[.,]90?|0?[.,]80?\s*x\s*2[.,]00?|0?[.,]90?\s*x\s*2[.,]00?)\b/.test(s)) return "1p";
    if (/\b(2\s*plazas?\s*y\s*media|2\s*1\/2|dos\s*plazas|2\s*plazas?|130\s*x?\s*190|190\s*x?\s*130|140\s*x?\s*190|190\s*x?\s*140|150\s*x?\s*190|190\s*x?\s*150|1[.,]30?\s*x\s*1[.,]90?|1[.,]90?\s*x\s*1[.,]30?|1[.,]40?\s*x\s*1[.,]90?|1[.,]90?\s*x\s*1[.,]40?|1[.,]50?\s*x\s*1[.,]90?|1[.,]90?\s*x\s*1[.,]50?|1[.,]40?\s*x\s*2[.,]00?)\b/.test(s)) return "2p";
    if (/\b(queen(?:\s*size)?|160\s*x?\s*190|190\s*x?\s*160|160\s*x?\s*200|200\s*x?\s*160|1[.,]60?\s*x\s*1[.,]90?|1[.,]90?\s*x\s*1[.,]60?|1[.,]60?\s*x\s*2[.,]00?|2[.,]00?\s*x\s*1[.,]60?)\b/.test(s)) return "queen";
    if (/\b(king(?:\s*size)?|180\s*x?\s*200|200\s*x?\s*180|200\s*x?\s*200|1[.,]80?\s*x\s*2[.,]00?|2[.,]00?\s*x\s*1[.,]80?|2[.,]00?\s*x\s*2[.,]00?)\b/.test(s)) return "king";
    return null;
  };
  const tCol = `${t} ${norm(item.link || "").replace(/-/g, " ")}`;

  // 4b. Combo Sommier + Colchón (OBLIGATORIO ambos juntos)
  if (/\bsommier\b/.test(t) && /\bcolchon(?:es)?\b/.test(t) &&
      !/\b(sin\s+colchon(?:es)?|base\s+sommier|respaldo|cabecera|almohada|sabana|acolchado|cubre|cubre\s*colchon|cubre\s*sommier|funda|protector|base\s+sola|base\s+de\s+sommier|solo\s+sommier|solo\s+colchon|colchon\s+solo|infl?able|hinchable|plegable|broksol|bestway|intex|coleman)\b/.test(tCol)) {
    const med = detectarMedidaColchon(tCol);
    if (med === "king" && p >= 220000 && p <= 599999) return "Sommier + Colchón King < $600k";
    if (med === "queen" && p >= 180000 && p <= 499999) return "Sommier + Colchón Queen < $500k";
    if (med === "2p" && p >= 150000 && p <= 449999) return "Sommier + Colchón 2 / 2 1/2 plazas < $450k";
    if (med === "1pm" && p >= 110000 && p <= 339999) return "Sommier + Colchón 1 1/2 plaza < $340k";
    if (med === "1p" && p >= 80000 && p <= 249999) return "Sommier + Colchón 1 plaza < $250k";
  }

  // 4c. Colchones solos (sin sommier, sin cubrecolchón, sin inflables/cuna/colchonetas)
  if (/\bcolchon(?:es)?\b/.test(t) && !/\bsommier\b/.test(t) &&
      !/\b(cubre\s*colchon|cubre\s*sommier|infl?able|hinchable|de\s+aire|aires|camping|pileta|agua|flotador|bestway|intex|broksol|coleman|klimber|natway|waterdog|spinit|plegable|perro|gato|mascota|cucha|cuna|practicuna|bebe|moises|cambiador|colchoneta|yoga|gimnasia|pilates|playa|reposera|sillon|futon|almohada|cubre|funda|protector|sabana|acolchado|topper|respaldo|cabecera|antiescaras|masajeador|camilla|juguete|muneca|base\s+sola|base\s+de\s+sommier|catre)\b/.test(tCol)) {
    const med = detectarMedidaColchon(tCol);
    if (med === "king" && p >= 120000 && p <= 349999) return "Colchón King < $350k";
    if (med === "queen" && p >= 80000 && p <= 199999) return "Colchón Queen < $200k";
    if (med === "2p" && p >= 60000 && p <= 159999) return "Colchón 2 / 2 1/2 plazas < $160k";
    if (med === "1pm" && p >= 40000 && p <= 119999) return "Colchón 1 1/2 plaza < $120k";
    if (med === "1p" && p >= 25000 && p <= 69999) return "Colchón 1 plaza < $70k";
  }

  // 5. Heladeras / Frigobares
  if ((t.includes("heladera") || t.includes("frigobar")) &&
      !/\b(anaquel|estante|repuesto|burlete|cajon|funda|iman|juguete|infantil)\b/.test(t)) {
    if (t.includes("frigobar") && p >= 70000 && p <= 200000) return "Frigobar <= $200k";
    const mL = t.match(/\b(\d{2,3})\s*(?:lt|lts|l|litros)?\b/);
    const litros = mL ? parseInt(mL[1], 10) : 0;
    const topFrio = /\b(samsung|lg|whirlpool|electrolux|bosch|general\s+electric|ariston)\b/.test(t);
    if (/\bside[\s\-]*by[\s\-]*side\b/.test(t) && p >= 400000 && p <= 999999) {
      return "Heladera Side by Side < $1M";
    }
    if (litros >= 420 && t.includes("inverter") && t.includes("no frost")) {
      if (topFrio && p >= 500000 && p <= 1299999) return "Heladera NFI >=420L Top < $1.3M";
      if (p >= 500000 && p <= 1199999) return "Heladera NFI >=420L < $1.2M";
    }
    if (litros >= 390 && litros <= 419 && t.includes("inverter") && t.includes("no frost") && p >= 450000 && p <= 999999) {
      return `Heladera NFI ${litros}L < $1M`;
    }
    if (litros >= 300 && litros <= 389 && t.includes("inverter") && t.includes("no frost")) {
      if (topFrio && p >= 400000 && p <= 1000000) return "Heladera NFI >=300L Top <= $1M";
      if (p >= 400000 && p <= 900000) return "Heladera NFI >=300L <= $900k";
    }
    if (litros >= 200 && t.includes("inverter") && p >= 250000 && p <= 620000) return "Heladera Inv >=200L <= $620k";
    if (litros >= 200 && p >= 180000 && p <= 500000) return "Heladera >=200L <= $500k";
  }

  // 6. Smart TV 4K / QLED (75" y 65" diferenciando marca TOP vs NO TOP)
  if (/\b(tv|televisor|smart\s*tv)\b/.test(t) && !/\b(soporte|control|rack|mesa|deco|box)\b/.test(t)) {
    const es4k = /\b(4k|uhd|qled|oled|miniled|mini\s*led)\b/.test(t);
    const esQled = /\b(qled|oled|miniled|mini\s*led)\b/.test(t);
    const topTv = /\b(samsung|lg|sony|tcl|hisense|philips)\b/.test(t);
    const mP = t.match(/\b(50|55|58|60|65|70|75|85)\s*(?:pulg|"|''|\b)/);
    if (es4k && mP) {
      const pulg = parseInt(mP[1], 10);
      if (pulg >= 75 && esQled) {
        if (topTv && p >= 500000 && p <= 1899999) return `TV ${pulg}" QLED (TOP) < $1.9M`;
        if (!topTv && p >= 500000 && p <= 1699999) return `TV ${pulg}" QLED < $1.7M`;
      } else if (pulg >= 75) {
        if (topTv && p >= 450000 && p <= 1750000) return `TV ${pulg}" 4K (TOP) <= $1.75M`;
        if (!topTv && p >= 450000 && p <= 1600000) return `TV ${pulg}" 4K <= $1.6M`;
      } else if (pulg >= 65 && esQled) {
        if (topTv && p >= 350000 && p <= 1200000) return `TV ${pulg}" QLED (TOP) <= $1.2M`;
        if (!topTv && p >= 350000 && p <= 1050000) return `TV ${pulg}" QLED <= $1.05M`;
      } else if (pulg >= 65) {
        if (topTv && p >= 280000 && p <= 950000) return `TV ${pulg}" 4K (TOP) <= $950k`;
        if (!topTv && p >= 280000 && p <= 850000) return `TV ${pulg}" 4K <= $850k`;
      } else if (pulg >= 55 && pulg < 65 && esQled && p >= 250000 && p <= 650000) {
        return `TV ${pulg}" QLED <= $650k`;
      } else if (pulg >= 55 && pulg < 65 && p >= 220000 && p <= 580000) {
        return `TV ${pulg}" 4K <= $580k`;
      } else if (pulg >= 50 && pulg < 55 && esQled && p >= 200000 && p <= 550000) {
        return `TV ${pulg}" QLED <= $550k`;
      } else if (pulg >= 50 && p >= 180000 && p <= 480000) {
        return `TV ${pulg}" 4K <= $480k`;
      }
    }
  }

  // 7. Pequeños electro, cocinas, hogar, camping y movilidad
  if (/\b(freidora\s+(?:de\s+aire|sin\s+aceite|a\s+aire)|air\s*fryer)\b/.test(t)) {
    if ((/\b([6-9](?:[.,]\d)?|1[0-2](?:[.,]\d)?)\s*(?:l|lt|lts|litros)\b|\bdoble\b/.test(t)) && p >= 30000 && p <= 95000) {
      return "Air Fryer >=6L <= $95k";
    }
    if (/\b5(?:[.,]\d)?\s*(?:l|lt|lts|litros)\b/.test(t) && p >= 25000 && p <= 85000) {
      return "Air Fryer 5L <= $85k";
    }
  }
  if (t.includes("microondas") && !/\b(plato|soporte|mueble|repuesto|porta)\b/.test(t) && p >= 45000 && p <= 109999) {
    const mL = t.match(/\b(\d{2})\s*(?:l|lt|lts|litros)\b/);
    if (!mL || parseInt(mL[1], 10) > 20) return "Microondas >20L < $110k";
  }
  if (/\bcafetera\b/.test(t) &&
      !/\b(para\s+cafetera|para\s+nespresso|para\s+dolce|capsulas?\s+de\s+cafe|capsulas?\s+compatibles?|pack\s+x?\s*\d+|x\s*\d+\s*capsulas?|cafe\s+molido|cafe\s+en\s+grano|granos?|polvo|descafeinado|espumador|aeroccino|portacapsulas?|porta\s*capsulas?|organizador|descalcificador|limpiador|filtro|jarra|vaso|taza|repuesto|junta|anillo|deposito|tanque|bandeja|cuchara|tamper|molinillo|moka|italiana|francesa|prensa|embolo|goteo|manual|portatil)\b/.test(t) &&
      /\b(nespresso|dolce\s*gusto|capsulas?|essenza|inissia|pixie|citiz|vertuo|genio\s*s|piccolo|minime|mini\s*me|lumio|infinissima|krups|delonghi|de\s*longhi|oster\s+prima\s*latte)\b/.test(t) &&
      p >= 45000 && p <= 159999) {
    return "Cafetera Cápsulas Nespresso/Dolce Gusto < $160k";
  }
  if (t.includes("caloventor") && /\b2000\s*w/.test(t) && p >= 5000 && p <= 17999) {
    return "Caloventor 2000W < $18k";
  }
  if (/\bcocina\b/.test(t) && p >= 200000 && p <= 380000 &&
      !/\b((?:1|2|una|dos)\s*(?:hllas?|horn(?:allas?)?)|de\s+mesa|portatil|set\s+de\s+cocina|kit\s+de\s+cocina|piezas?|camping|stanley|tramontina|essen|hudson|cacerolas?|pavas?|teteras?|cubiertos?|vajilla|platos?|vasos?|organizador|isla|carrito|estanteria|monocomando|anafe|horno\s+solo|solo\s+horno|horno\s+empotrable|horno\s+de\s+mesa|campana|extractor|repuestos?|juguete|infantil|mesada|mueble|alacena|bajo\s*mesada|griferia|bacha|sarten(?:es)?|ollas?|cuchillos?|cortina|toalla|perillas?|rejillas?|mecheros?|bisagras?|vidrios?|puerta\s+de|mangueras?|regulador|bateria\s+de|juego\s+de|utensilios?|tablas?|mesa|silla|usad[oa]|reacondicionad[oa])\b/.test(t) &&
      /\b(hornallas?|multigas|gas\s+natural|gas\s+envasado|electric[oa]|vitroceramica|induccion|encendido|horno|escorial|florencia|longvie|morelli|orme|usman|whirlpool|drean|patrick|philco|electrolux|indesit|ariston|siam|bgh|atma|domec|volcan|martiri|orbi|orbes|candor|palace|master|peabody|kanji|enova|midea|hisense|candy|vondom|coventry|columbia|aurora|marshall|gafa|tcl|noblex|smartlife|liliana|ultracomb|fama|depaolo|sol\s+real|brogas|kacemaster)\b/.test(t)) {
    return p <= 340000 ? "Cocina <= $340k" : "Cocina 4 Hornallas ($200k-$380k)";
  }
  // 7b. Lavavajillas (compacto < $310k, 12-16 cubiertos < $560k)
  if (/\blavavajillas?\b/.test(t) &&
      !/\b(lavarropas|pastillas?|sal\s+regeneradora|abrillantador|detergente|canasto|repuesto|manguera|juguete|infantil|para\s+lavavajillas?|apt[oa]\s+lavavajillas?)\b/.test(t)) {
    const mCub = t.match(/\b(\d{1,2})\s*cubiertos?\b/);
    const cub = mCub ? parseInt(mCub[1], 10) : 0;
    if ((cub >= 12 || /\b(1[2-6])\s*cub\b/.test(t)) && p >= 220000 && p <= 559999) {
      return `Lavavajillas ${cub || "12+"} cub < $560k`;
    }
    if ((/\b(compacto|mesada|portatil|mini)\b/.test(t) || (cub >= 4 && cub <= 8)) && p >= 120000 && p <= 309999) {
      return "Lavavajillas Compacto < $310k";
    }
  }
  // 7c. Termotanque eléctrico (>=70L < $290k, 40-69L < $250k)
  if (/\btermotanque\b/.test(t) && /\belectric[oa]\b/.test(t) &&
      !/\b(gas\s+natural|gas\s+envasado|multigas|solar|resistencia|anodo|valvula|instalacion|para\s+termotanque|repuesto)\b/.test(t)) {
    const mLt = t.match(/\b(\d{2,3})\s*(?:l|lt|lts|litros)\b/);
    const lt = mLt ? parseInt(mLt[1], 10) : 0;
    if (lt >= 70 && p >= 100000 && p <= 289999) return `Termotanque Eléct. ${lt}L < $290k`;
    if (lt >= 40 && lt < 70 && p >= 80000 && p <= 249999) return `Termotanque Eléct. ${lt}L < $250k`;
  }
  // 7d. Hidrolavadora inalámbrica < $45k
  if (/\bhidrolavadora\b/.test(t) && /\b(inalambric[oa]|bateria|recargable|cordless|portatil)\b/.test(t) &&
      !/\b(sin\s+bateria|solo\s+cuerpo|bare\s+tool|para\s+hidrolavadora|repuesto|acople|espumera|manguera|lanza)\b/.test(t) &&
      p >= 15000 && p <= 44999) {
    return "Hidrolavadora Inalámbrica < $45k";
  }
  // 7e. Pava eléctrica < $16k
  if (/\bpava\b/.test(t) && /\belectric[oa]\b/.test(t) &&
      !/\b(repuesto|base\s+sola|tapa|filtro|juguete|infantil)\b/.test(t) &&
      p >= 6000 && p <= 15999) {
    return "Pava Eléctrica < $16k";
  }
  // 7f. Monopatín eléctrico >= 500W < $450k
  if (/\bmonopatin\b/.test(t) && /\belectric[oa]\b/.test(t) &&
      !/\b(infantil|nino|nina|kids|3\s+ruedas|triciclo|juguete|rueda|cubierta|camara|maciza|cargador|bateria|repuesto|funda|casco)\b/.test(t)) {
    const mW = t.match(/\b(\d{3,4})\s*w\b/);
    if (mW && parseInt(mW[1], 10) >= 500 && p >= 180000 && p <= 449999) {
      return `Monopatín Eléct. ${mW[1]}W < $450k`;
    }
  }
  // 7g. Cámaras de seguridad WiFi marca top (entrada < $35k, gama media < $45k)
  if (/\b(camara|tapo\s+c\d{3}|ezviz\s+(?:c\d|h\d|ty\d)|imou\s+(?:ranger|cruiser|cue|bullet))\b/.test(t) &&
      /\b(wifi|wi[\-\s]?fi|seguridad|ip|tapo|ezviz|imou|xiaomi)\b/.test(t) &&
      /\b(tp[\-\s]?link|tapo|ezviz|imou|xiaomi|mi\s+camera|reolink|hikvision|dahua)\b/.test(t) &&
      !/\b(memoria|micro\s*sd|disco|webcam|camara\s+web|deportiva|gopro|auto|retroceso|endoscopica|juguete|infantil|falsa|simulada|dummy|soporte|fuente|cable)\b/.test(t)) {
    const esMediaCam = /\b(2k|3mp|4mp|5mp|exterior|ptz|360|dual|color\s+night|solar|c3\d{2}|c5\d{2}|c21\d|c22\d|h[3689]c?|c6n\s+pro|c8[cw])\b/.test(t);
    if (esMediaCam && p >= 15000 && p <= 44999) return "Cámara WiFi Top Gama Media < $45k";
    if (p >= 12000 && p <= 34999) return "Cámara WiFi Top Entrada < $35k";
  }
  // 7h. Termos Stanley < $85k y Waterdog/Coleman/Contigo/Thermos/Lumilagro acero < $40k
  if (/\btermo\b/.test(t) &&
      !/\b(imitacion|replica|simil|tipo\s+stanley|generico|ampolla\s+de\s+vidrio|de\s+vidrio|infantil|juguete|termotanque|tapa|pico|cebador|funda|repuesto)\b/.test(t)) {
    if (/\bstanley\b/.test(t) && p >= 30000 && p <= 84999) return "Termo Stanley < $85k";
    if (/\b(waterdog|coleman|contigo|thermos|lumilagro|montagne|doite)\b/.test(t) &&
        !(/\b(plastico|bidon)\b/.test(t) && !/\b(acero|inox|stainless)\b/.test(t)) &&
        p >= 15000 && p <= 39999) {
      return "Termo Marca Pro < $40k";
    }
  }
  // 7i. Silla oficina ergonómica < $50k
  if (/\bsilla\b/.test(t) && /\b(ergonomica|oficina|escritorio|ejecutiva)\b/.test(t) && !/\b(gamer|gaming)\b/.test(t) &&
      !/\b(ruedas?|piston|base|estrella|apoyabrazos|almohadon|cojin|funda|repuesto|infantil|kids|nino|playa|camping|plegable|comedor)\b/.test(t) &&
      p >= 20000 && p <= 49999) {
    return "Silla Oficina Ergonómica < $50k";
  }

  // 8. Notebooks / Celulares / Tablets / Consolas / Pendrives
  if (/\b(notebook|laptop|macbook)\b/.test(t) &&
      !/^\s*(cargador|fuente|bateria|mochila|base|cooler|funda|estuche|repuesto|teclado|pantalla|cable|adaptador|soporte)\b/.test(t) &&
      !/\b(para\s+notebook|para\s+laptop|chromebook|reacondicionado|refurbished)\b/.test(t)) {
    if (/\bmacbook\s+pro\b/.test(t) && /\bm[234]\b/.test(t) && p >= 1000000 && p <= 2400000) return "MacBook Pro M2/M3/M4 <= $2.4M";
    if (/\bmacbook\s+air\b/.test(t) && /\bm[234]\b/.test(t) && p >= 700000 && p <= 1650000) return "MacBook Air M2/M3/M4 <= $1.65M";
    if (/\brtx\s*(?:4060|4070|5060|5070)\b/.test(t) && p >= 800000 && p <= 1950000) return "Notebook Gamer RTX 4060+ <= $1.95M";
    if (/\brtx\s*(?:20|30|40|50)\d{2}\b/.test(t) && p >= 600000 && p <= 1549999) {
      return "Notebook Gamer RTX < $1.55M";
    }
    const esNuevaGen = /\b(?:i[357][\s\-]?1[34]\d{2,3}[a-z]*|1[34](?:va|th)\s*gen|core\s*(?:ultra\s*)?[357]\s*(?:1\d{2}|2\d{2})[a-z]*|core\s+ultra\s*[57]|ryzen\s*(?:ai\s*)?[357][\s\-]?(?:7\d{3}|8\d{3}|9\d{3}|3\d{2})[a-z]*|r[357][\s\-]?(?:7\d{3}|8\d{3}|9\d{3})[a-z]*)\b/.test(t);
    if (esNuevaGen) {
      if (/\b(i7|r7|ryzen\s*(?:ai\s*)?7|ultra\s*7|core\s*7)\b/.test(t) && p >= 550000 && p <= 1350000) return "Notebook i7/R7 nueva gen <= $1.35M";
      if (/\b(i5|r5|ryzen\s*(?:ai\s*)?5|ultra\s*5|core\s*5)\b/.test(t) && p >= 400000 && p <= 1000000) return "Notebook i5/R5 nueva gen <= $1M";
      if (/\b(i3|r3|ryzen\s*(?:ai\s*)?3|ultra\s*3|core\s*3)\b/.test(t) && p >= 300000 && p <= 750000) return "Notebook i3/R3 nueva gen <= $750k";
    }
    const esCpuVieja = /\b(?:ryzen\s*[357][\s\-]?[234]\d{3}[a-z]*|r[357][\s\-]?[234]\d{3}[a-z]*|i[357][\s\-]?(?:[6789]\d{3}|10\d{3}|11\d{3})[a-z]*)\b/.test(t);
    if (!esCpuVieja) {
      if (/\b(i7|ryzen\s*7|ultra\s*7)\b/.test(t) && p >= 500000 && p <= 1200000) return "Notebook i7/R7 <= $1.2M";
      if (/\b(i5|ryzen\s*5|ultra\s*5)\b/.test(t) && p >= 350000 && p <= 900000) return "Notebook i5/R5 <= $900k";
      if (/\b(i3|ryzen\s*3)\b/.test(t) && p >= 250000 && p <= 650000) return "Notebook i3/R3 <= $650k";
    } else {
      if (/\b(i7|ryzen\s*7)\b/.test(t) && p >= 350000 && p <= 780000) return "Notebook i7/R7 gen anterior <= $780k";
      if (/\b(i5|ryzen\s*5)\b/.test(t) && p >= 250000 && p <= 620000) return "Notebook i5/R5 gen anterior <= $620k";
      if (/\b(i3|ryzen\s*3)\b/.test(t) && p >= 200000 && p <= 480000) return "Notebook i3/R3 gen anterior <= $480k";
    }
    if (p >= 150000 && p <= 300000) return "Notebook básica <= $300k";
  }
  if (/\b(pendrive|pen\s*drive|memoria\s+usb)\b/.test(t) &&
      !/\b(funda|estuche|adaptador|cable|hub|lector|micro\s*sd|sdhc|sdxc|tarjeta|disco|ssd|nvme|duplicador)\b/.test(t)) {
    if (/\b256\s*gb\b/.test(t) && p >= 5000 && p <= 39999) return "Pendrive 256GB < $40k";
    if (/\b128\s*gb\b/.test(t) && p >= 3000 && p <= 24999) return "Pendrive 128GB < $25k";
    if (/\b64\s*gb\b/.test(t) && p >= 2000 && p <= 12999) return "Pendrive 64GB < $13k";
  }
  if (/\b(celular|smartphone|iphone|galaxy\s*[saz]\d+|moto\s*[ge]\d+|moto\s+edge|motorola\s+edge|razr\s*\d+|redmi|poco|xiaomi|camon|tecno|infinix|nubia|zte|honor|realme|oppo|tcl|pixel\s*\d+)\b/.test(t) &&
      !CELU_VIEJO_RE.test(t) &&
      !/\b(funda|vidrio|templado|cable|cargador|repuesto|modulo|bateria|auricular|film|protector|soporte|malla|correa|carcasa|display|tablet|ipad|moto\s*care|seguro|garantia\s+extendida|proteccion\s+contra\s+accidente|plan\s+de\s+proteccion|care\s*\+)\b/.test(t)) {
    if ((/\bgalaxy\s*s2[56]\s*ultra\b/.test(t) || /\biphone\s*1[67]\s*pro(?:\s*max)?\b/.test(t) || /\bgalaxy\s*z\s*fold\b/.test(t)) && p >= 750000 && p <= 1549999) {
      return "Celular Ultra/Fold < $1.55M";
    }
    const tSinVirt = t
      .replace(/(?:expandible|virtual|fusion|extendida|dinamica|ram\s*plus|ram\s*boost)\s*(?:de|a|hasta)?\s*\d{1,2}\s*gb/g, " ")
      .replace(/\bhasta\s+\d{1,2}\s*gb(?:\s+de\s+ram)?\b/g, " ");
    const es4gbFisica = /\b4\s*(?:gb)?\s*[/+]\s*(?:64|128|256)\s*(?:gb)?\b|\b(?:64|128|256)\s*(?:gb)?\s*[/+]\s*4\s*(?:gb)?\b|\b4\s*(?:gb)?\s*\+\s*(?:2|4|6|8|12)\s*gb\b|\b4\s*gb\s+(?:de\s+)?ram\b|\bram\s*(?:de\s*)?4\s*gb\b|\b4\s*gb\s+(?:128|256)\s*gb\b|\b(?:128|256)\s*gb\s+4\s*gb\b/.test(t);
    if (es4gbFisica) {
      if ((/\b256\s*gb\b|\b256\s*[+/]/.test(t)) && p >= 110000 && p <= 230000) {
        return "4GB física / 256GB <= $230k";
      }
      // Bloquea 4GB física cara (ej. (256+4GB) > $230k)
    } else {
      const esGamaAlta = (
        (/\biphone\s*(?:14|15|16|17)\b/.test(t) && !/\b(?:se|11|12|13)\b/.test(t)) ||
        (/\bgalaxy\s*s2[3-6]\b/.test(t) && !/\bfe\b/.test(t)) ||
        /\bgalaxy\s*z\s*(?:flip|fold)\b/.test(t) ||
        /\b(?:edge\s*50\s*ultra|razr\s*(?:50|60))\b/.test(t) ||
        (/\bxiaomi\s*(?:14|15)\b/.test(t) && !/\b(?:redmi|lite)\b/.test(t)) ||
        (/\bpixel\s*(?:8|9|10)\b/.test(t) && !/\bpixel\s*(?:8|9|10)a\b/.test(t))
      );
      if (esGamaAlta && p >= 550000 && p <= 1200000) {
        return "Celular Gama Alta <= $1.2M";
      }
      const tiene12_256 = (
        /\b(?:12|16)\s*(?:gb)?\s*[/+]\s*(?:256|512)\b|\b(?:256|512)\s*(?:gb)?\s*[+/]\s*(?:12|16)\s*gb\b/.test(tSinVirt) ||
        (/\b(?:12|16)\s*gb\b/.test(tSinVirt) && /\b(?:256|512)\s*gb\b/.test(tSinVirt))
      );
      if (/\bedge\s*50\s*fusion\b/.test(t)) {
        if (p >= 350000 && p <= 549999) return "Moto Edge 50 Fusion < $550k";
        return null;
      }
      const esMediaAlta = (
        /\bgalaxy\s*a5[56]\b/.test(t) ||
        /\bgalaxy\s*s2[3-5]\s*fe\b/.test(t) ||
        /\bedge\s*(?:50|60)\s*(?:pro|fusion|neo)\b/.test(t) ||
        /\bpoco\s*(?:x6\s*pro|x7\s*pro|f6|f7)\b/.test(t) ||
        /\bredmi\s*note\s*(?:13\s*pro\+|14\s*pro(?:\+)?)\b/.test(t) ||
        /\bxiaomi\s*(?:13|14)t\b/.test(t) ||
        /\bhonor\s*200\b/.test(t) ||
        /\bnothing\s*phone\b/.test(t) ||
        /\bpixel\s*[78]a\b/.test(t) ||
        (tiene12_256 && t.includes("5g") && /\b(?:amoled|oled|poled|snapdragon|dimensity)\b/.test(t))
      );
      if (esMediaAlta && p >= 350000 && p <= 600000) {
        return "Celular Gama Media-Alta <= $600k";
      }
      if (t.includes("camon 30s pro")) {
        if (p >= 150000 && p <= 349999) return "Tecno Camon 30S Pro < $350k";
      }
      if (/\btcl\s*605\b/.test(t)) {
        if (p >= 150000 && p <= 319999) return "TCL 605 8/256 < $320k";
        return null;
      }
      const tiene8_256 = (
        /\b(?:8|12|16)\s*(?:gb)?\s*[/+]\s*(?:256|512)\b|\b(?:256|512)\s*(?:gb)?\s*[+/]\s*(?:8|12|16)\s*gb\b/.test(tSinVirt) ||
        (/\b(?:8|12|16)\s*gb\b/.test(tSinVirt) && /\b(?:256|512)\s*gb\b/.test(tSinVirt))
      );
      const tiene120hz = /\b(?:120|144)\s*hz\b/.test(t);
      if (tiene8_256 && tiene120hz && p >= 150000 && p <= 420000) {
        return "8GB/256GB + 120Hz <= $420k";
      }
      if (tiene8_256 && p >= 150000 && p <= 380000) {
        return "8GB/256GB <= $380k";
      }
    }
  }
  if (/\b(tablet|ipad)\b/.test(t) &&
      !/\b(funda|vidrio|templado|cable|teclado|lapiz|soporte|usad[oa]|reacondicionad[oa]|refurbished|exhibicion|seminuev[oa])\b/.test(t)) {
    const es4gbTab = /\b4\s*gb\b|\b4\s*\/\s*(?:64|128|256)\b/.test(t);
    if (/\blenovo\b/.test(t) && /\bidea\s*tab\b/.test(t) && /\b11(?:pulg|\b)/.test(t)) {
      if (!es4gbTab && p >= 200000 && p <= 519999) return "Lenovo Idea Tab 11 < $520k";
      return null;
    }
    const esTabAlta = (
      /\b(?:galaxy\s+tab\s+s(?:9|10)|ipad\s+(?:air|pro|10|11)|xiaomi\s+pad\s*[67]|lenovo\s+tab\s+p1[12])\b/.test(t) ||
      (/\b(?:galaxy\s+tab\s+a9\+|lenovo\s+tab\s+m11)\b/.test(t) && /\b(?:8|12)\s*gb\b/.test(t))
    );
    if (esTabAlta && !es4gbTab && p >= 220000 && p <= 649999) return "Tablet Gama Media-Alta/Alta < $650k";
    if (t.includes("120hz") && p >= 150000 && p <= 450000) return "Tablet 120Hz <= $450k";
    if (t.includes("90hz") && p >= 100000 && p <= 300000) return "Tablet 90Hz <= $300k";
  }
  if (!/\b(joystick|control|dualsense|juego|juegos|funda|estuche|soporte|dock|cargador|joy[\-\s]?con|skin|grip)\b/.test(t)) {
    if (/\bnintendo\s+switch\s*2\b/.test(t) && p >= 350000 && p <= 780000) return "Nintendo Switch 2 <= $780k";
    if (/\bswitch\s+oled\b/.test(t) && p >= 200000 && p <= 480000) return "Nintendo Switch OLED <= $480k";
    if (/\b(steam\s+deck|rog\s+ally|legion\s+go)\b/.test(t) && p >= 400000 && p <= 950000) return "Handheld PC Gamer <= $950k";
    if (/\bconsola\b/.test(t)) {
      if (/\b(ps5|playstation\s*5)\b/.test(t) && p >= 500000 && p <= 1499999) return "Consola PS5 < $1.5M";
      if (t.includes("xbox series x") && p >= 450000 && p <= 1500000) return "Xbox Series X <= $1.5M";
      if (t.includes("xbox series s") && p >= 250000 && p <= 850000) return "Xbox Series S <= $850k";
    }
  }

  // 9. Hardware PC (HardGamers / Compra Gamer)
  const tg = t.replace(/\b(\d{4})(ti|xt|xtx|super|gre)\b/g, "$1 $2");
  const IMP_WIFI_RE = /\b(wifi|wi[\-\s]?fi|inalambric[oa]|l325\d|l326\d|l426\d|l529\d|l559\d|smart\s+tank\s+(?:58\d|67\d|72\d|75\d)|deskjet\s+(?:277\d|287\d|377\d|417\d|427\d)|pixma\s+g3\d{3}|dcp[\-\s]?t42\d|dcp[\-\s]?t52\d|dcp[\-\s]?t72\d)\b/;
  const hwChecks = [
    [() => tg.includes("nvme") && tg.includes("2tb"), 420000, "NVMe 2TB <= $420k"],
    [() => tg.includes("nvme") && tg.includes("1tb"), 250000, "NVMe 1TB <= $250k"],
    [() => tg.includes("ssd") && (tg.includes("120gb") || tg.includes("128gb")) && !tg.includes("externo"), 32000, "SSD 120-128GB <= $32k"],
    [() => tg.includes("ssd") && tg.includes("1tb") && !tg.includes("nvme") && !tg.includes("externo"), 190000, "SSD 1TB <= $190k"],
    [() => /so-?\s?dimm/.test(tg) && tg.includes("ddr4") && tg.includes("8gb"), 85000, "SO-DIMM DDR4 8GB <= $85k"],
    [() => tg.includes("ddr5") && tg.includes("16gb") && !/so-?\s?dimm/.test(tg), 400000, "RAM DDR5 16GB <= $400k"],
    [() => tg.includes("ddr4") && tg.includes("16gb") && !/so-?\s?dimm/.test(tg), 200000, "RAM DDR4 16GB <= $200k"],
    [() => tg.includes("mother") && tg.includes("b550"), 120000, "Mother B550 <= $120k"],
    [() => tg.includes("mother") && tg.includes("b650"), 129999, "Mother B650 <= $130k"],
    [() => tg.includes("mother") && tg.includes("b760"), 141999, "Mother B760 < $142k"],
    [() => tg.includes("mother") && tg.includes("x670"), 325000, "Mother X670 <= $325k"],
    [() => tg.includes("mother") && tg.includes("x870"), 382000, "Mother X870 <= $382k"],
    [() => tg.includes("mother") && tg.includes("b860"), 159999, "Mother B860 <= $160k"],
    [() => tg.includes("rx 7600") && !/\bxt\b/.test(tg), 600000, "RX 7600 <= $600k"],
    [() => tg.includes("rx 9060") && /\bxt\b/.test(tg), 899999, "RX 9060 XT < $900k"],
    [() => tg.includes("rx 9070") && /\bgre\b/.test(tg), 1199999, "RX 9070 GRE < $1.2M"],
    [() => tg.includes("rx 9070") && /\bxt\b/.test(tg), 1500000, "RX 9070 XT <= $1.5M"],
    [() => tg.includes("rtx 4060") && !/\bti\b/.test(tg), 900000, "RTX 4060 <= $900k"],
    [() => tg.includes("rtx 5060") && !/\bti\b/.test(tg), 910000, "RTX 5060 <= $910k"],
    [() => tg.includes("rtx 5060") && /\bti\b/.test(tg) && tg.includes("16gb"), 1400000, "RTX 5060 Ti 16GB <= $1.4M"],
    [() => tg.includes("rtx 5060") && /\bti\b/.test(tg) && !tg.includes("16gb"), 1000000, "RTX 5060 Ti 8GB <= $1M"],
    [() => tg.includes("rtx 5070") && /\bti\b/.test(tg), 2200000, "RTX 5070 Ti <= $2.2M"],
    [() => tg.includes("teclado") && /\b(logitech|razer|corsair|hyperx|steelseries|asus\s+rog|rog|wooting|keychron)\b/.test(tg) && (/\b(magnetico|hall\s*effect|magnetic|analog)\b/.test(tg) || /\bhe\d*\b/.test(tg)), 95000, "Teclado Magnético Marca Top <= $95k"],
    [() => tg.includes("teclado") && (/\b(magnetico|hall\s*effect|magnetic)\b/.test(tg) || /\bhe\d*\b/.test(tg)), 45000, "Teclado HE <= $45k"],
    [() => tg.includes("teclado") && /\b(logitech|razer|corsair|hyperx|steelseries|asus\s+rog|rog|keychron)\b/.test(tg) && /\b(mecanico|mechanical)\b/.test(tg) && !/\b(magnetico|hall)\b/.test(tg), 55000, "Teclado Mecánico Marca Top <= $55k"],
    [() => tg.includes("teclado") && /\b(mecanico|mechanical)\b/.test(tg) && !/\b(magnetico|hall)\b/.test(tg), 26000, "Teclado mecánico <= $26k"],
    [() => tg.includes("mouse") && !/\b(pad|mousepad|skate|grip|cable|receiver|dongle|combo|m170|m185|m220|m280|m90|g203|g102|essential|harpoon|katar|pulsefire\s+core|rival\s+3|basilisk\s*x)\b/.test(tg) && /\b(superlight|g\s*pro|hero\s*25k|hero\s*2|g502\s*x|g502\s*hero|focus\s*pro|focus\+|viper\s*v[23]|viper\s+ultimate|deathadder\s*v3|basilisk\s*v3|paw\s*3395|3395|3950|3955|pulsar|lamzu|zowie|endgame\s+gear|op1|xm2|finalmouse)\b/.test(tg), 75000, "Mouse Gamer Marca Top <= $75k"],
    [() => tg.includes("mouse") && tg.includes("3955"), 89999, "Mouse 3955 <= $90k"],
    [() => tg.includes("mouse") && tg.includes("3950"), 69999, "Mouse 3950 <= $70k"],
    [() => tg.includes("mouse") && tg.includes("3395se"), 35000, "Mouse 3395SE <= $35k"],
    [() => tg.includes("mouse") && tg.includes("3395") && !tg.includes("3395se"), 50000, "Mouse 3395 <= $50k"],
    [() => /\bsilla\b/.test(tg) && /\b(gamer|gaming|ergonomica)\b/.test(tg) && !/\b(ruedas?|piston|base|estrella|apoyabrazos|almohadon|cojin|funda|alfombra|repuesto|escritorio|mesa|infantil|kids|nino)\b/.test(tg) && /\b(corsair|razer|dxracer|akracing|secretlab|cougar|vertagear|noblechairs|asus\s+rog|msi|cooler\s+master|thermaltake|thunderx3|aerocool|redragon|herman\s+miller|logitech)\b/.test(tg) && p >= 90000, 299999, "Silla Gamer Marca Top < $300k"],
    [() => /\b(auricular(?:es)?|headset|audifonos?)\b/.test(tg) && !/\b(soporte|stand|almohadillas?|earpads?|cable|adaptador|splitter|funda|estuche|dongle|receptor|repuesto|vincha\s+de\s+repuesto|h110|h111|h151|h340|h390|h540|h570|h600|h800|zone\s*(?:vibe|300|learn|wired)|diadema|call\s*center|oficina|escolar|manos\s*libres|vincha\s+usb\s+oficina)\b/.test(tg) && /\b(hyperx|logitech|razer|steelseries|corsair|astro|sennheiser|epos|audio[\-\s]?technica|beyerdynamic|asus\s+rog|sony\s+inzone|jbl\s+quantum|turtle\s+beach)\b/.test(tg) && /\b(wireless|inalambric[oa]|bluetooth|lightspeed|slipstream|2\.4\s*ghz)\b/.test(tg) && p >= 25000, 85000, "Auricular Gamer Top Wireless <= $85k"],
    [() => /\b(auricular(?:es)?|headset|audifonos?)\b/.test(tg) && !/\b(soporte|stand|almohadillas?|earpads?|cable|adaptador|splitter|funda|estuche|dongle|receptor|repuesto|vincha\s+de\s+repuesto|h110|h111|h151|h340|h390|h540|h570|h600|h800|zone\s*(?:vibe|300|learn|wired)|diadema|call\s*center|oficina|escolar|manos\s*libres|vincha\s+usb\s+oficina)\b/.test(tg) && /\b(hyperx|logitech|razer|steelseries|corsair|astro|sennheiser|epos|audio[\-\s]?technica|beyerdynamic|asus\s+rog|sony\s+inzone|jbl\s+quantum|turtle\s+beach)\b/.test(tg) && !/\b(wireless|inalambric[oa]|bluetooth|lightspeed|slipstream|2\.4\s*ghz)\b/.test(tg) && p >= 18000, 55000, "Auricular Gamer Top <= $55k"],
    [() => /\b(auricular(?:es)?|headset|audifonos?)\b/.test(tg) && !/\b(soporte|stand|almohadillas?|earpads?|cable|adaptador|splitter|funda|estuche|dongle|receptor|repuesto|vincha\s+de\s+repuesto|h110|h111|h151|h340|h390|h540|h570|h600|h800|zone\s*(?:vibe|300|learn|wired)|diadema|call\s*center|oficina|escolar|manos\s*libres|vincha\s+usb\s+oficina)\b/.test(tg) && /\b(redragon|fantech|havit|mchose|vgn|atk|vsg|cougar|cooler\s+master|fifine|kz|moondrop|truthear)\b/.test(tg) && /\b(wireless|inalambric[oa]|2\.4\s*ghz|7\.1|anc|cancelacion|usb|50\s*mm|53\s*mm|hi[\-\s]?res|iem)\b/.test(tg) && p >= 10000, 25000, "Auricular Gamer Buenas Specs <= $25k"],
    [() => /\b(watercool|water\s+cool|refrigeracion\s+liquida)\b/.test(tg), 70500, "Watercooler <= $70.5k"],
    [() => tg.includes("fuente") && (tg.includes("80 plus") || tg.includes("80+")) && tg.includes("gold"), 90000, "Fuente 80+ Gold <= $90k"],
    [() => tg.includes("fuente") && tg.includes("full modular") && !tg.includes("semi") && !tg.includes("gabinete"), 101500, "Fuente Full Modular <= $101.5k"],
    [() => tg.includes("fuente") && (tg.includes("80 plus") || tg.includes("80+")) && tg.includes("silver"), 62000, "Fuente 80+ Silver <= $62k"],
    [() => tg.includes("fuente") && (tg.includes("80 plus") || tg.includes("80+")) && tg.includes("bronze"), 59000, "Fuente 80+ Bronze <= $59k"],
    [() => tg.includes("fuente") && (tg.includes("80 plus") || tg.includes("80+")) && tg.includes("white"), 49999, "Fuente 80+ White < $50k"],
    [() => tg.includes("router") && tg.includes("ax3000"), 55000, "Router AX3000 <= $55k"],
    [() => tg.includes("router") && (tg.includes("ax1500") || tg.includes("ax1800")), 38000, "Router AX1500/1800 <= $38k"],
    // Relojes de marca (sin líneas básicas baratas tipo F91/A158/A168/MQ24/W59/MTP-V00x)
    [() => /\breloj\b/.test(tg) && !/\b(smartwatch|inteligente|de\s+pared|despertador|de\s+mesa|malla|correa|estuche|caja|pila|bateria|vidrio|protector|repuesto|infantil|kids|nino)\b/.test(tg) && !/\b(f[\-\s]?91|f[\-\s]?105|f[\-\s]?201|mq[\-\s]?24|mw[\-\s]?240|mw[\-\s]?59|w[\-\s]?59|w[\-\s]?217|w[\-\s]?218|w[\-\s]?800|ae[\-\s]?1000|ae[\-\s]?1200|mrw[\-\s]?200|la[\-\s]?20|la[\-\s]?670|lq[\-\s]?139|a158|a159|a168|ca[\-\s]?53|mtp[\-\s]?v00[1-6]|ltp[\-\s]?v00[1-6])\b/.test(tg) && /\b(seiko|citizen|orient|tissot|bulova|hamilton|victorinox)\b/.test(tg) && p >= 45000, 180000, "Reloj Marca Top <= $180k"],
    [() => /\breloj\b/.test(tg) && !/\b(smartwatch|inteligente|de\s+pared|despertador|de\s+mesa|malla|correa|estuche|caja|pila|bateria|vidrio|protector|repuesto|infantil|kids|nino)\b/.test(tg) && !/\b(f[\-\s]?91|f[\-\s]?105|f[\-\s]?201|mq[\-\s]?24|mw[\-\s]?240|mw[\-\s]?59|w[\-\s]?59|w[\-\s]?217|w[\-\s]?218|w[\-\s]?800|ae[\-\s]?1000|ae[\-\s]?1200|mrw[\-\s]?200|la[\-\s]?20|la[\-\s]?670|lq[\-\s]?139|a158|a159|a168|ca[\-\s]?53|mtp[\-\s]?v00[1-6]|ltp[\-\s]?v00[1-6])\b/.test(tg) && /\b(g[\-\s]?shock|edifice)\b/.test(tg) && p >= 45000, 125000, "Reloj Casio G-Shock/Edifice <= $125k"],
    [() => /\breloj\b/.test(tg) && !/\b(smartwatch|inteligente|de\s+pared|despertador|de\s+mesa|malla|correa|estuche|caja|pila|bateria|vidrio|protector|repuesto|infantil|kids|nino)\b/.test(tg) && !/\b(f[\-\s]?91|f[\-\s]?105|f[\-\s]?201|mq[\-\s]?24|mw[\-\s]?240|mw[\-\s]?59|w[\-\s]?59|w[\-\s]?217|w[\-\s]?218|w[\-\s]?800|ae[\-\s]?1000|ae[\-\s]?1200|mrw[\-\s]?200|la[\-\s]?20|la[\-\s]?670|lq[\-\s]?139|a158|a159|a168|ca[\-\s]?53|mtp[\-\s]?v00[1-6]|ltp[\-\s]?v00[1-6])\b/.test(tg) && /\bcasio\b/.test(tg) && /\b(duro|marlin|mdv[\-\s]?10[67]|mtp[\-\s]?1302)\b/.test(tg) && p >= 35000, 68000, "Reloj Casio Duro/MTP-1302 <= $68k"],
    [() => /\breloj\b/.test(tg) && !/\b(smartwatch|inteligente|de\s+pared|despertador|de\s+mesa|malla|correa|estuche|caja|pila|bateria|vidrio|protector|repuesto|infantil|kids|nino)\b/.test(tg) && !/\b(f[\-\s]?91|f[\-\s]?105|f[\-\s]?201|mq[\-\s]?24|mw[\-\s]?240|mw[\-\s]?59|w[\-\s]?59|w[\-\s]?217|w[\-\s]?218|w[\-\s]?800|ae[\-\s]?1000|ae[\-\s]?1200|mrw[\-\s]?200|la[\-\s]?20|la[\-\s]?670|lq[\-\s]?139|a158|a159|a168|ca[\-\s]?53|mtp[\-\s]?v00[1-6]|ltp[\-\s]?v00[1-6])\b/.test(tg) && /\b(timex|swatch|fossil|tommy\s+hilfiger|festina|skagen|diesel|lacoste)\b/.test(tg) && p >= 30000, 75000, "Reloj Marca <= $75k"],
    // Smartwatches (sin smartbands / modelos viejos / gamas de entrada)
    [() => SW_RE.test(tg) && !SW_BAD_RE.test(tg) && /\b(apple\s+watch\s*(?:series\s*(?:8|9|10)|s(?:8|9|10)\b|ultra|se\s*2)|galaxy\s+watch\s*(?:6|7|ultra|fe)|garmin|huawei\s+watch\s+gt\s*[45]|polar\s+(?:ignite|vantage|pacer|grit\s*x|unite|m430|loop))\b/.test(tg) && p >= 75000, 235000, "Smartwatch Marca Top <= $235k"],
    [() => SW_RE.test(tg) && !SW_BAD_RE.test(tg) && /\b(amazfit\s+(?:gtr\s*[34]|gts\s*[34]|balance|active|cheetah|t[\-\s]?rex|bip\s*5)|xiaomi\s+watch\s*(?:s[134]|2\b|2\s*pro)|redmi\s+watch\s*[45]\b|huawei\s+watch\s+fit\s*[23]|fitbit\s+(?:versa\s*[34]|sense))\b/.test(tg) && p >= 38000, 95000, "Smartwatch Buenas Specs <= $95k"],
    // Auriculares inalámbricos TWS/BT de marca
    [() => /\b(auricular(?:es)?|earbuds?|airpods|galaxy\s+buds|buds\s*\d|freebuds|wf[\-\s]?1000|wh[\-\s]?1000|wh[\-\s]?ch|tune\s+\d|live\s+\d|tour\s+pro|soundcore)\b/.test(tg) && /\b(wireless|inalambric[oa]|bluetooth|tws|airpods|galaxy\s+buds|freebuds|buds\s*\d|wf[\-\s]?1000|wh[\-\s]?1000)\b/.test(tg) && !/\b(funda|estuche\s+para|carcasa|almohadilla|gomita|punta|cable|cargador|repuesto|soporte|stand|solo\s+estuche|caja\s+de\s+carga|philips|tat\d+|tah\d+|tune\s*5[012]0|wh[\-\s]?ch5[12]0|redmi\s+buds\s*(?:play|essential|active|4\s+lite|6\s+play))\b/.test(tg) && /\b(airpods\s+pro|airpods\s+[34]|wh[\-\s]?1000xm\d?|wf[\-\s]?1000xm\d?|bose\s+quietcomfort|galaxy\s+buds\s*(?:2\s+pro|3\s+pro|3\b)|sennheiser\s+momentum|beats\s+studio|jbl\s+tour|marshall)\b/.test(tg) && p >= 40000, 160000, "Auriculares Inalámbricos Premium <= $160k"],
    [() => /\b(auricular(?:es)?|earbuds?|airpods|galaxy\s+buds|buds\s*\d|freebuds|wf[\-\s]?1000|wh[\-\s]?1000|wh[\-\s]?ch|tune\s+\d|live\s+\d|tour\s+pro|soundcore)\b/.test(tg) && /\b(wireless|inalambric[oa]|bluetooth|tws|airpods|galaxy\s+buds|freebuds|buds\s*\d|wf[\-\s]?1000|wh[\-\s]?1000)\b/.test(tg) && !/\b(funda|estuche\s+para|carcasa|almohadilla|gomita|punta|cable|cargador|repuesto|soporte|stand|solo\s+estuche|caja\s+de\s+carga|philips|tat\d+|tah\d+|tune\s*5[012]0|wh[\-\s]?ch5[12]0|redmi\s+buds\s*(?:play|essential|active|4\s+lite|6\s+play))\b/.test(tg) && /\b(sony|jbl|samsung|galaxy\s+buds|anker|soundcore|sennheiser|bose|beats|apple|airpods|marshall|nothing\s+ear|huawei\s+freebuds|xiaomi\s+buds|redmi\s+buds|edifier)\b/.test(tg) && p >= 15000, 45000, "Auriculares Inalámbricos Marca <= $45k"],
    // Bicicletas (cuadro carbono en ML hasta $2.5M, R29 hidráulica <= $350k, R29 <= $200k)
    [() => /\b(bicicleta|bici)\b/.test(tg) && !/\b(casco|inflador|pedal|pedales|asiento|cubierta|camara|cadena|luz|luces|candado|porta|soporte|guante|funda|canasto|guardabarro|rueditas|bolso|mochila|caramanola|horquilla|stem|manubrio|repuesto|infantil|kids|nino)\b/.test(tg) && /(?:\b(?:r29|r\.?\s*29|rodado\s*29|rod\.?\s*29|29pulg|29er|mtb\s*29)\b|\b29\s*"|\b(?:mtb|mountain\s*bike)\b[\s\S]*\b29\b|\b29\b[\s\S]*\b(?:mtb|mountain\s*bike)\b)/.test(tg) && !/\b(bmx|freestyle|plegable|php|mbc066)\b/.test(tg) && /\b(cuadro\s+(?:de\s+)?carbono|fibra\s+de\s+carbono|carbono|carbon)\b/.test(tg) && p >= 350000, 2500000, "Bici Cuadro Carbono <= $2.5M"],
    [() => /\b(bicicleta|bici)\b/.test(tg) && /\b(ruta|gravel)\b/.test(tg) && !/(?:\b(?:r2[046]|rodado\s*2[046]|bmx|kids|infantil)\b)/.test(tg) && !/\b(casco|inflador|horquilla|rueda|cuadro\s+solo|repuesto|asiento|cubierta|bmx|freestyle|plegable|php|mbc066)\b/.test(tg) && /\b(cuadro\s+(?:de\s+)?carbono|fibra\s+de\s+carbono|carbono|carbon)\b/.test(tg) && p >= 350000, 1500000, "Bici Ruta/Gravel Carbono <= $1.5M"],
    [() => /\b(bicicleta|bici)\b/.test(tg) && !/\b(casco|inflador|pedal|pedales|asiento|cubierta|camara|cadena|luz|luces|candado|porta|soporte|guante|funda|canasto|guardabarro|rueditas|bolso|mochila|caramanola|horquilla|stem|manubrio|repuesto|infantil|kids|nino)\b/.test(tg) && /(?:\b(?:r29|r\.?\s*29|rodado\s*29|rod\.?\s*29|29pulg|29er|mtb\s*29)\b|\b29\s*")/.test(tg) && !/\b(bmx|freestyle|plegable)\b/.test(tg) && /\bhidraulic[oa]s?\b/.test(tg) && p >= 80000, 350000, "Bici R29 Hidráulica <= $350k"],
    [() => /\b(bicicleta|bici)\b/.test(tg) && !/\b(casco|inflador|pedal|pedales|asiento|cubierta|camara|cadena|luz|luces|candado|porta|soporte|guante|funda|canasto|guardabarro|rueditas|bolso|mochila|caramanola|horquilla|stem|manubrio|repuesto|infantil|kids|nino)\b/.test(tg) && /(?:\b(?:r29|r\.?\s*29|rodado\s*29|rod\.?\s*29|29pulg|29er|mtb\s*29)\b|\b29\s*")/.test(tg) && !/\b(bmx|freestyle|plegable)\b/.test(tg) && p >= 60000, 200000, "Bici R29 <= $200k"],
    // Impresoras WiFi color
    [() => /\b(impresora|multifuncion(?:al)?)\b/.test(tg) && IMP_WIFI_RE.test(tg) && !IMP_BAD_RE.test(tg) && /\b(sistema\s+continuo|ecotank|ink\s*tank|smart\s*tank|megatank|pixma\s+g[234567]\d{2,3}|epson\s+l[34568]\d{2,3}|brother\s+dcp[\-\s]?t\d{3,4}|hp\s+(?:smart\s+tank|gt\d{3,4}))\b/.test(tg) && p >= 70000, 279999, "Impresora Sistema Continuo WiFi Color < $280k"],
    [() => /\b(impresora|multifuncion(?:al)?)\b/.test(tg) && IMP_WIFI_RE.test(tg) && !IMP_BAD_RE.test(tg) && /\b(multifuncion(?:al)?|3\s*en\s*1|all[\-\s]?in[\-\s]?one|escanea|copia|deskjet\s+(?:ink\s+advantage|27\d\d|28\d\d|41\d\d|42\d\d)|pixma\s+(?:mg|ts|tr)\d+|epson\s+xp[\-\s]?\d+)\b/.test(tg) && p >= 45000, 199999, "Impresora Multifuncional WiFi Color < $200k"],
    // Gabinetes gamer marca top
    [() => /\bgabinete\b/.test(tg) && !GAB_BAD_RE.test(tg) && /\b(corsair|nzxt|lian\s+li|fractal|be\s+quiet|phanteks|hyte|asus\s+(?:rog|tuf|ap201|a21|a31)|msi\s+(?:mag|mpg))\b/.test(tg) && p >= 35000, 84999, "Gabinete Gamer Premium < $85k"],
    [() => /\bgabinete\b/.test(tg) && !GAB_BAD_RE.test(tg) && /\b(cooler\s+master|thermaltake|deepcool|cougar|xpg|antec|silverstone)\b/.test(tg) && p >= 30000, 64999, "Gabinete Gamer Marca Top < $65k"],
    // Neumáticos R13-R18
    [() => neumaticoOk(tg) && neumaticoTop(tg) && p >= NEU_MIN_TOP[neumaticoRod(tg)], NEU_CAP_TOP[neumaticoRod(tg)] || 0, "Neumático Marca Top"],
    [() => neumaticoOk(tg) && !neumaticoTop(tg) && p >= NEU_MIN_STD[neumaticoRod(tg)], NEU_CAP_STD[neumaticoRod(tg)] || 0, "Neumático R13-R18"],
    // Cascos ECE 22.06
    [() => cascoOk(tg) && cascoTipo(tg) === "rebatible" && cascoTop(tg) && p >= 60000, 194999, "Casco Rebatible ECE 22.06 Top < $195k"],
    [() => cascoOk(tg) && cascoTipo(tg) === "rebatible" && !cascoTop(tg) && p >= 45000, 134999, "Casco Rebatible ECE 22.06 < $135k"],
    [() => cascoOk(tg) && cascoTipo(tg) === "cross" && cascoTop(tg) && p >= 55000, 174999, "Casco Cross ECE 22.06 Top < $175k"],
    [() => cascoOk(tg) && cascoTipo(tg) === "cross" && !cascoTop(tg) && p >= 40000, 124999, "Casco Cross ECE 22.06 < $125k"],
    [() => cascoOk(tg) && cascoTipo(tg) === "jet" && cascoTop(tg) && p >= 35000, 109999, "Casco Jet/Retro ECE 22.06 Top < $110k"],
    [() => cascoOk(tg) && cascoTipo(tg) === "jet" && !cascoTop(tg) && p >= 25000, 89999, "Casco Jet/Retro ECE 22.06 < $90k"],
    [() => cascoOk(tg) && cascoTipo(tg) === "integral" && cascoTop(tg) && p >= 50000, 154999, "Casco Integral ECE 22.06 Top < $155k"],
    [() => cascoOk(tg) && cascoTipo(tg) === "integral" && !cascoTop(tg) && p >= 35000, 109999, "Casco Integral ECE 22.06 < $110k"],
    // Parlantes Bluetooth de marca
    [() => PARL_RE.test(tg) && !PARL_BAD_RE.test(tg) && /\b(jbl\s+go\s*[34]|srs[\-\s]?xb100)\b/.test(tg) && p >= 15000, 63000, "Parlante BT JBL Go / Sony XB100 <= $63k"],
    [() => PARL_RE.test(tg) && !PARL_BAD_RE.test(tg) && /\bjbl\s+clip\s*[45]\b/.test(tg) && p >= 20000, 82500, "Parlante BT JBL Clip <= $82.5k"],
    [() => PARL_RE.test(tg) && !PARL_BAD_RE.test(tg) && /\b(jbl\s+flip\s*[67]|ult\s+field\s*1|srs[\-\s]?xe200)\b/.test(tg) && p >= 40000, 172500, "Parlante BT JBL Flip / Sony <= $172.5k"],
    [() => PARL_RE.test(tg) && !PARL_BAD_RE.test(tg) && /\b(jbl\s+charge\s*[56]|marshall\s+(?:emberton|willen)|bose\s+soundlink\s+flex)\b/.test(tg) && p >= 60000, 247500, "Parlante BT Charge/Marshall/Bose <= $247.5k"],
    [() => PARL_RE.test(tg) && !PARL_BAD_RE.test(tg) && /\b(jbl\s+xtreme\s*[34]|marshall\s+(?:acton|stanmore|middleton)|ult\s+field\s*7)\b/.test(tg) && p >= 100000, 420000, "Parlante BT Xtreme/Marshall <= $420k"],
    [() => PARL_RE.test(tg) && !PARL_BAD_RE.test(tg) && /\bjbl\s+(?:boombox\s*3|partybox)\b/.test(tg) && p >= 140000, 675000, "Parlante BT JBL Boombox/Partybox <= $675k"],
    // Herramientas inalámbricas 18V/20V marca top (topes bajos)
    [() => HERR_OK(tg) && /\b(dewalt|makita|bosch|milwaukee|metabo)\b/.test(tg) && p >= 50000, 165000, "Herramienta 18V/20V Marca Top <= $165k"],
    [() => HERR_OK(tg) && /\beinhell\b/.test(tg) && p >= 35000, 95000, "Herramienta 18V Einhell <= $95k"],
  ];
  for (const [pred, tope, label] of hwChecks) {
    if (pred() && p <= tope) return label;
  }

  // 9b. PC Escritorio Ryzen completa
  if (/\bpc\b/.test(t) && /\bryzen\b/.test(t) &&
      !/^\s*(?:gabinete|mother(?:board)?|combo\s+(?:de\s+)?actualizacion|kit\s+(?:de\s+)?actualizacion|kit\s+upgrade|combo\s+upgrade|procesador|cpu|micro|fuente|cooler|cable|sticker|memoria|ram)\b/.test(t) &&
      !/\b(kit\s+(?:de\s+)?actualizacion|combo\s+(?:de\s+)?actualizacion|kit\s+upgrade|combo\s+upgrade|kit\s+mother|combo\s+mother|sin\s+gabinete|sin\s+fuente|sin\s+disco|sin\s+almacenamiento|solo\s+gabinete|solo\s+mother|usad[oa]|reacondicionad[oa])\b/.test(t) &&
      p >= 120000 && p <= 400000) {
    return "PC Escritorio Ryzen <= $400k";
  }

  // 10. Deportes / Calzado / Pádel & Tenis (reglas tiendas_resto.py; Kids solo si >80% OFF)
  if (KIDS_RE.test(item.titulo)) {
    if (desc > 80) return `Kids -${desc}%`;
  } else {
    // Paletas de pádel y raquetas de tenis adulto (solo líneas Pro Carbono / Grafito)
    const excluirPR = /\b(funda|grip|overgrip|cubregrip|pelota|tubo|bolso|paletero|mochila|cuerda|antivibrador|protector|munequera|junior|jr|juvenil|nino|nina|kids|infantil|19"|21"|23"|25"|26")\b/.test(t);
    if (!excluirPR) {
      const marcasPadelTop = /\b(babolat|bullpadel|head|adidas|nox|siux|wilson|dunlop|drop\s*shot|royal\s*padel|varlion|starvie|kuikma|oda|steel\s*custom|sane)\b/.test(t);
      const paletaIniFibra = /\b(fibra\s+de\s+vidrio|glass\s*fiber|iniciacion|principiante|drive|match|indiga|contact|storm|reflex|x-one|optix|flash|pr190|pr500)\b/.test(t);
      const paletaCarbonoPro = /\b(carbono|carbon|3k|6k|12k|15k|18k|24k|adipower|metalbone|vertex|hack|neuron|technical\s*viper|air\s*viper|counter\s*viper|at10|ml10|delta\s*pro|speed\s*pro|extreme\s*pro|bela\s*pro)\b/.test(t);
      const marcasTenisTop = /\b(babolat|wilson|head|yonex|tecnifibre|dunlop|prince)\b/.test(t);
      const raquetaRecAlum = /\b(aluminio|aluminium|recreativa|iniciacion|principiante|advantage|tour\s*slam|federer|precision(?:\s*xl)?|power\s*xl|minions|roland\s*garros\s*(?:elite|triumph|equipe)|evoke|falcon|eagle|nadal|mx\s*(?:attitude|cyber|spark)|ti\.?\s*(?:s6|conquest|reward|instinct)|ig\s*challenge|tristorm)\b/.test(t);
      const raquetaProGrafito = /\b(blade(?:\s*(?:98|100|104|v[789]|pro|team|feel))?|clash(?:\s*(?:98|100|108|v[123]|pro))?|pro\s*staff(?!\s*precision)|ultra\s*(?:100|108|v[345]|pro|tour)|shift\s*99|burn\s*100|pure\s*(?:aero|drive|strike)|evo\s*(?:aero|drive)|speed\s*(?:mp|pro|team|pwr)|radical\s*(?:mp|pro|team)|extreme\s*(?:mp|pro|team|tour)|boom\s*(?:mp|pro|team)|prestige|gravity(?:\s*(?:mp|pro|team|tour))?|ezone|vcore|percept|tfight|t-fight|tf40|100%\s*grafito|full\s*graphite)\b/.test(t);
      if (/\b(paleta|pala)\b/.test(t) && /\bpadel\b/.test(t) && marcasPadelTop && !paletaIniFibra && paletaCarbonoPro) {
        if (/\b(12k|15k|18k|24k|adipower|metalbone|vertex|hack|neuron|technical\s*viper|air\s*viper|counter\s*viper|at10|ml10|delta\s*pro|speed\s*pro|extreme\s*pro|bela\s*pro)\b/.test(t) && p >= 40000 && p <= 145000) return "Paleta Pádel Pro Carbono <= $145k";
        if (p >= 35000 && p <= 115000) return "Paleta Pádel Carbono <= $115k";
      }
      if (/\braqueta\b/.test(t) && /\btenis\b/.test(t) && marcasTenisTop && !raquetaRecAlum && raquetaProGrafito && p >= 45000 && p <= 170000) {
        return "Raqueta Tenis Pro Grafito <= $170k";
      }
    }

    const esNike = tieneMarca(t, ["nike"]);
    const esTop = tieneMarca(t, MARCAS_TOP_DEPORTE);
    const esResto = tieneMarca(t, MARCAS_RESTO_DEPORTE);
    const esTopper = tieneMarca(t, ["topper"]);

    if (/\bbotin(?:es)?\b/.test(t) && desc >= 66) return `Botines -${desc}%`;
    if (/\b(ojotas?|sandalias?|chinelas?|zuecos?|mochilas?|bolsos?|rinoneras?|gorras?|medias|soquetes?)\b/.test(t) &&
        !/\b(sommier|colchon(?:es)?|plaza\s+y\s+media|cama|heladera|cocina|lavarropas|televisor|smart\s+tv|notebook|celular)\b/.test(t) &&
        desc >= 75) {
      return `Accesorio/Ojota -${desc}%`;
    }
    if (/\bzapatillas?\b/.test(t) && !/\b(ojota|sandalia|chinela|zueco|botin|bota|borcego|bolso|mochila|media|soquete|plantilla|cordon|limpiador)\b/.test(t)) {
      if (esNike && (p < 65000 || desc >= 60)) return p < 65000 ? "Zapa Nike < $65k" : `Zapa Nike -${desc}%`;
      if (esTop && (p < 50000 || desc >= 60)) return p < 50000 ? "Zapa Top < $50k" : `Zapa Top -${desc}%`;
      if (esResto && (p < 30000 || desc >= 60)) return p < 30000 ? "Zapa < $30k" : `Zapa -${desc}%`;
      if (esTopper && (p < 25000 || desc >= 65)) return p < 25000 ? "Zapa Topper < $25k" : `Zapa Topper -${desc}%`;
      if (!esNike && !esTop && !esResto && !esTopper && desc >= 75) return `Zapa -${desc}%`;
    }
    if (/\b(remeras?|buzos?|hoodies?|camperas?|pantalon(?:es)?|joggers?|shorts?|bermudas?|calzas?|conjuntos?)\b/.test(t)) {
      if (esTop && desc >= 66) return `Indumentaria Top -${desc}%`;
      if (!esTop && desc >= 70) return `Indumentaria -${desc}%`;
    }
  }

  return null;
}

function setStatus(msg, kind = "info") {
  if (!msg) {
    els.statusBar.classList.add("hidden");
    return;
  }
  els.statusBar.textContent = msg;
  els.statusBar.className = "status-bar" + (kind === "err" ? " err" : kind === "ok" ? " ok" : "");
}

function parseAffiliateSample(rawUrl) {
  const txt = String(rawUrl || "").trim();
  if (!txt) return { mattWord: "", mattTool: "", isShortlink: false };
  try {
    const u = new URL(txt);
    const host = u.hostname.toLowerCase();
    const path = u.pathname.toLowerCase();
    const isShortlink =
      (host.includes("mercadolibre.") && path.startsWith("/sec/")) ||
      host === "meli.la" ||
      host.endsWith(".meli.la");
    if (isShortlink) {
      return { mattWord: "", mattTool: "", isShortlink: true };
    }
    const mattWord = (u.searchParams.get("matt_word") || "").trim();
    const mattTool = (u.searchParams.get("matt_tool") || "").trim();
    return { mattWord, mattTool, isShortlink: false };
  } catch (_) {
    return { mattWord: "", mattTool: "", isShortlink: false };
  }
}

function buildAffiliateLink(rawLink, cfg, customAffLink = "") {
  const custom = String(customAffLink || "").trim();
  if (/^https?:\/\//i.test(custom)) {
    return custom;
  }
  const baseLink = String(rawLink || "").trim();
  if (!baseLink) return "";
  const mattWord = String((cfg && cfg.mattWord) || "").trim();
  const mattTool = String((cfg && cfg.mattTool) || "").trim();
  if (!mattWord && !mattTool) return baseLink;
  try {
    const u = new URL(baseLink);
    if (mattWord) u.searchParams.set("matt_word", mattWord);
    if (mattTool) u.searchParams.set("matt_tool", mattTool);
    return u.toString();
  } catch (_) {
    return baseLink;
  }
}

function getFinalLink(item) {
  return buildAffiliateLink(item && item.link, affConfig, item && item._affLink);
}

function hasAffiliate(item) {
  const custom = String((item && item._affLink) || "").trim();
  const esCortoOficial = /^https?:\/\/(?:www\.)?(?:mercadolibre\.com(?:\.ar)?\/sec\/[A-Za-z0-9]+|meli\.la\/[A-Za-z0-9]+)/i.test(custom);
  if (esCortoOficial) return true;
  if (affConfig.requireAff && affConfig.autoSec) return false;
  if (/^https?:\/\//i.test(custom)) return true;
  return Boolean((affConfig.mattWord || "").trim() || (affConfig.mattTool || "").trim());
}

function ensureAffiliateAllowed(items) {
  if (!affConfig.requireAff) return true;
  const faltan = (items || []).filter((it) => !hasAffiliate(it));
  if (faltan.length === 0) return true;
  if (!affConfig.mattWord && !affConfig.mattTool && els.configPanel) {
    els.configPanel.classList.remove("hidden");
  }
  setStatus("Falta configurar tu referido ML en ⚙️ Config o pegar el link 🔗 en la publicación.", "err");
  return false;
}

async function resolveShortAffiliateUrl(shortUrl) {
  const txt = String(shortUrl || "").trim();
  if (!/^https?:\/\//i.test(txt)) {
    return { mattWord: "", mattTool: "", expandedUrl: "" };
  }
  try {
    const resp = await fetch(txt, { redirect: "follow", credentials: "include" });
    const expandedUrl = resp.url || "";
    const fromUrl = parseAffiliateSample(expandedUrl);
    if (fromUrl.mattWord || fromUrl.mattTool) {
      return { mattWord: fromUrl.mattWord, mattTool: fromUrl.mattTool, expandedUrl };
    }
    const body = await resp.text().catch(() => "");
    const mWord = body.match(/matt_word=([^&"'\s\\]+)/i);
    const mTool = body.match(/matt_tool=([^&"'\s\\]+)/i);
    return {
      mattWord: mWord ? decodeURIComponent(mWord[1]).trim() : "",
      mattTool: mTool ? decodeURIComponent(mTool[1]).trim() : "",
      expandedUrl,
    };
  } catch (_) {
    return { mattWord: "", mattTool: "", expandedUrl: "" };
  }
}

async function fetchMlLinkBuilderContext() {
  const resp = await fetch("https://www.mercadolibre.com.ar/afiliados/linkbuilder", {
    credentials: "include",
  });
  const finalLow = (resp.url || "").toLowerCase();
  if (!resp.ok || finalLow.includes("/login") || finalLow.includes("account-verification")) {
    return { csrf: "", detectedTag: "", loggedIn: false };
  }
  const htmlText = await resp.text();
  const csrfPatterns = [
    /<meta[^>]+name=["']csrf-token["'][^>]+content=["']([^"']+)["']/i,
    /<meta[^>]+content=["']([^"']+)["'][^>]+name=["']csrf-token["']/i,
    /"csrfToken"\s*:\s*"([^"]+)"/,
    /"csrf_token"\s*:\s*"([^"]+)"/,
    /"x-csrf-token"\s*:\s*"([^"]+)"/i,
  ];
  let csrf = "";
  for (const re of csrfPatterns) {
    const m = htmlText.match(re);
    if (m && m[1]) {
      csrf = m[1].trim();
      break;
    }
  }
  const badTags = new Set(["div", "span", "script", "input", "button", "null", "true", "false", "string", "object", "undefined", "default", "header", "footer", "main", "body", "html"]);
  const tagPatterns = [
    /"selectedTag"\s*:\s*"([a-zA-Z0-9_-]{3,40})"/,
    /"matt_word"\s*:\s*"([a-zA-Z0-9_-]{3,40})"/,
    /"tag"\s*:\s*"([a-zA-Z0-9_-]{3,40})"/,
  ];
  let detectedTag = "";
  for (const re of tagPatterns) {
    const m = htmlText.match(re);
    if (m && m[1] && !badTags.has(m[1].toLowerCase())) {
      detectedTag = m[1].trim();
      break;
    }
  }
  return { csrf, detectedTag, loggedIn: true };
}

function waitTabComplete(tabId, timeoutMs = 15000, expectNav = false, requireMl = false) {
  return new Promise((resolve) => {
    let settled = false;
    let sawLoading = !expectNav;
    const urlOk = (u) => !requireMl || String(u || "").toLowerCase().includes("mercadolibre.com.ar");
    const done = (ok) => {
      if (settled) return;
      settled = true;
      try { chrome.tabs.onUpdated.removeListener(listener); } catch (_) {}
      clearTimeout(timer);
      if (graceTimer) clearTimeout(graceTimer);
      resolve(ok);
    };
    const listener = (updatedId, changeInfo, tabObj) => {
      if (updatedId !== tabId || !changeInfo) return;
      if (changeInfo.status === "loading") {
        sawLoading = true;
      } else if (changeInfo.status === "complete" && sawLoading && urlOk(tabObj && tabObj.url)) {
        done(true);
      }
    };
    const timer = setTimeout(() => done(false), timeoutMs);
    const graceTimer = expectNav
      ? setTimeout(() => {
          try {
            chrome.tabs.get(tabId, (t) => {
              if (t && t.status === "complete" && urlOk(t.url)) done(true);
            });
          } catch (_) {}
        }, 1500)
      : null;
    try {
      chrome.tabs.onUpdated.addListener(listener);
      if (!expectNav) {
        chrome.tabs.get(tabId, (t) => {
          if (t && t.status === "complete" && urlOk(t.url)) done(true);
        });
      }
    } catch (_) {
      done(false);
    }
  });
}

function navigateTabAndWait(tabId, url, timeoutMs = 14000) {
  return new Promise((resolve) => {
    let settled = false;
    let sawLoading = false;
    const targetBase = String(url || "").split("#")[0];
    const done = (ok) => {
      if (settled) return;
      settled = true;
      try { chrome.tabs.onUpdated.removeListener(listener); } catch (_) {}
      clearTimeout(timer);
      clearTimeout(graceTimer);
      resolve(ok);
    };
    const listener = (updatedId, changeInfo) => {
      if (updatedId !== tabId || !changeInfo) return;
      if (changeInfo.status === "loading") {
        sawLoading = true;
      } else if (changeInfo.status === "complete" && sawLoading) {
        done(true);
      }
    };
    const timer = setTimeout(() => done(false), timeoutMs);
    const graceTimer = setTimeout(() => {
      try {
        chrome.tabs.get(tabId, (t) => {
          if (t && t.status === "complete" && (!targetBase || String(t.url || "").split("#")[0] === targetBase || sawLoading)) {
            done(true);
          }
        });
      } catch (_) {}
    }, 1500);
    try {
      chrome.tabs.onUpdated.addListener(listener);
      const res = chrome.tabs.update(tabId, { url });
      if (res && typeof res.catch === "function") {
        res.catch(() => done(false));
      }
    } catch (_) {
      done(false);
    }
  });
}

async function inPageCreateAffiliateLinks(urls, tag) {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const limpias = (urls || []).map((u) => String(u || "").trim()).filter(Boolean);
  if (limpias.length === 0) return { map: {}, okCount: 0, method: "none", reason: "empty" };

  const curLow = (location.href || "").toLowerCase();
  if (curLow.includes("/login") || curLow.includes("account-verification")) {
    return { map: {}, okCount: 0, method: "none", reason: "not_logged_in" };
  }

  // Extraer CSRF y tag desde la página real del Link Builder
  let csrf = "";
  const metaCsrf = document.querySelector('meta[name="csrf-token"]');
  if (metaCsrf && metaCsrf.content) csrf = metaCsrf.content.trim();
  const rawHtml = document.documentElement ? document.documentElement.innerHTML : "";
  if (!csrf && rawHtml) {
    const pats = [
      /"csrfToken"\s*:\s*"([^"]+)"/,
      /"csrf_token"\s*:\s*"([^"]+)"/,
      /"x-csrf-token"\s*:\s*"([^"]+)"/i,
    ];
    for (const re of pats) {
      const m = rawHtml.match(re);
      if (m && m[1]) {
        csrf = m[1].trim();
        break;
      }
    }
  }
  if (!csrf && window.__PRELOADED_STATE__ && typeof window.__PRELOADED_STATE__ === "object") {
    try {
      const st = JSON.stringify(window.__PRELOADED_STATE__);
      const m = st.match(/"csrf(?:Token|_token)"\s*:\s*"([^"]+)"/);
      if (m && m[1]) csrf = m[1].trim();
    } catch (_) {}
  }

  const badTags = new Set(["div", "span", "script", "input", "button", "null", "true", "false", "string", "object", "undefined", "default", "header", "footer", "main", "body", "html"]);
  let useTag = String(tag || "").trim();
  if (!useTag && rawHtml) {
    const tagPats = [
      /"selectedTag"\s*:\s*"([a-zA-Z0-9_-]{3,40})"/,
      /"matt_word"\s*:\s*"([a-zA-Z0-9_-]{3,40})"/,
      /"tag"\s*:\s*"([a-zA-Z0-9_-]{3,40})"/,
    ];
    for (const re of tagPats) {
      const m = rawHtml.match(re);
      if (m && m[1] && !badTags.has(m[1].toLowerCase())) {
        useTag = m[1].trim();
        break;
      }
    }
  }

  const isShortAffiliate = (u) => /^https?:\/\/(?:www\.)?(?:mercadolibre\.com(?:\.ar)?\/sec\/[A-Za-z0-9]+|meli\.la\/[A-Za-z0-9]+)/i.test(String(u || "").trim());

  // Path A: API interna same-origin
  let apiError = "";
  if (useTag) {
    try {
      const headers = {
        "content-type": "application/json",
        "accept": "application/json, text/plain, */*",
      };
      if (csrf) headers["x-csrf-token"] = csrf;
      const resp = await fetch("https://www.mercadolibre.com.ar/affiliate-program/api/v2/affiliates/createLink", {
        method: "POST",
        credentials: "include",
        headers,
        body: JSON.stringify({ urls: limpias, tag: useTag }),
      });
      if (resp.ok) {
        const data = await resp.json().catch(() => null);
        const list = Array.isArray(data) ? data : (data && Array.isArray(data.urls) ? data.urls : []);
        const map = {};
        let okCount = 0;
        list.forEach((entry, idx) => {
          if (!entry || typeof entry !== "object") return;
          const orig = String(entry.origin_url || entry.original_url || limpias[idx] || "").trim();
          const candShort = String(entry.short_url || entry.shortUrl || entry.url || "").trim();
          if (orig && isShortAffiliate(candShort)) {
            map[orig] = candShort;
            if (list.length === limpias.length && limpias[idx]) {
              map[limpias[idx]] = candShort;
            }
            okCount++;
          }
        });
        if (okCount > 0) {
          return { map, okCount, method: "api", reason: "ok", tagUsed: useTag };
        }
        apiError = "api_empty";
      } else {
        apiError = `api_http_${resp.status}`;
      }
    } catch (_) {
      apiError = "api_network";
    }
  } else {
    apiError = "no_tag";
  }

  // Path B: Fallback DOM en la página real del Link Builder
  const shortRe = /https?:\/\/(?:www\.)?(?:mercadolibre\.com(?:\.ar)?\/sec\/[A-Za-z0-9]+|meli\.la\/[A-Za-z0-9]+)/gi;
  const collectShortLinks = () => {
    const found = [];
    const txt = (document.body && document.body.innerText) ? document.body.innerText : "";
    for (const m of txt.matchAll(shortRe)) found.push(m[0]);
    document.querySelectorAll("input, textarea").forEach((el) => {
      const val = String(el.value || "");
      for (const m of val.matchAll(shortRe)) found.push(m[0]);
    });
    return Array.from(new Set(found));
  };
  const beforeSet = new Set(collectShortLinks());

  let inputEl = null;
  for (let i = 0; i < 16; i++) {
    inputEl = document.querySelector("textarea, input[type='url'], input[type='text']");
    if (inputEl && !inputEl.disabled) break;
    await sleep(250);
  }
  if (!inputEl) {
    return { map: {}, okCount: 0, method: "dom", reason: apiError || "dom_no_input" };
  }

  const proto = inputEl.tagName === "TEXTAREA"
    ? window.HTMLTextAreaElement.prototype
    : window.HTMLInputElement.prototype;
  const setter = Object.getOwnPropertyDescriptor(proto, "value")?.set;
  if (setter) setter.call(inputEl, limpias.join("\n"));
  else inputEl.value = limpias.join("\n");
  inputEl.dispatchEvent(new Event("input", { bubbles: true }));
  inputEl.dispatchEvent(new Event("change", { bubbles: true }));
  await sleep(250);

  const buttons = Array.from(document.querySelectorAll("button"));
  const genBtn = buttons.find((b) => !b.disabled && /generar|crear|acortar/i.test((b.innerText || b.textContent || "").trim()));
  if (!genBtn) {
    return { map: {}, okCount: 0, method: "dom", reason: apiError || "dom_no_button" };
  }
  genBtn.click();

  const map = {};
  let okCount = 0;
  for (let i = 0; i < 20; i++) {
    await sleep(300);
    const fresh = collectShortLinks().filter((u) => !beforeSet.has(u));
    if (fresh.length > 0) {
      limpias.forEach((orig, idx) => {
        if (fresh[idx]) {
          map[orig] = fresh[idx];
          okCount++;
        }
      });
      if (okCount > 0) {
        return { map, okCount, method: "dom", reason: "ok", tagUsed: useTag };
      }
    }
  }
  return { map: {}, okCount: 0, method: "dom", reason: apiError || "dom_timeout" };
}

async function generarLinksAfiliadoML(urls, tag) {
  const limpias = (urls || []).map((u) => String(u || "").trim()).filter(Boolean);
  if (limpias.length === 0) return { map: {}, okCount: 0, reason: "empty" };

  // 1) Intentar primero API directa SIN abrir ninguna pestaña ni sacar foco
  let directReason = "skip";
  try {
    const ctx = await fetchMlLinkBuilderContext();
    if (ctx.loggedIn && ctx.csrf) {
      const useTag = String(tag || ctx.detectedTag || "").trim();
      if (useTag) {
        const resp = await fetch("https://www.mercadolibre.com.ar/affiliate-program/api/v2/affiliates/createLink", {
          method: "POST",
          credentials: "include",
          headers: {
            "content-type": "application/json",
            "accept": "application/json, text/plain, */*",
            "x-csrf-token": ctx.csrf,
          },
          body: JSON.stringify({ urls: limpias, tag: useTag }),
        });
        if (resp.ok) {
          const data = await resp.json().catch(() => null);
          const list = Array.isArray(data) ? data : (data && Array.isArray(data.urls) ? data.urls : []);
          const map = {};
          let okCount = 0;
          list.forEach((entry, idx) => {
            if (!entry || typeof entry !== "object") return;
            const orig = String(entry.origin_url || entry.original_url || limpias[idx] || "").trim();
            const short = String(entry.short_url || entry.shortUrl || entry.url || "").trim();
            if (orig && /^https?:\/\/(?:www\.)?(?:mercadolibre\.com(?:\.ar)?\/sec\/[A-Za-z0-9]+|meli\.la\/[A-Za-z0-9]+)/i.test(short)) {
              map[orig] = short;
              okCount++;
            }
          });
          if (okCount > 0) {
            return { map, okCount, method: "direct_api", reason: "ok", tagUsed: useTag };
          }
          directReason = "empty_response";
        } else {
          directReason = `http_${resp.status}`;
        }
      } else {
        directReason = "no_tag";
      }
    } else {
      directReason = !ctx.loggedIn ? "not_logged_in" : "no_csrf";
    }
  } catch (_) {
    directReason = "network";
  }

  // 2) Fallback same-origin en pestaña de Link Builder (evita 403 por Origin chrome-extension://)
  if (
    typeof chrome !== "undefined" &&
    chrome.tabs &&
    typeof chrome.tabs.query === "function" &&
    chrome.scripting &&
    typeof chrome.scripting.executeScript === "function"
  ) {
    try {
      let tabId = _autoMlLbTabId;
      let createdHere = false;
      if (tabId) {
        const stillAlive = await new Promise((resolve) => {
          try { chrome.tabs.get(tabId, (t) => resolve(Boolean(t && t.id && !chrome.runtime.lastError))); } catch (_) { resolve(false); }
        });
        if (!stillAlive) {
          tabId = null;
          _autoMlLbTabId = null;
          _autoMlLbTabCreatedByUs = false;
        }
      }
      if (!tabId) {
        const existing = await chrome.tabs.query({
          url: "https://www.mercadolibre.com.ar/afiliados/linkbuilder*",
        });
        tabId = existing && existing[0] && existing[0].id ? existing[0].id : null;
        if (tabId) _autoMlLbTabId = tabId;
      }
      if (!tabId && typeof chrome.tabs.create === "function") {
        const created = await chrome.tabs.create({
          url: "https://www.mercadolibre.com.ar/afiliados/linkbuilder",
          active: false,
        });
        if (created && created.id) {
          tabId = created.id;
          createdHere = true;
          _autoMlLbTabId = tabId;
          _autoMlLbTabCreatedByUs = true;
          await waitTabComplete(tabId, 15000);
          await new Promise((r) => setTimeout(r, 800));
        }
      }
      if (tabId) {
        const execRes = await chrome.scripting.executeScript({
          target: { tabId },
          func: inPageCreateAffiliateLinks,
          args: [limpias, String(tag || "").trim()],
        });
        let payload = execRes && execRes[0] ? execRes[0].result : null;
        if (payload && payload.okCount > 0) return payload;
        if ((!payload || !payload.okCount) && !createdHere && !(payload && payload.reason === "not_logged_in")) {
          await navigateTabAndWait(tabId, "https://www.mercadolibre.com.ar/afiliados/linkbuilder", 15000);
          await new Promise((r) => setTimeout(r, 900));
          const retryExec = await chrome.scripting.executeScript({
            target: { tabId },
            func: inPageCreateAffiliateLinks,
            args: [limpias, String(tag || "").trim()],
          });
          payload = retryExec && retryExec[0] ? retryExec[0].result : null;
          if (payload && payload.okCount > 0) return payload;
        }
        if (payload && payload.reason) directReason = payload.reason;
      }
    } catch (_) {}
  }

  return { map: {}, okCount: 0, reason: directReason };
}

let _autoMlLbTabId = null;
let _autoMlLbTabCreatedByUs = false;

async function prepararLinksAfiliado(items) {
  const list = items || [];
  if (!affConfig.mattWord && els.mattWordInput && els.mattWordInput.value.trim()) {
    affConfig.mattWord = els.mattWordInput.value.trim();
  }
  if (!affConfig.mattTool && els.mattToolInput && els.mattToolInput.value.trim()) {
    affConfig.mattTool = els.mattToolInput.value.trim();
  }
  const summary = { secCount: 0, paramCount: 0, reason: "skipped" };
  if (list.length === 0) return summary;

  if (affConfig.autoSec) {
    const pendientes = list.filter((it) => it && it.link && !String(it._affLink || "").trim());
    if (pendientes.length > 0) {
      const CHUNK = 5;
      let lastNonOkReason = "unknown";
      for (let i = 0; i < pendientes.length; i += CHUNK) {
        const lote = pendientes.slice(i, i + CHUNK);
        const urls = lote.map((it) => it.link);
        const res = await generarLinksAfiliadoML(urls, affConfig.mattWord);
        if (res.reason && res.reason !== "ok") lastNonOkReason = res.reason;
        if (res.okCount > 0) {
          lote.forEach((it) => {
            const gen = res.map[it.link];
            if (gen) {
              it._affLink = gen;
              const rItem = rawItems.find((r) => r.uid === it.uid);
              if (rItem) rItem._affLink = gen;
              const fItem = filteredItems.find((f) => f.uid === it.uid);
              if (fItem) fItem._affLink = gen;
              summary.secCount++;
            }
          });
        }
        if (i + CHUNK < pendientes.length) {
          await new Promise((r) => setTimeout(r, 450));
        }
      }
      summary.reason = summary.secCount > 0 ? "ok" : lastNonOkReason;
    }
  }

  for (const it of list) {
    if (!String((it && it._affLink) || "").trim() && (affConfig.mattWord || affConfig.mattTool)) {
      summary.paramCount++;
    } else if (String((it && it._affLink) || "").trim() && !affConfig.autoSec) {
      summary.secCount++;
    }
  }
  return summary;
}

function buildTextForX(item) {
  const lines = [
    "🔥 Oferta en Mercado Libre",
    item.titulo,
  ];
  if (item.precio_lista > item.precio && item.descuento >= 5) {
    lines.push(`💰 ${pesos(item.precio)} (lista ${pesos(item.precio_lista)}, -${item.descuento}%)`);
  } else {
    lines.push(`💰 ${pesos(item.precio)}`);
  }

  let cuerpo = lines.join("\n");
  const link = getFinalLink(item);
  const sufijo = link ? `\n\n👉 ${link}` : "";
  const largoEnX = cuerpo.length + (link ? "\n\n👉 ".length + 23 : 0);
  if (largoEnX > 275 && link) {
    const margen = 275 - ("\n\n👉 ".length + 23) - 3;
    if (margen > 30) {
      cuerpo = cuerpo.slice(0, margen).trimEnd() + "...";
    }
  }
  return cuerpo + sufijo;
}

function cleanSellerDisplay(raw) {
  if (!raw) return "";
  return String(raw)
    .replace(/\{[^}]*\}/g, "")
    .replace(/",\s*"[\s\S]*$/g, "")
    .replace(/"\s*,\s*(?:color|font_size|text)[\s\S]*$/i, "")
    .replace(/^\s*por\s+/i, "")
    .replace(/\btienda\s+oficial\b/ig, "")
    .replace(/^["'\s]+|["'\s,]+$/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

function buildTelegramHtml(item) {
  const preset = PRESETS[els.presetSelect.value] || PRESETS.auto;
  const tag = item._regla ? item._regla : preset.label;
  const finalLink = getFinalLink(item);
  const lines = [
    `🛒 <b>Oferta en Mercado Libre</b>`,
    `📂 ${escapeHtml(tag)}`,
    ``,
    `📦 <b>${escapeHtml(item.titulo)}</b>`,
  ];
  if (item && item._primeraVez) {
    lines.unshift(`🆕 <b>PRIMERA VEZ VISTO</b>`);
  }
  if (item.precio_lista > item.precio) {
    lines.push(`💸 Lista: <s>${pesos(item.precio_lista)}</s> (-${item.descuento}%)`);
  }
  lines.push(`💰 <b>Precio: ${pesos(item.precio)}</b>`);
  if (Array.isArray(item.talles) && item.talles.length > 0) {
    lines.push(`📏 Talles: ${escapeHtml(item.talles.join(", "))}`);
  }
  const vendedor = cleanSellerDisplay(item.vendedor);
  if (vendedor) {
    const badge = item.es_tienda_oficial ? "✔ Tienda Oficial" : "Vendedor";
    lines.push(`🏪 ${badge}: ${escapeHtml(vendedor)}`);
  }
  lines.push(``);
  lines.push(`🔗 <a href='${escapeHtml(finalLink)}'>Ver en Mercado Libre</a>`);
  return lines.join("\n");
}

function detectPresetFromUrl(url) {
  const low = (url || "").toLowerCase();
  if (low.includes("banpresto")) return "banpresto";
  if (low.includes("funko")) return "funko";
  if (low.includes("mcfarlane")) return "mcfarlane";
  if (low.includes("blokees")) return "blokees";
  if (low.includes("minico") || low.includes("iron-studios") || low.includes("iron studios")) return "minico";
  if (low.includes("neca") || low.includes("figuarts") || low.includes("tamashii")) return "neca";
  if (low.includes("lego")) return "lego";
  if (low.includes("termo-stanley") || low.includes("stanley")) return "stanley";
  if (low.includes("lavavajilla")) return "lavavajillas";
  if (low.includes("termotanque")) return "termotanque";
  if (low.includes("hidrolavadora")) return "hidro";
  if (low.includes("monopatin")) return "monopatin";
  if (low.includes("televisor") || low.includes("smart-tv") || low.includes("/4k")) return "tv4k";
  if (low.includes("inverter")) return "aire";
  if (low.includes("lavaseca") || low.includes("lavarropa")) return "lavarropas";
  if (low.includes("heladera") || low.includes("frigobar")) return "heladera";
  if (low.includes("colchon") || low.includes("sommier")) return "colchones";
  if (low.includes("monitor")) return "monitor";
  if (low.includes("notebook") || low.includes("laptop")) return "notebook";
  if (low.includes("consola") || low.includes("ps5") || low.includes("xbox")) return "consolas";
  if (low.includes("teclado")) return "teclados";
  if (low.includes("mouse")) return "mouse";
  if (low.includes("lafavjuguetes")) return "lafavjuguetes";
  if (low.includes("auricular") || low.includes("headset") || low.includes("airpods") || low.includes("buds")) return "auris";
  if (low.includes("silla-gamer") || low.includes("silla")) return "sillas";
  if (low.includes("impresora")) return "impresoras";
  if (low.includes("gabinete")) return "gabinetes";
  if (low.includes("parlante")) return "parlantes";
  if (low.includes("neumatico") || low.includes("cubierta")) return "neumaticos";
  if (low.includes("casco")) return "cascos";
  if (low.includes("taladro") || low.includes("herramienta")) return "herramientas";
  if (low.includes("smartwatch") || low.includes("reloj")) return "relojes";
  if (low.includes("bicicleta") || low.includes("ciclismo")) return "bicis";
  if (low.includes("pendrive") || low.includes("pen-drive")) return "pendrives";
  if (low.includes("celular") || low.includes("smartphone")) return "celus";
  if (low.includes("padel") || low.includes("raqueta")) return "padel";
  if (low.includes("zapatilla") || low.includes("botin")) return "deportes";
  return "auto";
}

function parseTopicNum(val) {
  const n = parseInt(String(val || "").trim(), 10);
  return Number.isInteger(n) && n > 0 ? n : null;
}

function detectTopicRubroForItem(item) {
  const txt = norm(`${(item && item._regla) || ""} ${(item && item.titulo) || ""}`);
  if (/\b(monitor|notebook|laptop|nvme|ssd|ram|ddr[45]|mother|b550|b650|b760|b860|x670|x870|rtx|rx\s*\d{4}|teclado|mouse|auricular|headset|airpods|buds|silla\s+gamer|watercool|fuente\s+80|router\s+ax|pendrive|pen\s*drive|memoria\s+usb|consola|ps5|xbox|juego|steam|impresora|multifuncion|gabinete)\b/.test(txt)) {
    return "hardware";
  }
  if (/\b(zapa|zapatilla|botin|paleta\s+padel|raqueta\s+tenis|bici|bicicleta|indumentaria|remera|buzo|hoodie|campera|pantalon|jogger|short|ojota|sandalia|chinela|zueco|mochila|gorra|kids)\b/.test(txt)) {
    return "deportes";
  }
  if (/\b(funko|bitty|banpresto|mcfarlane|blokees|minico|iron\s+studios|ichibansho|bandai|marvel\s+legends|hot\s+toys|hasbro|neca|figuarts|lego|termo\s+stanley|termo\s+marca|silla\s+oficina|figura|perfume|edp|edt|reloj|smartwatch|watch)\b/.test(txt)) {
    return "varios";
  }
  if (/\b(aire|inverter|frigorias|heladera|frigobar|freezer|lavarropas|lavaseca|lavavajillas|termotanque|hidrolavadora|pava\s+electrica|monopatin|camara\s+wifi|tv\b|qled|oled|4k|air\s*fryer|microondas|cafetera|nespresso|dolce\s*gusto|caloventor|cocina|celular|smartphone|galaxy|iphone|moto\s+edge|tablet|ipad|colchon|sommier)\b/.test(txt)) {
    return "electro";
  }
  return "varios";
}

function detectTopicIdForItem(item, cfg = tgConfig) {
  const c = cfg || tgConfig;
  const chatId = String(c.chatId || "").trim();
  if (!chatId.startsWith("-100")) return null;
  if (c.autoTopic === false) return null;
  const rubro = detectTopicRubroForItem(item);
  if (rubro === "electro") return parseTopicNum(c.topicElectro);
  if (rubro === "hardware") return parseTopicNum(c.topicHardware);
  if (rubro === "deportes") return parseTopicNum(c.topicDeportes);
  return parseTopicNum(c.topicVarios);
}

function parseTopicMlInput(raw) {
  const s = String(raw || "").trim();
  if (!s) return "";
  if (/^\d+$/.test(s)) return parseInt(s, 10) > 0 ? String(parseInt(s, 10)) : "";
  const m = s.match(/t\.me\/c\/\d+\/(\d+)/i);
  if (m && parseInt(m[1], 10) > 0) return String(parseInt(m[1], 10));
  return "";
}

function resolveTopicIdForSend(item) {
  const chatId = String(tgConfig.chatId || "").trim();
  if (!chatId.startsWith("-100")) return null;
  const ov = els.topicOverrideSelect ? els.topicOverrideSelect.value : "auto";
  const mlId = parseTopicNum(parseTopicMlInput(tgConfig.topicMl));
  if (ov === "ml") return mlId || detectTopicIdForItem(item, tgConfig);
  if (ov === "general") return null;
  if (ov === "electro") return parseTopicNum(tgConfig.topicElectro);
  if (ov === "hardware") return parseTopicNum(tgConfig.topicHardware);
  if (ov === "deportes") return parseTopicNum(tgConfig.topicDeportes);
  if (ov === "varios") return parseTopicNum(tgConfig.topicVarios);
  if (mlId) return mlId;
  return detectTopicIdForItem(item, tgConfig);
}

async function detectTopicMlFromTelegram() {
  const token = (els.tgTokenInput ? els.tgTokenInput.value.trim() : tgConfig.token) || "";
  const chatId = (els.tgChatIdInput ? els.tgChatIdInput.value.trim() : tgConfig.chatId) || "";
  if (!token || !chatId) {
    setStatus("⚠️ Cargá primero TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID.", "err");
    return;
  }
  setStatus("🔍 Buscando topic ML en Telegram...", "info");
  try {
    const r = await fetch(`https://api.telegram.org/bot${token}/getUpdates?limit=30`, { cache: "no-store" });
    const data = await r.json();
    if (!data || !data.ok || !Array.isArray(data.result)) {
      throw new Error((data && data.description) || "respuesta inválida");
    }
    const targetChat = String(chatId).trim();
    let foundId = 0;
    let fallbackId = 0;
    for (let i = data.result.length - 1; i >= 0; i--) {
      const upd = data.result[i];
      const msg = upd.message || upd.channel_post || upd.edited_message;
      if (!msg || !msg.chat || String(msg.chat.id) !== targetChat) continue;
      const tid = parseTopicNum(msg.message_thread_id);
      if (!tid) continue;
      const createdName = (msg.forum_topic_created && msg.forum_topic_created.name)
        || (msg.reply_to_message && msg.reply_to_message.forum_topic_created && msg.reply_to_message.forum_topic_created.name)
        || "";
      if (createdName && createdName.trim().toLowerCase() === "ml") {
        foundId = tid;
        break;
      }
      if (!fallbackId) fallbackId = tid;
    }
    const finalId = foundId || fallbackId;
    if (!finalId) {
      setStatus("ℹ️ Sin updates recientes del topic ML. Copiá el link de un mensaje del topic (t.me/c/...) y pegalo en Topic ML.", "err");
      return;
    }
    tgConfig.topicMl = String(finalId);
    if (els.topicMlInput) els.topicMlInput.value = tgConfig.topicMl;
    await chrome.storage.local.set({ tgTopicMl: tgConfig.topicMl });
    setStatus(
      foundId
        ? `✅ Topic ML detectado y guardado: ID ${finalId}.`
        : `✅ Último topic detectado y guardado: ID ${finalId} (verificá que sea ML).`,
      "ok"
    );
  } catch (err) {
    setStatus(`⚠️ No se pudo detectar (pegá el link t.me/c/... del topic ML): ${err && err.message ? err.message : err}`, "err");
  }
}

function applyPresetInputs(presetKey) {
  const p = PRESETS[presetKey] || PRESETS.auto;
  els.precioMaxInput.value = p.precioMax !== "" ? String(p.precioMax) : "";
  els.soloOficialCheck.checked = Boolean(p.soloOficial);
  els.soloBotCheck.checked = Boolean(p.soloBot);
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

// Función inyectada en una pestaña de Mercado Libre: extrae 1 página (DOM + fallback __PRELOADED_STATE__)
function extraerDePaginaML() {
  const host = location.hostname.toLowerCase();
  if (!host.includes("mercadolibre.com.ar")) {
    return { error: "Abrí primero una búsqueda o publicación en mercadolibre.com.ar.", items: [], isListing: false, nextUrl: "", stoppedReason: "" };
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

  const upgradeImg = (u) => {
    const s = String(u || "").trim();
    return /mlstatic\.com/i.test(s) ? s.replace(/-(?:I|V|S|E|N|T)\.(webp|jpe?g)$/i, "-O.$1") : s;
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
      ".poly-component__seller, .ui-search-official-store-label, .ui-pdp-seller__header__title, .ui-pdp-media__title"
    );
    const brandEl = el.querySelector(".poly-component__brand");
    const sellerTxt = sellerEl ? (sellerEl.innerText || sellerEl.textContent || "").replace(/\s+/g, " ").trim() : "";
    const brandTxt = brandEl ? (brandEl.innerText || brandEl.textContent || "").replace(/\s+/g, " ").trim() : "";
    const vendedor = sellerTxt.replace(/^\s*por\s+/i, "").replace(/tienda oficial/i, "").trim();
    const sellerHtml = sellerEl ? sellerEl.innerHTML.toLowerCase() : "";
    const fullHtml = (el.innerHTML || "").toLowerCase();

    let isOfficial = [
      "poly-component__verified",
      "poly-verified",
      "verified-badge",
      "official-store",
      "official_store",
      "tienda oficial",
      "ui-search-official-store-label",
      "poly_verified",
      "icon-verified",
      "verified_icon",
    ].some((tok) => sellerHtml.includes(tok) || fullHtml.includes(tok));

    if (!isOfficial && sellerEl && sellerEl.querySelector("svg, use, img")) {
      isOfficial = true;
    }
    if (!isOfficial && el.querySelector && el.querySelector("[aria-label*='oficial' i], [aria-label*='verific' i], [class*='verified' i]")) {
      isOfficial = true;
    }
    return { es_tienda_oficial: isOfficial, vendedor, marca: brandTxt };
  };

  const parsePreloadedState = (doc) => {
    const out = [];
    const seenState = new Set();
    let nextUrl = "";
    const normUrl = (u) => {
      let rawUrl = String(u || "").trim();
      if (!rawUrl) return "";
      rawUrl = rawUrl.replace(/\\u002F/gi, "/").replace(/\\\//g, "/");
      if (/^\/\//.test(rawUrl)) return "https:" + rawUrl;
      if (!/^https?:\/\//i.test(rawUrl)) {
        if (rawUrl.startsWith("/")) return "https://www.mercadolibre.com.ar" + rawUrl;
        if (/^(?:www|articulo|producto|click1|listado)\./i.test(rawUrl) || rawUrl.includes("mercadolibre.com")) {
          return "https://" + rawUrl.replace(/^\/+/, "");
        }
      }
      return rawUrl;
    };
    const parseJsonLoose = (txt) => {
      if (!txt) return null;
      try { return JSON.parse(txt); } catch (_) {}
      try {
        const fixed = txt
          .replace(/:\s*undefined\b/g, ":null")
          .replace(/\\x3c/gi, "<")
          .replace(/\\x3e/gi, ">")
          .replace(/\\x26/gi, "&")
          .replace(/\\u002F/gi, "/")
          .replace(/,\s*([}\]])/g, "$1");
        return JSON.parse(fixed);
      } catch (_) { return null; }
    };
    const extractBalanced = (raw, anchorIdx) => {
      const start = raw.indexOf("{", anchorIdx);
      if (start < 0) return "";
      let depth = 0, inStr = false, esc = false;
      for (let i = start; i < raw.length; i++) {
        const ch = raw[i];
        if (inStr) {
          if (esc) esc = false;
          else if (ch === "\\") esc = true;
          else if (ch === "\"") inStr = false;
        } else {
          if (ch === "\"") inStr = true;
          else if (ch === "{") depth++;
          else if (ch === "}") { depth--; if (depth === 0) return raw.slice(start, i + 1); }
        }
      }
      return "";
    };
    const extractJsonParseString = (raw, anchorIdx) => {
      const jpIdx = raw.indexOf("JSON.parse(", anchorIdx >= 0 ? anchorIdx : 0);
      if (jpIdx < 0 || (anchorIdx >= 0 && jpIdx - anchorIdx > 80)) return "";
      let qIdx = jpIdx + 11;
      while (qIdx < raw.length && /\s/.test(raw[qIdx])) qIdx++;
      const quote = raw[qIdx];
      if (quote !== "\"" && quote !== "'") return "";
      let i = qIdx + 1, esc = false;
      for (; i < raw.length; i++) {
        const ch = raw[i];
        if (esc) esc = false;
        else if (ch === "\\") esc = true;
        else if (ch === quote) break;
      }
      if (i >= raw.length) return "";
      const lit = raw.slice(qIdx, i + 1);
      if (quote === "\"") {
        try { return JSON.parse(lit); } catch (_) { return ""; }
      }
      return lit.slice(1, -1)
        .replace(/\\'/g, "'")
        .replace(/\\"/g, "\"")
        .replace(/\\n/g, "\n")
        .replace(/\\r/g, "\r")
        .replace(/\\t/g, "\t")
        .replace(/\\x([0-9a-fA-F]{2})/g, (_, h) => String.fromCharCode(parseInt(h, 16)))
        .replace(/\\u([0-9a-fA-F]{4})/g, (_, h) => String.fromCharCode(parseInt(h, 16)))
        .replace(/\\\\/g, "\\");
    };
    const consumeResultItem = (r) => {
      if (!r || typeof r !== "object") return;
      const pc = (r.polycard && typeof r.polycard === "object")
        ? r.polycard
        : (Array.isArray(r.components) ? r : null);
      let titulo = String(r.title || (pc && pc.metadata && pc.metadata.title) || "").replace(/\s+/g, " ").trim();
      let rawUrl = normUrl(r.permalink || r.url || (pc && pc.metadata && pc.metadata.url) || "");
      let precio = Number(r.price && (typeof r.price === "object" ? (r.price.amount || r.price.value) : r.price)) || 0;
      let precio_lista = Number(r.original_price && (typeof r.original_price === "object" ? (r.original_price.amount || r.original_price.value) : r.original_price)) || precio;
      let descExp = 0;
      let vendedor = String(r.official_store_name || (r.seller && r.seller.nickname) || "").trim();
      let marca = String(r.brand && (typeof r.brand === "object" ? (r.brand.text || r.brand.name) : r.brand) || "").trim();
      let es_tienda_oficial = Boolean(r.official_store_id || r.official_store_name);
      if (pc && Array.isArray(pc.components)) {
        for (const c of pc.components) {
          if (!c || typeof c !== "object") continue;
          if (!titulo && c.title && c.title.text) titulo = String(c.title.text).replace(/\s+/g, " ").trim();
          if (!marca && c.brand && c.brand.text) marca = String(c.brand.text).replace(/\s+/g, " ").trim();
          if (c.price) {
            if (!precio && c.price.current_price && c.price.current_price.value) {
              precio = Number(c.price.current_price.value) || 0;
            }
            if (c.price.previous_price && c.price.previous_price.value) {
              const pl = Number(c.price.previous_price.value) || 0;
              if (pl > precio_lista) precio_lista = pl;
            }
            if (!descExp && c.price.discount && Number(c.price.discount.value) > 0) {
              descExp = Math.round(Number(c.price.discount.value));
            }
          }
          if (c.seller && c.seller.text) {
            if (!vendedor) vendedor = String(c.seller.text).replace(/^\s*por\s+/i, "").replace(/\{icon_cockade\}/gi, "").trim();
            if (/icon_cockade|verified|oficial/i.test(JSON.stringify(c.seller))) es_tienda_oficial = true;
          }
        }
      }
      const link = cleanLink(rawUrl);
      if (!titulo || !link || precio <= 0) return;
      const mla = extractMla(link) || String(r.id || (pc && pc.metadata && pc.metadata.id) || "").toUpperCase();
      const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
      if (seenState.has(uid)) return;
      seenState.add(uid);
      precio = Math.round(precio);
      precio_lista = Math.max(precio, Math.round(precio_lista || precio));
      const descuento = precio_lista > precio ? Math.round(((precio_lista - precio) / precio_lista) * 100) : descExp;
      let imagen = upgradeImg(r.thumbnail || (r.pictures && r.pictures[0] && r.pictures[0].url) || "");
      if (!imagen && pc && pc.pictures && Array.isArray(pc.pictures.pictures) && pc.pictures.pictures[0]) {
        const pic0 = pc.pictures.pictures[0];
        if (pic0.id) imagen = `https://http2.mlstatic.com/D_NQ_NP_${pic0.id}-O.webp`;
        else if (pic0.url) imagen = upgradeImg(pic0.url);
      }
      out.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor, marca });
    };
    const collectFromStateObj = (root, maxDepth = 12) => {
      if (!root || typeof root !== "object") return;
      const stack = [{ node: root, depth: 0 }];
      const visited = new Set();
      let budget = 15000;
      while (stack.length > 0 && budget-- > 0) {
        const { node, depth } = stack.pop();
        if (!node || typeof node !== "object" || visited.has(node)) continue;
        visited.add(node);
        if (Array.isArray(node)) {
          if (depth < maxDepth) {
            for (let i = node.length - 1; i >= 0; i--) {
              const el = node[i];
              if (el && typeof el === "object") stack.push({ node: el, depth: depth + 1 });
            }
          }
          continue;
        }
        if (node.polycard && typeof node.polycard === "object" && Array.isArray(node.polycard.components)) {
          consumeResultItem(node);
        }
        if (!nextUrl && node.pagination && node.pagination.next_page && node.pagination.next_page.url) {
          nextUrl = normUrl(node.pagination.next_page.url).split("#")[0].trim();
        }
        if (!nextUrl && node.pagination && typeof node.pagination.next === "string") {
          nextUrl = normUrl(node.pagination.next).split("#")[0].trim();
        }
        if (!nextUrl && node.paging && typeof node.paging.next === "string") {
          nextUrl = normUrl(node.paging.next).split("#")[0].trim();
        }
        for (const listKey of ["results", "items", "polycards"]) {
          const arr = node[listKey];
          if (Array.isArray(arr) && arr.length > 0) {
            const f = arr[0];
            if (f && typeof f === "object" && (f.polycard || f.components || f.title || f.permalink || f.id)) {
              for (const r of arr) consumeResultItem(r);
            }
          }
        }
        if (depth < maxDepth) {
          const keys = Object.keys(node);
          for (let i = keys.length - 1; i >= 0; i--) {
            const val = node[keys[i]];
            if (val && typeof val === "object") stack.push({ node: val, depth: depth + 1 });
          }
        }
      }
    };
    const scanRawPolycards = (raw) => {
      if (!raw || raw.length < 40) return;
      let re = /"polycard"\s*:\s*\{/g;
      let matches = Array.from(raw.matchAll(re));
      if (matches.length === 0 && /\\"polycard\\"\s*:\s*\{/.test(raw)) {
        const unesc = raw.replace(/\\"/g, "\"").replace(/\\\\/g, "\\");
        matches = Array.from(unesc.matchAll(/"polycard"\s*:\s*\{/g));
        raw = unesc;
      }
      for (const m of matches) {
        const slice = extractBalanced(raw, m.index + m[0].length - 1);
        if (!slice) continue;
        const pc = parseJsonLoose(slice);
        if (pc && typeof pc === "object" && Array.isArray(pc.components)) {
          consumeResultItem({ polycard: pc });
        }
      }
      if (!nextUrl) {
        const mn = raw.match(/"next_page"\s*:\s*\{[^}]{0,300}?"url"\s*:\s*"([^"]+)"/i);
        if (mn) nextUrl = normUrl(mn[1]).split("#")[0].trim();
      }
    };
    if (window.__PRELOADED_STATE__ && typeof window.__PRELOADED_STATE__ === "object") {
      try { collectFromStateObj(window.__PRELOADED_STATE__); } catch (_) {}
    }
    if (out.length === 0) {
      const scripts = Array.from(doc.querySelectorAll("script#__NORDIC_RENDERING_CTX__, script#__PRELOADED_STATE__, script"));
      for (const sc of scripts) {
        const raw = sc.textContent || "";
        if (!raw || raw.length < 30) continue;
        let jsonTxt = "";
        if (sc.id === "__PRELOADED_STATE__" && raw.trim().startsWith("{")) {
          jsonTxt = raw.trim();
        } else if (sc.id === "__NORDIC_RENDERING_CTX__" || raw.includes("_n.ctx.r")) {
          const idx = raw.indexOf("_n.ctx.r");
          jsonTxt = extractJsonParseString(raw, idx);
          if (!jsonTxt) jsonTxt = idx >= 0 ? extractBalanced(raw, idx) : (raw.trim().startsWith("{") ? raw.trim() : "");
        } else if (raw.includes("__PRELOADED_STATE__")) {
          const idx = raw.indexOf("__PRELOADED_STATE__");
          jsonTxt = extractJsonParseString(raw, idx);
          if (!jsonTxt) jsonTxt = extractBalanced(raw, idx);
        }
        if (jsonTxt) {
          const st = parseJsonLoose(jsonTxt);
          if (st) collectFromStateObj(st);
        }
        if (out.length === 0 && raw.includes("polycard")) {
          scanRawPolycards(jsonTxt && jsonTxt.includes("polycard") ? jsonTxt : raw);
        }
        if (out.length > 0) break;
      }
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
      if (/^[2-5]$/.test(txt) && !pageUrls[txt]) {
        pageUrls[txt] = h;
      }
      if (!nextUrl && /siguiente/i.test(`${txt} ${a.getAttribute("title") || ""} ${a.getAttribute("aria-label") || ""}`)) {
        nextUrl = h;
      }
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

    const linkEl = (titleEl.tagName === "A" && titleEl.getAttribute("href"))
      ? titleEl
      : card.querySelector("a[href*='mercadolibre.com.ar']");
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
        if (frac) {
          precio = parseIntPrice(frac.textContent);
          if (precio > 0) break;
        }
      }
    }
    if (precio <= 0) continue;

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

    let imagen = "";
    const imgEl = card.querySelector("img.poly-component__picture, img.ui-search-result-image__element, img");
    if (imgEl) {
      const cand = imgEl.getAttribute("data-src") || imgEl.getAttribute("src") || "";
      if (cand.startsWith("http")) imagen = upgradeImg(cand);
    }

    const { es_tienda_oficial, vendedor, marca } = detectOfficial(card);
    seen.add(uid);
    items.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor, marca });
  }

  const { nextUrl: domNextUrl, pageUrls } = extractPagination(document);
  let nextUrl = domNextUrl;

  const visState = String(document.visibilityState || "");
  if (items.length === 0) {
    const pre = parsePreloadedState(document);
    if (pre.items.length > 0) {
      return {
        error: "",
        items: pre.items,
        isListing: true,
        cardsCount: pre.items.length,
        nextUrl: nextUrl || pre.nextUrl,
        pageUrls,
        stoppedReason: "",
        visibility: visState,
      };
    }
  }

  // Fallback JSON-LD ItemList / Product
  if (items.length === 0) {
    for (const sc of document.querySelectorAll('script[type="application/ld+json"]')) {
      try {
        const data = JSON.parse(sc.textContent || "{}");
        const nodes = [];
        const walk = (n) => {
          if (!n) return;
          if (Array.isArray(n)) n.forEach(walk);
          else if (typeof n === "object") {
            if (Array.isArray(n["@graph"])) n["@graph"].forEach(walk);
            if (Array.isArray(n.itemListElement)) n.itemListElement.forEach(walk);
            if (n.item && typeof n.item === "object") nodes.push(n.item);
            if (n["@type"] === "Product" || n.offers) nodes.push(n);
          }
        };
        walk(data);
        for (const prod of nodes) {
          const offers = Array.isArray(prod.offers) ? prod.offers[0] : (prod.offers || {});
          const rawUrl = String(offers.url || prod.url || "");
          const link = cleanLink(rawUrl);
          const titulo = String(prod.name || "").replace(/\s+/g, " ").trim();
          const precio = Math.round(Number(offers.price || prod.price || 0));
          if (!titulo || !link || !link.includes("mercadolibre.com.ar") || precio <= 0) continue;
          const mla = extractMla(link);
          const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
          if (seen.has(uid)) continue;
          seen.add(uid);
          const img = Array.isArray(prod.image) ? (prod.image[0] || "") : String(prod.image || "");
          const imagen = img && img.startsWith("http") ? img.trim() : "";
          items.push({ uid, titulo, precio, precio_lista: precio, descuento: 0, link, imagen, es_tienda_oficial: false, vendedor: "", marca: "" });
        }
      } catch (_) {}
    }
  }

  const isListing = items.length > 0;
  let stoppedReason = "";
  const curLow = (location.href || "").toLowerCase();
  if (items.length === 0 && (curLow.includes("account-verification") || curLow.includes("/login") || curLow.includes("captcha"))) {
    stoppedReason = "ML pidió verificación";
  }

  // Modo 2: Publicación individual (fallback si no había cards de listado)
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

  const bodyTxt = (document.body && document.body.innerText) ? document.body.innerText : "";
  const noResults = items.length === 0 && /no\s+encontramos\s+resultados\s+para\s+tu\s+b[úu]squeda|no\s+hay\s+publicaciones\s+que\s+coincidan/i.test(bodyTxt);
  let diag = "";
  if (items.length === 0) {
    const cleanBody = bodyTxt.replace(/\s+/g, " ").trim();
    const mainEl = document.querySelector("main, #root-app, .ui-search");
    const mainTxt = mainEl ? String(mainEl.innerText || mainEl.textContent || "").replace(/\s+/g, " ").trim() : "";
    const srcTxt = mainTxt.length >= 20 ? mainTxt : cleanBody.slice(450, 620);
    const mIdx = srcTxt.search(/no\s+encontramos|error|algo\s+sali[oó]|verificaci[oó]n|inici[áa]\s+sesi[oó]n/i);
    const snippet = (mIdx >= 0 ? srcTxt.slice(mIdx, mIdx + 70) : srcTxt.slice(0, 70)).trim();
    const vis = visState || "?";
    const htmlLen = document.documentElement ? (document.documentElement.innerHTML || "").length : 0;
    const mainHtmlLen = mainEl ? (mainEl.innerHTML || "").length : 0;
    const scFlags = (document.querySelector("script#__NORDIC_RENDERING_CTX__") ? "N" : "") + (document.querySelector("script#__PRELOADED_STATE__") ? "P" : "") + (document.querySelector('script[type="application/ld+json"]') ? "L" : "") || "0";
    const nScript = document.querySelector("script#__NORDIC_RENDERING_CTX__");
    const nTxt = nScript ? String(nScript.textContent || "") : "";
    const nLen = nTxt.length;
    const rawHtmlAll = document.documentElement ? (document.documentElement.innerHTML || "") : "";
    const nP = (rawHtmlAll.match(/polycard/g) || []).length;
    const nHead = nTxt.replace(/\s+/g, " ").trim().slice(0, 28);
    diag = `${(location.pathname || "").slice(0, 28)}|v=${vis}|c=${cards.length}|b=${bodyTxt.length}|h=${htmlLen}|mn=${mainHtmlLen}|sc=${scFlags}|nLen=${nLen}|nP=${nP}|nH=${nHead}|m=${snippet}`;
  }
  return { error: "", items, isListing, cardsCount: items.length, nextUrl, pageUrls, stoppedReason, noResults, diag, visibility: visState };
}

// Fast-path en MAIN world: lee globals vivos de V8 (_n.ctx.r, __PRELOADED_STATE__, etc.) sin necesitar hidratación del DOM
function extraerDesdeMainWorldML() {
  const out = [];
  const seen = new Set();
  let nextUrl = "";
  let source = "";

  const cleanLink = (href) => {
    if (!href) return "";
    let outUrl = String(href).trim();
    try { outUrl = new URL(outUrl, location.origin).href; } catch (_) {}
    return outUrl.split("#")[0].split("?")[0].trim();
  };
  const normUrl = (u) => {
    let rawUrl = String(u || "").trim();
    if (!rawUrl) return "";
    rawUrl = rawUrl.replace(/\\u002F/gi, "/").replace(/\\\//g, "/");
    if (/^\/\//.test(rawUrl)) return "https:" + rawUrl;
    if (!/^https?:\/\//i.test(rawUrl)) {
      if (rawUrl.startsWith("/")) return "https://www.mercadolibre.com.ar" + rawUrl;
      if (/^(?:www|articulo|producto|click1|listado)\./i.test(rawUrl) || rawUrl.includes("mercadolibre.com")) {
        return "https://" + rawUrl.replace(/^\/+/, "");
      }
    }
    return rawUrl;
  };
  const upgradeImg = (u) => {
    const s = String(u || "").trim();
    if (!s || !s.startsWith("http")) return "";
    if (!s.includes("mlstatic.com")) return s;
    return s.replace(/-[IVSENT]\.(jpg|jpeg|webp|png)(?=$|\?)/i, "-O.$1");
  };
  const extractMla = (url) => {
    const m = String(url || "").match(/\b(MLA-?\d{7,12})\b/i);
    return m ? m[1].replace("-", "").toUpperCase() : "";
  };
  const hashStr = (str) => {
    let h = 0;
    for (let i = 0; i < str.length; i++) {
      h = ((h << 5) - h) + str.charCodeAt(i);
      h |= 0;
    }
    return Math.abs(h).toString(36);
  };
  const consumeItem = (r) => {
    if (!r || typeof r !== "object") return;
    const pc = (r.polycard && typeof r.polycard === "object")
      ? r.polycard
      : (Array.isArray(r.components) ? r : null);
    let titulo = String(r.title || (pc && pc.metadata && pc.metadata.title) || "").replace(/\s+/g, " ").trim();
    const rawUrl = normUrl(r.permalink || r.url || (pc && pc.metadata && pc.metadata.url) || "");
    let precio = Number(r.price && (typeof r.price === "object" ? (r.price.amount || r.price.value) : r.price)) || 0;
    let precio_lista = Number(r.original_price && (typeof r.original_price === "object" ? (r.original_price.amount || r.original_price.value) : r.original_price)) || precio;
    let descExp = 0;
    let vendedor = String(r.official_store_name || (r.seller && r.seller.nickname) || "").trim();
    let marca = String(r.brand && (typeof r.brand === "object" ? (r.brand.text || r.brand.name) : r.brand) || "").trim();
    let es_tienda_oficial = Boolean(r.official_store_id || r.official_store_name);
    if (pc && Array.isArray(pc.components)) {
      for (const c of pc.components) {
        if (!c || typeof c !== "object") continue;
        if (!titulo && c.title && c.title.text) titulo = String(c.title.text).replace(/\s+/g, " ").trim();
        if (!marca && c.brand && c.brand.text) marca = String(c.brand.text).replace(/\s+/g, " ").trim();
        if (c.price) {
          if (!precio && c.price.current_price && c.price.current_price.value) precio = Number(c.price.current_price.value) || 0;
          if (c.price.previous_price && c.price.previous_price.value) {
            const pl = Number(c.price.previous_price.value) || 0;
            if (pl > precio_lista) precio_lista = pl;
          }
          if (!descExp && c.price.discount && Number(c.price.discount.value) > 0) descExp = Math.round(Number(c.price.discount.value));
        }
        if (c.seller && c.seller.text) {
          if (!vendedor) vendedor = String(c.seller.text).replace(/^\s*por\s+/i, "").replace(/\{icon_cockade\}/gi, "").trim();
          if (/icon_cockade|verified|oficial/i.test(JSON.stringify(c.seller))) es_tienda_oficial = true;
        }
      }
    }
    const link = cleanLink(rawUrl);
    if (!titulo || !link || precio <= 0) return;
    const mla = extractMla(link) || String(r.id || (pc && pc.metadata && pc.metadata.id) || "").toUpperCase();
    const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
    if (seen.has(uid)) return;
    seen.add(uid);
    precio = Math.round(precio);
    precio_lista = Math.max(precio, Math.round(precio_lista || precio));
    const descuento = precio_lista > precio ? Math.round(((precio_lista - precio) / precio_lista) * 100) : descExp;
    let imagen = upgradeImg(r.thumbnail || (r.pictures && r.pictures[0] && r.pictures[0].url) || "");
    if (!imagen && pc && pc.pictures && Array.isArray(pc.pictures.pictures) && pc.pictures.pictures[0]) {
      const pic0 = pc.pictures.pictures[0];
      if (pic0.id) imagen = `https://http2.mlstatic.com/D_NQ_NP_${pic0.id}-O.webp`;
      else if (pic0.url) imagen = upgradeImg(pic0.url);
    }
    out.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor, marca });
  };

  const walkRoot = (root, label, maxDepth = 12) => {
    if (!root || typeof root !== "object") return;
    const before = out.length;
    const stack = [{ node: root, depth: 0 }];
    const visited = new Set();
    let budget = 15000;
    while (stack.length > 0 && budget-- > 0) {
      const { node, depth } = stack.pop();
      if (!node || typeof node !== "object" || visited.has(node)) continue;
      visited.add(node);
      if (Array.isArray(node)) {
        if (depth < maxDepth) {
          for (let i = node.length - 1; i >= 0; i--) {
            const el = node[i];
            if (el && typeof el === "object") stack.push({ node: el, depth: depth + 1 });
          }
        }
        continue;
      }
      if (node.polycard && typeof node.polycard === "object" && Array.isArray(node.polycard.components)) {
        consumeItem(node);
      }
      if (!nextUrl && node.pagination && node.pagination.next_page && node.pagination.next_page.url) {
        nextUrl = normUrl(node.pagination.next_page.url).split("#")[0].trim();
      }
      if (!nextUrl && node.pagination && typeof node.pagination.next === "string") {
        nextUrl = normUrl(node.pagination.next).split("#")[0].trim();
      }
      if (!nextUrl && node.paging && typeof node.paging.next === "string") {
        nextUrl = normUrl(node.paging.next).split("#")[0].trim();
      }
      for (const listKey of ["results", "items", "polycards"]) {
        const arr = node[listKey];
        if (Array.isArray(arr) && arr.length > 0) {
          const f = arr[0];
          if (f && typeof f === "object" && (f.polycard || f.components || f.title || f.permalink || f.id)) {
            for (const r of arr) consumeItem(r);
          }
        }
      }
      if (depth < maxDepth) {
        const keys = Object.keys(node);
        for (let i = keys.length - 1; i >= 0; i--) {
          const val = node[keys[i]];
          if (val && typeof val === "object") stack.push({ node: val, depth: depth + 1 });
        }
      }
    }
    if (!source && out.length > before) source = label;
  };

  try {
    const candidates = [
      ["_n.ctx.r", window._n && window._n.ctx && window._n.ctx.r],
      ["_n.ctx", window._n && window._n.ctx],
      ["__PRELOADED_STATE__", window.__PRELOADED_STATE__],
      ["__INITIAL_STATE__", window.__INITIAL_STATE__],
      ["__NEXT_DATA__", window.__NEXT_DATA__],
    ];
    for (const [label, obj] of candidates) {
      if (obj && typeof obj === "object") walkRoot(obj, label, 12);
      if (out.length > 0) break;
    }
  } catch (_) {}

  return { items: out, nextUrl, cardsCount: out.length, source };
}

// Fast-path: intenta leer la siguiente página vía fetch() + DOM / __PRELOADED_STATE__
async function extraerUrlPorFetch(absUrl) {
  try {
    const resp = await fetch(absUrl, {
      credentials: "include",
      headers: { Accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" },
    });
    const finalLow = (resp.url || "").toLowerCase();
    if (finalLow.includes("account-verification") || finalLow.includes("/login") || finalLow.includes("captcha")) {
      return { blocked: true, reason: "ML pidió verificación", items: [], nextUrl: "", cardsCount: 0 };
    }
    if (!resp.ok || resp.status === 403 || resp.status === 429) {
      return { blocked: resp.status === 403 || resp.status === 429, reason: `HTTP ${resp.status}`, items: [], nextUrl: "", cardsCount: 0 };
    }
    const htmlText = await resp.text();
    if (/account-verification|suspicious_traffic|g-recaptcha|hcaptcha|cf-turnstile/i.test(htmlText) && !htmlText.includes("poly-card")) {
      return { blocked: true, reason: "ML pidió verificación", items: [], nextUrl: "", cardsCount: 0 };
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
    const upgradeImg = (u) => {
      const s = String(u || "").trim();
      return /mlstatic\.com/i.test(s) ? s.replace(/-(?:I|V|S|E|N|T)\.(webp|jpe?g)$/i, "-O.$1") : s;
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
      const vendedor = sellerTxt.replace(/^\s*por\s+/i, "").replace(/tienda oficial/i, "").trim();
      const sellerHtml = sellerEl ? sellerEl.innerHTML.toLowerCase() : "";
      const fullHtml = (el.innerHTML || "").toLowerCase();
      let isOfficial = ["poly-component__verified", "poly-verified", "verified-badge", "official-store", "official_store", "tienda oficial", "ui-search-official-store-label", "poly_verified", "icon-verified", "verified_icon"]
        .some((tok) => sellerHtml.includes(tok) || fullHtml.includes(tok));
      if (!isOfficial && sellerEl && sellerEl.querySelector("svg, use, img")) isOfficial = true;
      if (!isOfficial && el.querySelector && el.querySelector("[aria-label*='oficial' i], [aria-label*='verific' i], [class*='verified' i]")) isOfficial = true;
      return { es_tienda_oficial: isOfficial, vendedor, marca: brandTxt };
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
        if (cand.startsWith("http")) imagen = upgradeImg(cand);
      }
      const { es_tienda_oficial, vendedor, marca } = detectOfficial(card);
      seen.add(uid);
      items.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor, marca });
    }

    const pageUrls = {};
    const nextEl = doc.querySelector("li.andes-pagination__button--next a[href], a.andes-pagination__link[title*='Siguiente' i], a.andes-pagination__link[aria-label*='Siguiente' i], a.andes-pagination__link[rel='next'], a[rel='next']");
    let nextUrl = nextEl ? (nextEl.getAttribute("href") || "").split("#")[0].trim() : "";
    for (const a of doc.querySelectorAll(".andes-pagination a[href], nav[aria-label*='Pagin' i] a[href], a[href*='_Desde_']")) {
      const h = (a.getAttribute("href") || "").split("#")[0].trim();
      if (!h || h.startsWith("javascript:")) continue;
      const txt = (a.textContent || "").trim();
      if (/^[2-5]$/.test(txt) && !pageUrls[txt]) pageUrls[txt] = h;
      if (!nextUrl && /siguiente/i.test(`${txt} ${a.getAttribute("title") || ""} ${a.getAttribute("aria-label") || ""}`)) nextUrl = h;
    }

    if (items.length === 0) {
      const extractBalanced = (raw, anchorIdx) => {
        const start = raw.indexOf("{", anchorIdx);
        if (start < 0) return "";
        let depth = 0, inStr = false, esc = false;
        for (let i = start; i < raw.length; i++) {
          const ch = raw[i];
          if (inStr) {
            if (esc) esc = false;
            else if (ch === "\\") esc = true;
            else if (ch === "\"") inStr = false;
          } else {
            if (ch === "\"") inStr = true;
            else if (ch === "{") depth++;
            else if (ch === "}") { depth--; if (depth === 0) return raw.slice(start, i + 1); }
          }
        }
        return "";
      };
      const normUrl = (u) => {
        let rawUrl = String(u || "").trim();
        if (!rawUrl) return "";
        rawUrl = rawUrl.replace(/\\u002F/gi, "/").replace(/\\\//g, "/");
        if (/^\/\//.test(rawUrl)) return "https:" + rawUrl;
        if (!/^https?:\/\//i.test(rawUrl)) {
          if (rawUrl.startsWith("/")) return "https://www.mercadolibre.com.ar" + rawUrl;
          if (/^(?:www|articulo|producto|click1|listado)\./i.test(rawUrl) || rawUrl.includes("mercadolibre.com")) {
            return "https://" + rawUrl.replace(/^\/+/, "");
          }
        }
        return rawUrl;
      };
      const parseJsonLoose = (txt) => {
        if (!txt) return null;
        try { return JSON.parse(txt); } catch (_) {}
        try {
          const fixed = txt
            .replace(/:\s*undefined\b/g, ":null")
            .replace(/\\x3c/gi, "<")
            .replace(/\\x3e/gi, ">")
            .replace(/\\x26/gi, "&")
            .replace(/\\u002F/gi, "/")
            .replace(/,\s*([}\]])/g, "$1");
          return JSON.parse(fixed);
        } catch (_) { return null; }
      };
      const extractJsonParseString = (raw, anchorIdx) => {
        const jpIdx = raw.indexOf("JSON.parse(", anchorIdx >= 0 ? anchorIdx : 0);
        if (jpIdx < 0 || (anchorIdx >= 0 && jpIdx - anchorIdx > 80)) return "";
        let qIdx = jpIdx + 11;
        while (qIdx < raw.length && /\s/.test(raw[qIdx])) qIdx++;
        const quote = raw[qIdx];
        if (quote !== "\"" && quote !== "'") return "";
        let i = qIdx + 1, esc = false;
        for (; i < raw.length; i++) {
          const ch = raw[i];
          if (esc) esc = false;
          else if (ch === "\\") esc = true;
          else if (ch === quote) break;
        }
        if (i >= raw.length) return "";
        const lit = raw.slice(qIdx, i + 1);
        if (quote === "\"") {
          try { return JSON.parse(lit); } catch (_) { return ""; }
        }
        return lit.slice(1, -1)
          .replace(/\\'/g, "'")
          .replace(/\\"/g, "\"")
          .replace(/\\n/g, "\n")
          .replace(/\\r/g, "\r")
          .replace(/\\t/g, "\t")
          .replace(/\\x([0-9a-fA-F]{2})/g, (_, h) => String.fromCharCode(parseInt(h, 16)))
          .replace(/\\u([0-9a-fA-F]{4})/g, (_, h) => String.fromCharCode(parseInt(h, 16)))
          .replace(/\\\\/g, "\\");
      };
      const consumeResultItem = (r) => {
        if (!r || typeof r !== "object") return;
        const pc = (r.polycard && typeof r.polycard === "object")
          ? r.polycard
          : (Array.isArray(r.components) ? r : null);
        let titulo = String(r.title || (pc && pc.metadata && pc.metadata.title) || "").replace(/\s+/g, " ").trim();
        const rawUrl = normUrl(r.permalink || r.url || (pc && pc.metadata && pc.metadata.url) || "");
        let precio = Number(r.price && (typeof r.price === "object" ? (r.price.amount || r.price.value) : r.price)) || 0;
        let precio_lista = Number(r.original_price && (typeof r.original_price === "object" ? (r.original_price.amount || r.original_price.value) : r.original_price)) || precio;
        let descExp = 0;
        let vendedor = String(r.official_store_name || (r.seller && r.seller.nickname) || "").trim();
        let marca = String(r.brand && (typeof r.brand === "object" ? (r.brand.text || r.brand.name) : r.brand) || "").trim();
        let es_tienda_oficial = Boolean(r.official_store_id || r.official_store_name);
        if (pc && Array.isArray(pc.components)) {
          for (const c of pc.components) {
            if (!c || typeof c !== "object") continue;
            if (!titulo && c.title && c.title.text) titulo = String(c.title.text).replace(/\s+/g, " ").trim();
            if (!marca && c.brand && c.brand.text) marca = String(c.brand.text).replace(/\s+/g, " ").trim();
            if (c.price) {
              if (!precio && c.price.current_price && c.price.current_price.value) {
                precio = Number(c.price.current_price.value) || 0;
              }
              if (c.price.previous_price && c.price.previous_price.value) {
                const pl = Number(c.price.previous_price.value) || 0;
                if (pl > precio_lista) precio_lista = pl;
              }
              if (!descExp && c.price.discount && Number(c.price.discount.value) > 0) {
                descExp = Math.round(Number(c.price.discount.value));
              }
            }
            if (c.seller && c.seller.text) {
              if (!vendedor) vendedor = String(c.seller.text).replace(/^\s*por\s+/i, "").replace(/\{icon_cockade\}/gi, "").trim();
              if (/icon_cockade|verified|oficial/i.test(JSON.stringify(c.seller))) es_tienda_oficial = true;
            }
          }
        }
        const link = cleanLink(rawUrl);
        if (!titulo || !link || precio <= 0) return;
        const mla = extractMla(link) || String(r.id || (pc && pc.metadata && pc.metadata.id) || "").toUpperCase();
        const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
        if (seen.has(uid)) return;
        precio = Math.round(precio);
        precio_lista = Math.max(precio, Math.round(precio_lista || precio));
        const descuento = precio_lista > precio ? Math.round(((precio_lista - precio) / precio_lista) * 100) : descExp;
        let imagen = upgradeImg(r.thumbnail || (r.pictures && r.pictures[0] && r.pictures[0].url) || "");
        if (!imagen && pc && pc.pictures && Array.isArray(pc.pictures.pictures) && pc.pictures.pictures[0]) {
          const pic0 = pc.pictures.pictures[0];
          if (pic0.id) imagen = `https://http2.mlstatic.com/D_NQ_NP_${pic0.id}-O.webp`;
          else if (pic0.url) imagen = upgradeImg(pic0.url);
        }
        seen.add(uid);
        items.push({ uid, titulo, precio, precio_lista, descuento, link, imagen, es_tienda_oficial, vendedor, marca });
      };
      const collectFromStateObj = (root, maxDepth = 12) => {
        if (!root || typeof root !== "object") return;
        const stack = [{ node: root, depth: 0 }];
        const visited = new Set();
        let budget = 15000;
        while (stack.length > 0 && budget-- > 0) {
          const { node, depth } = stack.pop();
          if (!node || typeof node !== "object" || visited.has(node)) continue;
          visited.add(node);
          if (Array.isArray(node)) {
            if (depth < maxDepth) {
              for (let i = node.length - 1; i >= 0; i--) {
                const el = node[i];
                if (el && typeof el === "object") stack.push({ node: el, depth: depth + 1 });
              }
            }
            continue;
          }
          if (node.polycard && typeof node.polycard === "object" && Array.isArray(node.polycard.components)) {
            consumeResultItem(node);
          }
          if (!nextUrl && node.pagination && node.pagination.next_page && node.pagination.next_page.url) {
            nextUrl = normUrl(node.pagination.next_page.url).split("#")[0].trim();
          }
          if (!nextUrl && node.pagination && typeof node.pagination.next === "string") {
            nextUrl = normUrl(node.pagination.next).split("#")[0].trim();
          }
          if (!nextUrl && node.paging && typeof node.paging.next === "string") {
            nextUrl = normUrl(node.paging.next).split("#")[0].trim();
          }
          for (const listKey of ["results", "items", "polycards"]) {
            const arr = node[listKey];
            if (Array.isArray(arr) && arr.length > 0) {
              const f = arr[0];
              if (f && typeof f === "object" && (f.polycard || f.components || f.title || f.permalink || f.id)) {
                for (const r of arr) consumeResultItem(r);
              }
            }
          }
          if (depth < maxDepth) {
            const keys = Object.keys(node);
            for (let i = keys.length - 1; i >= 0; i--) {
              const val = node[keys[i]];
              if (val && typeof val === "object") stack.push({ node: val, depth: depth + 1 });
            }
          }
        }
      };
      const scanRawPolycards = (raw) => {
        if (!raw || raw.length < 40) return;
        let matches = Array.from(raw.matchAll(/"polycard"\s*:\s*\{/g));
        if (matches.length === 0 && /\\"polycard\\"\s*:\s*\{/.test(raw)) {
          const unesc = raw.replace(/\\"/g, "\"").replace(/\\\\/g, "\\");
          matches = Array.from(unesc.matchAll(/"polycard"\s*:\s*\{/g));
          raw = unesc;
        }
        for (const m of matches) {
          const slice = extractBalanced(raw, m.index + m[0].length - 1);
          if (!slice) continue;
          const pc = parseJsonLoose(slice);
          if (pc && typeof pc === "object" && Array.isArray(pc.components)) {
            consumeResultItem({ polycard: pc });
          }
        }
        if (!nextUrl) {
          const mn = raw.match(/"next_page"\s*:\s*\{[^}]{0,300}?"url"\s*:\s*"([^"]+)"/i);
          if (mn) nextUrl = normUrl(mn[1]).split("#")[0].trim();
        }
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
          jsonTxt = extractJsonParseString(raw, idx);
          if (!jsonTxt) jsonTxt = idx >= 0 ? extractBalanced(raw, idx) : (raw.trim().startsWith("{") ? raw.trim() : "");
        } else if (raw.includes("__PRELOADED_STATE__")) {
          const idx = raw.indexOf("__PRELOADED_STATE__");
          jsonTxt = extractJsonParseString(raw, idx);
          if (!jsonTxt) jsonTxt = extractBalanced(raw, idx);
        }
        if (jsonTxt) {
          const st = parseJsonLoose(jsonTxt);
          if (st) collectFromStateObj(st);
        }
        if (items.length === 0 && raw.includes("polycard")) {
          scanRawPolycards(jsonTxt && jsonTxt.includes("polycard") ? jsonTxt : raw);
        }
        if (items.length > 0) break;
      }
      if (items.length === 0 && htmlText.includes("polycard")) {
        scanRawPolycards(htmlText);
      }
    }

    // Fallback JSON-LD ItemList / Product
    if (items.length === 0) {
      for (const sc of doc.querySelectorAll('script[type="application/ld+json"]')) {
        try {
          const data = JSON.parse(sc.textContent || "{}");
          const nodes = [];
          const walk = (n) => {
            if (!n) return;
            if (Array.isArray(n)) n.forEach(walk);
            else if (typeof n === "object") {
              if (Array.isArray(n["@graph"])) n["@graph"].forEach(walk);
              if (Array.isArray(n.itemListElement)) n.itemListElement.forEach(walk);
              if (n.item && typeof n.item === "object") nodes.push(n.item);
              if (n["@type"] === "Product" || n.offers) nodes.push(n);
            }
          };
          walk(data);
          for (const prod of nodes) {
            const offers = Array.isArray(prod.offers) ? prod.offers[0] : (prod.offers || {});
            const rawUrl = String(offers.url || prod.url || "");
            const link = cleanLink(rawUrl);
            const titulo = String(prod.name || "").replace(/\s+/g, " ").trim();
            const precio = Math.round(Number(offers.price || prod.price || 0));
            if (!titulo || !link || !link.includes("mercadolibre.com.ar") || precio <= 0) continue;
            const mla = extractMla(link);
            const uid = mla ? `ML_${mla}` : `ML_${hashStr(titulo.toLowerCase())}`;
            if (seen.has(uid)) continue;
            seen.add(uid);
            const img = Array.isArray(prod.image) ? (prod.image[0] || "") : String(prod.image || "");
            const imagen = img && img.startsWith("http") ? img.trim() : "";
            items.push({ uid, titulo, precio, precio_lista: precio, descuento: 0, link, imagen, es_tienda_oficial: false, vendedor: "", marca: "" });
          }
        } catch (_) {}
      }
    }

    return { blocked: false, reason: "", items, nextUrl, pageUrls, cardsCount: items.length };
  } catch (_) {
    return { blocked: false, reason: "error de red", items: [], nextUrl: "", pageUrls: {}, cardsCount: 0 };
  }
}

function isSentRecently(uid) {
  const rec = vistosMap[uid];
  return Boolean(rec && rec.exp && rec.exp > Date.now());
}

function applyFiltersAndRender() {
  const presetKey = els.presetSelect.value;
  const preset = PRESETS[presetKey] || PRESETS.auto;
  const precioMax = parseInt(els.precioMaxInput.value, 10) || 0;
  const soloBot = els.soloBotCheck.checked;
  const soloOficial = els.soloOficialCheck.checked;
  const soloNuevos = els.soloNuevosCheck ? els.soloNuevosCheck.checked : false;
  const excluirBasura = els.excluirBasuraCheck.checked;
  const kwRaw = (els.keywordInput.value || "").trim().toLowerCase();
  const kwTerms = kwRaw ? kwRaw.split(/\s+/).filter(Boolean) : [];

  const exclList = excluirBasura ? [...EXCLUIR_BASE, ...(preset.excluirExtra || [])] : [];

  const esColPreset = ["funko", "banpresto", "mcfarlane", "blokees", "minico", "lafavjuguetes"].includes(presetKey);
  filteredItems = rawItems
    .map((it) => ({ ...it, _regla: evaluarReglasBot(it) }))
    .filter((it) => {
      const tLow = it.titulo.toLowerCase();
      if (precioMax > 0 && it.precio > precioMax) return false;
      if (soloOficial && !it.es_tienda_oficial) return false;
      if (soloNuevos && isSentRecently(it.uid)) return false;
      if (soloBot && !it._regla) return false;
      if (excluirBasura && esColPreset && EXCLUIR_COL_RE.test(it.titulo)) return false;
      if (exclList.some((bad) => tLow.includes(bad))) return false;
      if (preset.incluir.length > 0 && !preset.incluir.some((inc) => tLow.includes(inc))) return false;
      if (kwTerms.length > 0 && !kwTerms.every((k) => tLow.includes(k))) return false;
      return true;
    });

  filteredItems.sort((a, b) => a.precio - b.precio);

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
    els.resultsList.innerHTML = `<div class="empty-msg">No hay publicaciones que coincidan con las reglas.<br/>Destildá <b>Solo reglas del bot 🎯</b> si querés ver toda la página.</div>`;
    updateButtons();
    return;
  }

  els.resultsList.innerHTML = filteredItems.map((it) => {
    const checked = selectedUids.has(it.uid) ? "checked" : "";
    const sent = isSentRecently(it.uid);
    const oldHtml = it.precio_lista > it.precio
      ? `<span class="price-old">${pesos(it.precio_lista)}</span><span class="badge-off">-${it.descuento}%</span>`
      : "";
    const ruleBadge = it._regla ? `<span class="badge-rule">🎯 ${escapeHtml(it._regla)}</span>` : "";
    const sellerClean = cleanSellerDisplay(it.vendedor);
    const sellerBadge = it.es_tienda_oficial
      ? `<span class="badge-oficial">✔ Oficial</span>${sellerClean ? ` <span>${escapeHtml(sellerClean)}</span>` : ""}`
      : `<span>${escapeHtml(sellerClean || "Vendedor común")}</span>`;
    const sentBadge = sent ? `<span class="badge-sent">Ya enviado (48h)</span>` : "";
    const refOk = hasAffiliate(it);
    const refBadge = refOk
      ? `<span class="badge-ref">💰 Ref OK</span>`
      : `<span class="badge-noref">⚠️ Sin ref</span>`;
    const thumbHtml = it.imagen
      ? `<img class="thumb" src="${escapeHtml(it.imagen)}" alt="" loading="lazy" />`
      : `<div class="thumb"></div>`;
    const affBtnClass = it._affLink ? "btn-aff-one has-link" : "btn-aff-one";

    return `
      <div class="card${sent ? " sent" : ""}" data-uid="${escapeHtml(it.uid)}">
        <input type="checkbox" class="item-check" data-uid="${escapeHtml(it.uid)}" ${checked} />
        ${thumbHtml}
        <div class="card-body">
          <a class="card-title" href="${escapeHtml(it.link)}" target="_blank" rel="noopener" title="Abrir en pestaña nueva (2º plano, sin cerrar la extensión)">${escapeHtml(it.titulo)}</a>
          <div class="card-price">
            <span class="price-now">${pesos(it.precio)}</span>
            ${oldHtml}
          </div>
          <div class="card-meta">
            ${ruleBadge}
            ${sellerBadge}
            ${refBadge}
            ${sentBadge}
          </div>
        </div>
        <div class="card-actions">
          <button class="${affBtnClass}" data-uid="${escapeHtml(it.uid)}" title="Pegar link corto de afiliado ML (/sec/... o meli.la/...)">🔗</button>
          <button class="btn-copy-one" data-uid="${escapeHtml(it.uid)}" title="Copiar Listo para X">📋</button>
        </div>
      </div>
    `;
  }).join("");

  els.resultsList.querySelectorAll(".card-title").forEach((a) => {
    a.addEventListener("click", (e) => {
      if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      const url = a.getAttribute("href");
      if (!url || typeof chrome === "undefined" || !chrome.tabs || !chrome.tabs.create) return;
      e.preventDefault();
      chrome.tabs.create({ url, active: false });
      setStatus("🔗 Abierto en pestaña nueva (en 2º plano).", "info");
    });
  });

  els.resultsList.querySelectorAll(".item-check").forEach((cb) => {
    cb.addEventListener("change", () => {
      const uid = cb.dataset.uid;
      if (cb.checked) selectedUids.add(uid);
      else selectedUids.delete(uid);
      updateButtons();
    });
  });

  els.resultsList.querySelectorAll(".btn-aff-one").forEach((btn) => {
    btn.addEventListener("click", () => {
      const uid = btn.dataset.uid;
      const item = rawItems.find((i) => i.uid === uid);
      if (!item) return;
      const input = window.prompt(
        "Pegá tu link corto de afiliado ML (mercadolibre.com/sec/... o meli.la/...):",
        item._affLink || ""
      );
      if (input === null) return;
      const limpio = input.trim();
      if (limpio && !/^https?:\/\//i.test(limpio)) {
        setStatus("El link de afiliado debe empezar con https://", "err");
        return;
      }
      item._affLink = limpio;
      const fItem = filteredItems.find((i) => i.uid === uid);
      if (fItem) fItem._affLink = limpio;
      renderList();
      setStatus(limpio ? "✅ Link de afiliado guardado para esta publicación." : "Link de afiliado quitado de esta publicación.", "ok");
    });
  });

  els.resultsList.querySelectorAll(".btn-copy-one").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const item = filteredItems.find((i) => i.uid === btn.dataset.uid);
      if (!item) return;
      if (affConfig.autoSec && !item._affLink) {
        setStatus("Generando link de afiliado ML...", "info");
      }
      await prepararLinksAfiliado([item]);
      if (!ensureAffiliateAllowed([item])) return;
      try {
        await navigator.clipboard.writeText(buildTextForX(item));
        const suf = item._affLink ? " (con link /sec/...)" : (affConfig.mattWord || affConfig.mattTool ? " (con matt_word/matt_tool)" : "");
        setStatus(`Copiado para X${suf}: ${item.titulo.slice(0, 38)}...`, "ok");
      } catch (e) {
        setStatus("No se pudo copiar al portapapeles.", "err");
      }
    });
  });

  updateButtons();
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
      chrome.tabs.onUpdated.removeListener(onUpd);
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

async function esperarCardsEnDOM(maxMs = 4500) {
  const tieneContenido = () => Boolean(
    document.querySelector(".poly-card, li.ui-search-layout__item, div.ui-search-result__wrapper, h1.ui-pdp-title")
    || (location.href || "").toLowerCase().includes("account-verification")
    || (location.href || "").toLowerCase().includes("/login")
  );
  if (tieneContenido()) return true;
  const fin = Date.now() + maxMs;
  while (Date.now() < fin) {
    await new Promise((r) => setTimeout(r, 300));
    if (tieneContenido()) return true;
  }
  return false;
}

async function scanActiveTab(autoPreset = false, maxPaginas = 1, forceRefresh = false) {
  const limitPages = Math.max(1, Math.min(4, Number(maxPaginas) || 1));
  setStatus(limitPages > 1 ? `Leyendo hasta ${limitPages} págs en 2º plano...` : "");
  els.counterLabel.textContent = limitPages > 1 ? `Leyendo pág 1/${limitPages}...` : "Leyendo página...";
  if (els.scan4Btn) els.scan4Btn.disabled = true;
  if (els.reloadBtn) els.reloadBtn.disabled = true;

  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab || !tab.id) {
      els.resultsList.innerHTML = `<div class="empty-msg">No se encontró una pestaña activa.</div>`;
      return;
    }
    const baseUrl = String(tab.url || "").split("#")[0];
    activeScanKey = baseUrl;

    if (autoPreset) {
      const detected = detectPresetFromUrl(baseUrl);
      els.presetSelect.value = detected;
      applyPresetInputs(detected);
    }

    if (!baseUrl.toLowerCase().includes("mercadolibre.com.ar")) {
      rawItems = [];
      filteredItems = [];
      els.counterLabel.textContent = "Fuera de Mercado Libre";
      els.resultsList.innerHTML = `<div class="empty-msg">Abrí una búsqueda en <b>mercadolibre.com.ar</b> o usá los botones de arriba.</div>`;
      updateButtons();
      return;
    }

    // Delegar al service worker background.js (evita abrir pestañas en tu ventana y cerrar el popup)
    let resp = null;
    try {
      resp = await chrome.runtime.sendMessage({
        action: "SCAN_4_PAGES",
        tabId: tab.id,
        baseUrl,
        limitPages,
        forceRefresh,
      });
    } catch (swErr) {
      resp = { ok: false, error: swErr && swErr.message ? swErr.message : String(swErr) };
    }

    if (resp && resp.ok && Array.isArray(resp.items)) {
      rawItems = resp.items;
      selectedUids.clear();
      applyFiltersAndRender();

      const noEnviados = filteredItems.filter((i) => !isSentRecently(i.uid));
      if (noEnviados.length > 0 && noEnviados.length <= 5) {
        noEnviados.forEach((i) => selectedUids.add(i.uid));
        renderList();
      }

      if (limitPages > 1) {
        const tagCache = resp.fromCache ? " (caché rápido)" : "";
        if (resp.stoppedReason) {
          setStatus(`Leídas ${resp.pagesRead} pág(s) (${rawItems.length} pubs)${tagCache}. Corte: ${resp.stoppedReason}.`, "info");
        } else {
          setStatus(`✅ Leídas ${resp.pagesRead} pág(s) (${rawItems.length} publicaciones únicas)${tagCache}.`, "ok");
        }
      }
      return;
    }

    // Fallback directo 1 página si el service worker no respondió o falló
    const res = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: extraerDePaginaML,
    });
    const payload = res && res[0] ? res[0].result : null;
    if (!payload || payload.error) {
      rawItems = [];
      filteredItems = [];
      els.counterLabel.textContent = "Fuera de Mercado Libre";
      els.resultsList.innerHTML = `<div class="empty-msg">${escapeHtml((resp && resp.error) || (payload && payload.error) || "Abrí una búsqueda en mercadolibre.com.ar o usá los botones de arriba.")}</div>`;
      updateButtons();
      return;
    }
    rawItems = payload.items || [];
    selectedUids.clear();
    applyFiltersAndRender();
    setStatus(`Leída pág 1 (${rawItems.length} pubs) — modo directo.`, "info");
  } catch (err) {
    rawItems = [];
    filteredItems = [];
    const detalle = err && err.message ? err.message : String(err || "");
    els.counterLabel.textContent = "No se pudo leer la pestaña";
    els.resultsList.innerHTML = `<div class="empty-msg">Abrí una página normal de <b>mercadolibre.com.ar</b> y probá de nuevo.${detalle ? `<br/><small style="color:#94a3b8;">${escapeHtml(detalle.slice(0, 140))}</small>` : ""}</div>`;
    updateButtons();
  } finally {
    if (els.scan4Btn) els.scan4Btn.disabled = false;
    if (els.reloadBtn) els.reloadBtn.disabled = false;
  }
}

async function sendOneToTelegram(item) {
  const base = `https://api.telegram.org/bot${tgConfig.token}`;
  const captionHtml = buildTelegramHtml(item);
  // <pre> habilita el botón nativo de copiar en 1 clic en Telegram (igual que tiendas.py)
  const listoX = `📋 <b>Listo para X:</b>\n<pre>${escapeHtml(buildTextForX(item))}</pre>`;
  const topicId = resolveTopicIdForSend(item);
  const topicPatch = topicId ? { message_thread_id: topicId } : {};

  const postTg = async (endpoint, bodyObj, maxRetries = 2) => {
    let lastResp = null;
    for (let attempt = 0; attempt <= maxRetries; attempt++) {
      const r = await fetch(`${base}/${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(bodyObj),
      });
      lastResp = r;
      if (r.status !== 429 || attempt === maxRetries) {
        return r;
      }
      let retrySec = 5;
      try {
        const j = await r.json();
        retrySec = Math.min(35, Math.max(2, Number((j && j.parameters && j.parameters.retry_after) || 5) + 1));
      } catch (_) {}
      await new Promise((res) => setTimeout(res, retrySec * 1000));
    }
    return lastResp;
  };

  let ok = false;
  if (item.imagen) {
    try {
      const r = await postTg("sendPhoto", {
        chat_id: tgConfig.chatId,
        photo: item.imagen,
        caption: captionHtml.slice(0, 1024),
        parse_mode: "HTML",
        ...topicPatch,
      });
      ok = Boolean(r && r.ok);
    } catch (_) {
      ok = false;
    }
  }

  if (!ok) {
    const r = await postTg("sendMessage", {
      chat_id: tgConfig.chatId,
      text: captionHtml,
      parse_mode: "HTML",
      disable_web_page_preview: false,
      ...topicPatch,
    });
    if (!r || !r.ok) {
      const status = r ? r.status : 0;
      const errTxt = r ? await r.text().catch(() => "") : "sin respuesta";
      throw new Error(`HTTP ${status} ${errTxt.slice(0, 120)}`);
    }
  }

  const rListo = await postTg("sendMessage", {
    chat_id: tgConfig.chatId,
    text: listoX,
    parse_mode: "HTML",
    disable_web_page_preview: true,
    ...topicPatch,
  });
  if (!rListo || !rListo.ok) {
    const status = rListo ? rListo.status : 0;
    const errTxt = rListo ? await rListo.text().catch(() => "") : "sin respuesta";
    throw new Error(`HTTP ${status} ${errTxt.slice(0, 120)}`);
  }
  return true;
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

  let affSummary = { secCount: 0, paramCount: 0, reason: "skipped" };
  if (affConfig.autoSec) {
    setStatus(`Generando link(s) de afiliado ML (${chosen.length})...`, "info");
  }
  affSummary = await prepararLinksAfiliado(chosen);

  if (!ensureAffiliateAllowed(chosen)) {
    updateButtons();
    return;
  }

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
  } else if (affSummary.secCount > 0) {
    setStatus(`✅ Enviadas ${okCount} oferta(s) a Telegram con link oficial (/sec/...).`, "ok");
  } else if (affSummary.paramCount > 0) {
    setStatus(`⚠️ Auto /sec/ falló (${affSummary.reason}) — enviadas ${okCount} con matt_word.`, "info");
  } else {
    setStatus(`✅ Enviadas ${okCount} oferta(s) a Telegram con Listo para X.`, "ok");
  }
}

async function handleCopySelected() {
  const chosen = filteredItems.filter((i) => selectedUids.has(i.uid));
  if (chosen.length === 0) return;
  if (affConfig.autoSec) {
    setStatus(`Generando link(s) de afiliado ML (${chosen.length})...`, "info");
  }
  const affSummary = await prepararLinksAfiliado(chosen);
  if (!ensureAffiliateAllowed(chosen)) return;
  const text = chosen.map(buildTextForX).join("\n\n");
  try {
    await navigator.clipboard.writeText(text);
    const suf = affSummary.secCount > 0
      ? " (con link oficial /sec/...)"
      : (affSummary.paramCount > 0 ? ` (matt_word; auto /sec/: ${affSummary.reason})` : "");
    setStatus(`✅ Copiadas ${chosen.length} oferta(s)${suf} en formato Listo para X.`, "ok");
  } catch (_) {
    setStatus("No se pudo copiar al portapapeles.", "err");
  }
}

const DEFAULT_AUTO_ML_URLS = [
  "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/banpresto_OrderId_PRICE_PriceRange_0-39999_NoIndex_True_SHIPPING*ORIGIN_10215068#applied_filter_id%3DITEM_CONDITION%26applied_filter_name%3DCondici%C3%B3n%26applied_filter_order%3D7%26applied_value_id%3D2230284%26applied_value_name%3DNuevo%26applied_value_order%3D1%26applied_value_results%3D294%26is_custom%3Dfalse",
  "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/funko-pop_OrderId_PRICE_PriceRange_6000-18600_NoIndex_True",
  "https://listado.mercadolibre.com.ar/juegos-juguetes/munecos-munecas/figuras-accion/nuevo/mcfarlane_OrderId_PRICE_PriceRange_10000-29999_NoIndex_True",
  "https://listado.mercadolibre.com.ar/electronica-audio-video/televisores/nuevo/smart-tv-4k_OrderId_PRICE_PriceRange_180000-2100000_NoIndex_True",
  "https://listado.mercadolibre.com.ar/electrodomesticos/climatizacion/aires-acondicionados/split/nuevo/aire-acondicionado-split-inverter_OrderId_PRICE_PriceRange_250000-1349999_NoIndex_True",
].join("\n");

let autoMlConfig = {
  urls: DEFAULT_AUTO_ML_URLS,
  pages: 4,
  interval: 0,
  soloBot: true,
  soloOficial: false,
  autoSend: false,
};

function parseMlHtmlInPopup(htmlText, pageUrl) {
  const items = [];
  const seen = new Set();
  const rawHtml = String(htmlText || "");
  const doc = (typeof DOMParser !== "undefined")
    ? new DOMParser().parseFromString(rawHtml, "text/html")
    : null;

  const parseIntPrice = (txt) => {
    const d = String(txt || "").replace(/[^\d]/g, "");
    return d ? parseInt(d, 10) : 0;
  };
  const cleanLink = (href) => {
    if (!href) return "";
    let out = href;
    try { out = new URL(href, pageUrl).href; } catch (_) {}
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
  const upgradeImg = (u) => {
    const s = String(u || "").trim();
    return /mlstatic\.com/i.test(s) ? s.replace(/-(?:I|V|S|E|N|T)\.(webp|jpe?g)$/i, "-O.$1") : s;
  };
  const pushItem = (it) => {
    if (!it || !it.titulo || !it.link || !it.link.includes("mercadolibre.com.ar") || !(it.precio > 0)) return;
    const mla = extractMla(it.link) || String(it.uid || "").replace(/^ML_/, "") || hashStr(it.titulo.toLowerCase());
    const key = `ML_${mla}`;
    if (seen.has(key)) return;
    seen.add(key);
    const p = Math.round(it.precio);
    const pl = Math.max(p, Math.round(it.precio_lista || p));
    const desc = pl > p ? Math.round(((pl - p) / pl) * 100) : Math.max(0, Math.round(Number(it.descuento) || 0));
    items.push({
      uid: key,
      titulo: String(it.titulo).replace(/\s+/g, " ").trim(),
      precio: p,
      precio_lista: pl,
      descuento: desc,
      link: cleanLink(it.link),
      imagen: it.imagen && String(it.imagen).startsWith("http") ? upgradeImg(it.imagen) : "",
      vendedor: String(it.vendedor || "").trim(),
      marca: String(it.marca || "").trim(),
      es_tienda_oficial: Boolean(it.es_tienda_oficial),
    });
  };

  let cardsCount = 0;
  let nextUrl = "";

  // 1) DOM estándar (.poly-card / ui-search)
  if (doc) {
    const cards = doc.querySelectorAll(".poly-card, li.ui-search-layout__item, div.ui-search-result__wrapper");
    cardsCount = cards.length;
    for (const card of cards) {
      const titleEl = card.querySelector("a.poly-component__title, .poly-component__title, h2.ui-search-item__title, h3.poly-component__title-wrapper a, h3 a, a.ui-search-link");
      if (!titleEl) continue;
      const linkEl = (titleEl.tagName === "A" && titleEl.getAttribute("href"))
        ? titleEl
        : card.querySelector("a.poly-component__title[href], a.ui-search-link[href], a[href*='mercadolibre.com.ar']");
      if (!linkEl) continue;
      const titulo = (titleEl.textContent || "").replace(/\s+/g, " ").trim();
      const link = cleanLink(linkEl.getAttribute("href") || "");
      if (!titulo || !link || !link.includes("mercadolibre.com.ar")) continue;

      const curPriceEl = card.querySelector(".poly-price__current .andes-money-amount__fraction, .ui-search-price__second-line .andes-money-amount__fraction");
      let precio = curPriceEl ? parseIntPrice(curPriceEl.textContent) : 0;
      if (precio <= 0) {
        for (const amt of card.querySelectorAll(".andes-money-amount")) {
          if (amt.closest("[class*='installment'], [class*='cuota'], [class*='previous'], [class*='discount'], [class*='tax'], [class*='impuesto'], s")) continue;
          const frac = amt.querySelector(".andes-money-amount__fraction");
          if (frac) {
            precio = parseIntPrice(frac.textContent);
            if (precio > 0) break;
          }
        }
      }
      if (precio <= 0) continue;

      const prevPriceEl = card.querySelector(".andes-money-amount--previous .andes-money-amount__fraction, s .andes-money-amount__fraction");
      const precioLista = prevPriceEl ? parseIntPrice(prevPriceEl.textContent) : precio;
      let descuento = 0;
      if (precioLista <= precio) {
        const discEl = card.querySelector(".andes-money-amount__discount, .poly-price__disc_label");
        if (discEl) {
          const md = (discEl.textContent || "").match(/(\d+)\s*%/);
          if (md) descuento = parseInt(md[1], 10);
        }
      }

      const imgEl = card.querySelector("img.poly-component__picture, img.ui-search-result-image__element, img");
      const imagen = imgEl ? (imgEl.getAttribute("data-src") || imgEl.getAttribute("src") || "") : "";
      const sellerEl = card.querySelector(".poly-component__seller, .ui-search-official-store-label");
      const sellerHtml = sellerEl ? sellerEl.innerHTML.toLowerCase() : "";
      const cardHtml = (card.innerHTML || "").toLowerCase();
      const vendedor = sellerEl ? (sellerEl.textContent || "").replace(/^\s*por\s+/i, "").replace(/tienda oficial/i, "").trim() : "";
      const esOficial = ["poly-component__verified", "official-store", "tienda oficial", "ui-search-official-store-label", "icon-verified"].some((k) => sellerHtml.includes(k) || cardHtml.includes(k));

      pushItem({ titulo, precio, precio_lista: precioLista, descuento, link, imagen, vendedor, es_tienda_oficial: esOficial });
    }

    const nextEl = doc.querySelector("li.andes-pagination__button--next a[href], a[title='Siguiente'][href]");
    if (nextEl) {
      nextUrl = nextEl.getAttribute("href") || "";
      try { nextUrl = new URL(nextUrl, pageUrl).href; } catch (_) {}
    }
  }

  // 2) Fallback Nordic (_n.ctx.r) + __PRELOADED_STATE__ + JSON-LD (para Container_mkp y páginas SSR/hidratadas)
  const extractBalancedJson = (src, anchorIdx) => {
    const start = src.indexOf("{", anchorIdx);
    if (start < 0) return "";
    let depth = 0, inStr = false, esc = false;
    for (let i = start; i < src.length; i++) {
      const ch = src[i];
      if (inStr) {
        if (esc) esc = false;
        else if (ch === "\\") esc = true;
        else if (ch === '"') inStr = false;
      } else {
        if (ch === '"') inStr = true;
        else if (ch === "{") depth++;
        else if (ch === "}") {
          depth--;
          if (depth === 0) return src.slice(start, i + 1);
        }
      }
    }
    return "";
  };

  const normUrl = (u) => {
    let rawUrl = String(u || "").trim();
    if (!rawUrl) return "";
    rawUrl = rawUrl.replace(/\\u002F/gi, "/").replace(/\\\//g, "/");
    if (/^\/\//.test(rawUrl)) return "https:" + rawUrl;
    if (!/^https?:\/\//i.test(rawUrl)) {
      if (rawUrl.startsWith("/")) return "https://www.mercadolibre.com.ar" + rawUrl;
      if (/^(?:www|articulo|producto|click1|listado)\./i.test(rawUrl) || rawUrl.includes("mercadolibre.com")) {
        return "https://" + rawUrl.replace(/^\/+/, "");
      }
    }
    return rawUrl;
  };
  const parseJsonLoose = (txt) => {
    if (!txt) return null;
    try { return JSON.parse(txt); } catch (_) {}
    try {
      const fixed = txt
        .replace(/:\s*undefined\b/g, ":null")
        .replace(/\\x3c/gi, "<")
        .replace(/\\x3e/gi, ">")
        .replace(/\\x26/gi, "&")
        .replace(/\\u002F/gi, "/")
        .replace(/,\s*([}\]])/g, "$1");
      return JSON.parse(fixed);
    } catch (_) { return null; }
  };
  const extractJsonParseString = (raw, anchorIdx) => {
    const jpIdx = raw.indexOf("JSON.parse(", anchorIdx >= 0 ? anchorIdx : 0);
    if (jpIdx < 0 || (anchorIdx >= 0 && jpIdx - anchorIdx > 80)) return "";
    let qIdx = jpIdx + 11;
    while (qIdx < raw.length && /\s/.test(raw[qIdx])) qIdx++;
    const quote = raw[qIdx];
    if (quote !== "\"" && quote !== "'") return "";
    let i = qIdx + 1, esc = false;
    for (; i < raw.length; i++) {
      const ch = raw[i];
      if (esc) esc = false;
      else if (ch === "\\") esc = true;
      else if (ch === quote) break;
    }
    if (i >= raw.length) return "";
    const lit = raw.slice(qIdx, i + 1);
    if (quote === "\"") {
      try { return JSON.parse(lit); } catch (_) { return ""; }
    }
    return lit.slice(1, -1)
      .replace(/\\'/g, "'")
      .replace(/\\"/g, "\"")
      .replace(/\\n/g, "\n")
      .replace(/\\r/g, "\r")
      .replace(/\\t/g, "\t")
      .replace(/\\x([0-9a-fA-F]{2})/g, (_, h) => String.fromCharCode(parseInt(h, 16)))
      .replace(/\\u([0-9a-fA-F]{4})/g, (_, h) => String.fromCharCode(parseInt(h, 16)))
      .replace(/\\\\/g, "\\");
  };
  const consumeResultItem = (r) => {
    if (!r || typeof r !== "object") return;
    const pc = (r.polycard && typeof r.polycard === "object")
      ? r.polycard
      : (Array.isArray(r.components) ? r : null);
    let titulo = String(r.title || (pc && pc.metadata && pc.metadata.title) || "").replace(/\s+/g, " ").trim();
    const rawUrl = normUrl(r.permalink || r.url || (pc && pc.metadata && pc.metadata.url) || "");
    let precio = Number(r.price && (typeof r.price === "object" ? (r.price.amount || r.price.value) : r.price)) || 0;
    let precioLista = Number(r.original_price && (typeof r.original_price === "object" ? (r.original_price.amount || r.original_price.value) : r.original_price)) || precio;
    let descExp = 0;
    let vendedor = String(r.official_store_name || (r.seller && r.seller.nickname) || "").trim();
    let marca = String(r.brand && (typeof r.brand === "object" ? (r.brand.text || r.brand.name) : r.brand) || "").trim();
    let esOficial = Boolean(r.official_store_id || r.official_store_name);
    if (pc && Array.isArray(pc.components)) {
      for (const c of pc.components) {
        if (!c || typeof c !== "object") continue;
        if (!titulo && c.title && c.title.text) titulo = String(c.title.text).trim();
        if (!marca && c.brand && c.brand.text) marca = String(c.brand.text).trim();
        if (c.price) {
          if (!precio && c.price.current_price && c.price.current_price.value) precio = Number(c.price.current_price.value) || 0;
          if (c.price.previous_price && c.price.previous_price.value) {
            const pl = Number(c.price.previous_price.value) || 0;
            if (pl > precioLista) precioLista = pl;
          }
          if (!descExp && c.price.discount && Number(c.price.discount.value) > 0) descExp = Math.round(Number(c.price.discount.value));
        }
        if (c.seller && c.seller.text) {
          if (!vendedor) vendedor = String(c.seller.text).replace(/^\s*por\s+/i, "").replace(/\{icon_cockade\}/gi, "").trim();
          if (/icon_cockade|verified|oficial/i.test(JSON.stringify(c.seller))) esOficial = true;
        }
      }
    }
    let imagen = String(r.thumbnail || (r.pictures && r.pictures[0] && r.pictures[0].url) || "").trim();
    if (!imagen && pc && pc.pictures && Array.isArray(pc.pictures.pictures) && pc.pictures.pictures[0]) {
      const pic0 = pc.pictures.pictures[0];
      if (pic0.id) imagen = `https://http2.mlstatic.com/D_NQ_NP_${pic0.id}-O.webp`;
      else if (pic0.url) imagen = String(pic0.url);
    }
    pushItem({ uid: r.id ? String(r.id).toUpperCase() : ((pc && pc.metadata && pc.metadata.id) ? String(pc.metadata.id).toUpperCase() : ""), titulo, precio, precio_lista: precioLista, descuento: descExp, link: rawUrl, imagen, vendedor, marca, es_tienda_oficial: esOficial });
  };
  const collectFromStateObj = (root, maxDepth = 12) => {
    if (!root || typeof root !== "object") return;
    const stack = [{ node: root, depth: 0 }];
    const visited = new Set();
    let budget = 15000;
    while (stack.length > 0 && budget-- > 0) {
      const { node, depth } = stack.pop();
      if (!node || typeof node !== "object" || visited.has(node)) continue;
      visited.add(node);
      if (Array.isArray(node)) {
        if (depth < maxDepth) {
          for (let i = node.length - 1; i >= 0; i--) {
            const el = node[i];
            if (el && typeof el === "object") stack.push({ node: el, depth: depth + 1 });
          }
        }
        continue;
      }
      if (node.polycard && typeof node.polycard === "object" && Array.isArray(node.polycard.components)) {
        consumeResultItem(node);
      }
      if (!nextUrl && node.pagination && node.pagination.next_page && node.pagination.next_page.url) {
        nextUrl = normUrl(node.pagination.next_page.url).split("#")[0].trim();
      }
      if (!nextUrl && node.pagination && typeof node.pagination.next === "string") {
        nextUrl = normUrl(node.pagination.next).split("#")[0].trim();
      }
      if (!nextUrl && node.paging && typeof node.paging.next === "string") {
        nextUrl = normUrl(node.paging.next).split("#")[0].trim();
      }
      for (const listKey of ["results", "items", "polycards"]) {
        const arr = node[listKey];
        if (Array.isArray(arr) && arr.length > 0) {
          const f = arr[0];
          if (f && typeof f === "object" && (f.polycard || f.components || f.title || f.permalink || f.id)) {
            for (const r of arr) consumeResultItem(r);
          }
        }
      }
      if (depth < maxDepth) {
        const keys = Object.keys(node);
        for (let i = keys.length - 1; i >= 0; i--) {
          const val = node[keys[i]];
          if (val && typeof val === "object") stack.push({ node: val, depth: depth + 1 });
        }
      }
    }
  };
  const scanRawPolycards = (raw) => {
    if (!raw || raw.length < 40) return;
    let matches = Array.from(raw.matchAll(/"polycard"\s*:\s*\{/g));
    if (matches.length === 0 && /\\"polycard\\"\s*:\s*\{/.test(raw)) {
      const unesc = raw.replace(/\\"/g, "\"").replace(/\\\\/g, "\\");
      matches = Array.from(unesc.matchAll(/"polycard"\s*:\s*\{/g));
      raw = unesc;
    }
    for (const m of matches) {
      const slice = extractBalancedJson(raw, m.index + m[0].length - 1);
      if (!slice) continue;
      const pc = parseJsonLoose(slice);
      if (pc && typeof pc === "object" && Array.isArray(pc.components)) {
        consumeResultItem({ polycard: pc });
      }
    }
    if (!nextUrl) {
      const mn = raw.match(/"next_page"\s*:\s*\{[^}]{0,300}?"url"\s*:\s*"([^"]+)"/i);
      if (mn) nextUrl = normUrl(mn[1]).split("#")[0].trim();
    }
  };

  if (items.length < 5) {
    // 2a) Scripts Nordic / __PRELOADED_STATE__ desde DOM o texto crudo
    const scriptTexts = doc
      ? Array.from(doc.querySelectorAll("script#__NORDIC_RENDERING_CTX__, script#__PRELOADED_STATE__, script")).map((s) => ({ id: s.id || "", raw: s.textContent || "" }))
      : Array.from(rawHtml.matchAll(/<script[^>]*id=["']([^"']*)["'][^>]*>([\s\S]*?)<\/script>/gi)).map((m) => ({ id: m[1] || "", raw: m[2] || "" }))
          .concat(Array.from(rawHtml.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/gi)).map((m) => ({ id: "", raw: m[1] || "" })));

    for (const sc of scriptTexts) {
      const raw = sc.raw || "";
      if (!raw || raw.length < 30) continue;
      let jsonTxt = "";
      if (sc.id === "__PRELOADED_STATE__" && raw.trim().startsWith("{")) {
        jsonTxt = raw.trim();
      } else if (sc.id === "__NORDIC_RENDERING_CTX__" || raw.includes("_n.ctx.r")) {
        const idx = raw.indexOf("_n.ctx.r");
        jsonTxt = extractJsonParseString(raw, idx);
        if (!jsonTxt) jsonTxt = idx >= 0 ? extractBalancedJson(raw, idx) : (raw.trim().startsWith("{") ? raw.trim() : "");
      } else if (raw.includes("__PRELOADED_STATE__")) {
        const idx = raw.indexOf("__PRELOADED_STATE__");
        jsonTxt = extractJsonParseString(raw, idx);
        if (!jsonTxt) jsonTxt = extractBalancedJson(raw, idx);
      }
      if (jsonTxt) {
        const st = parseJsonLoose(jsonTxt);
        if (st) collectFromStateObj(st);
      }
      if (items.length === 0 && raw.includes("polycard")) {
        scanRawPolycards(jsonTxt && jsonTxt.includes("polycard") ? jsonTxt : raw);
      }
      if (items.length > 0) break;
    }
    if (items.length === 0 && rawHtml.includes("polycard")) {
      scanRawPolycards(rawHtml);
    }

    // 2b) JSON-LD ItemList / Product
    if (items.length === 0 && doc) {
      for (const sc of doc.querySelectorAll('script[type="application/ld+json"]')) {
        try {
          const data = JSON.parse(sc.textContent || "{}");
          const nodes = [];
          const walk = (n) => {
            if (!n) return;
            if (Array.isArray(n)) n.forEach(walk);
            else if (typeof n === "object") {
              if (Array.isArray(n["@graph"])) n["@graph"].forEach(walk);
              if (Array.isArray(n.itemListElement)) n.itemListElement.forEach(walk);
              if (n.item && typeof n.item === "object") nodes.push(n.item);
              if (n["@type"] === "Product" || n.offers) nodes.push(n);
            }
          };
          walk(data);
          for (const prod of nodes) {
            const offers = Array.isArray(prod.offers) ? prod.offers[0] : (prod.offers || {});
            const precio = Number(offers.price || prod.price || 0);
            const rawUrl = String(offers.url || prod.url || "");
            const img = Array.isArray(prod.image) ? prod.image[0] : (prod.image || "");
            pushItem({ titulo: prod.name || "", precio, precio_lista: precio, link: rawUrl, imagen: img });
          }
        } catch (_) {}
      }
    }
    if (cardsCount === 0) cardsCount = items.length;
  }

  return { items, nextUrl, cardsCount };
}

const GITHUB_ML_BUSQUEDAS_URL = "https://raw.githubusercontent.com/botofertasargentina-dotcom/bot-ofertas-argentina/main/ml_busquedas.json";

function detectarBateriasHidro(txt) {
  const t = norm(txt);
  if (/\b(2\s*bat(?:erias?)?|dos\s+bat(?:erias?)?|doble\s+bat(?:eria)?|x\s*2\s*bat(?:erias?)?|con\s+2\s+bat(?:erias?)?)\b/.test(t)) return 2;
  return 1;
}

function extraerLitrosPileta(txt) {
  const t = norm(txt);
  let best = 0;
  for (const m of t.matchAll(/\b(\d{1,2}[.,]\d{3}|\d{3,5})\s*(?:l|lt|lts|litros)\b/g)) {
    const val = parseInt(String(m[1]).replace(/[^\d]/g, ""), 10);
    if (val >= 450 && val <= 60000 && val > best) best = val;
  }
  return best;
}

function evaluarCategoriaAutoMl(item, entry) {
  const t = norm(item.titulo);
  const tFull = norm(`${item.titulo} ${(item && item.marca) || ""}`);
  const p = Number(item.precio) || 0;
  const desc = Number(item.descuento) || 0;
  const cat = String((entry && entry.categoria_filtro) || "").trim().toLowerCase();
  const descMin = Number((entry && entry.descuento_min) || 60);
  const urlTieneDesc = /Discount_(?:50|60|70)-100/i.test(String((entry && entry.url) || ""));
  const pasaDesc = (req) => urlTieneDesc ? (desc === 0 || desc >= req) : (desc >= req);
  const descLbl = desc > 0 ? `-${desc}%` : (urlTieneDesc ? `-${descMin}%+` : "");
  if (p <= 0 || AUTO_ML_BASURA_COMUN_RE.test(t)) return null;

  if (cat === "perfumes") {
    if (/\b(mini|miniatura|pocket|roll[\-\s]?on|desodorante|body\s+splash|crema\s+corporal|jabon|locion\s+corporal|estuche\s+vacio|atomizador|envase|rellenable\s+vacio)\b/.test(t)) return null;
    if (p < 10000) return null;
    const esTop = PERFUMES_TOP_RE.test(tFull);
    const PERFUMES_MID_RE = /\b(banderas|antonio\s+banderas|blue\s+seduction|seduction|shakira|lattafa|armaf|afnan|al\s+haramain|rasasi|maison\s+alhambra|bharara|orientica|swiss\s+arabian|club\s+de\s+nuit|zara|natura|boos|benetton|united\s+dreams|adolfo\s+dominguez|agatha\s+ruiz|cher|sarkany|kevin|colbert|cuba|nautica|guess|victoria'?s\s+secret|bath\s*&\s*body|revlon|elizabeth\s+arden|halloween|tous|coach|michael\s+kors|tommy\s+hilfiger|davidoff|dkny|perry\s+ellis|ralph|polo|lacoste|diesel|pepe\s+jeans|abercrombie|hollister|police|jaguar|ferrari|mercedes|boucheron|rochas|cacharel|el\s+ganso|scalpers|lolita\s+lempicka|ariana\s+grande|billie\s+eilish|sabrina\s+carpenter|britney|paris\s+hilton|jennifer\s+lopez|david\s+beckham|cr7)\b/;
    const esMarcaMid = PERFUMES_MID_RE.test(tFull);
    if (!esTop && !esMarcaMid) return null;
    if (!pasaDesc(50)) return null;
    return { etiqueta: esTop ? `Perfume Top ${descLbl}`.trim() : `Perfume ${descLbl}`.trim(), grupo: `perfumes_${esTop ? "top" : "std"}`, esTop, bonus: 0 };
  }
  if (cat === "herramientas") {
    if (p < 15000 || !pasaDesc(descMin)) return null;
    const esTop = /\b(dewalt|makita|bosch|milwaukee|metabo|stanley|black\s*\+?\s*decker|einhell|skil|bahco|karcher|dremel|irwin|bremen|lusqtoff|total|ingco|gamma|daewoo|dowen\s+pagio|emtop|philco|gladiator|barovo|kushiro|crossmaster|hamilton|pretul|truper|ferreteria\s+express)\b/.test(tFull);
    let bonusCalidad = 0;
    if (/\b(taladro|atornillador|amoladora|sierra|lijadora|rotomartillo|soldadora|compresor|hidrolavadora|llave\s+de\s+impacto|caja\s+de\s+herramientas|juego\s+de\s+tubos|set\s+de\s+herramientas|nivel\s+laser|multimetro|caladora|fresadora|cepilladora|ingletadora|cortadora|sopladora|bordeadora|motosierra|desmalezadora|generador|pistola\s+de\s+calor)\b/.test(t)) {
      bonusCalidad += 20;
    }
    if (/\bbrushless\b/.test(t)) bonusCalidad += 18;
    if (/\b(maletin|valija)\b/.test(t)) bonusCalidad += 10;
    if (/\b(?:2\s*bat(?:erias?)?|con\s+bateria|bateria\s+y\s+cargador)\b/.test(t)) bonusCalidad += 12;
    if (esTop) {
      bonusCalidad += 15;
      return { etiqueta: `Herramienta Top ${descLbl}`.trim(), grupo: "herramientas_top", esTop: true, bonus: bonusCalidad };
    }
    if (bonusCalidad >= 20 && pasaDesc(65)) {
      return { etiqueta: `Herramienta ${descLbl}`.trim(), grupo: "herramientas_std", esTop: false, bonus: bonusCalidad };
    }
    return null;
  }
  if (cat === "pequenos_cocina") {
    if (p < 7000 || !pasaDesc(descMin)) return null;
    const esTop = /\b(oster|philips|moulinex|braun|black\s*\+?\s*decker|atma|peabody|liliana|yelmo|ultracomb|electrolux|whirlpool|kitchenaid|delonghi|nespresso|hamilton|smartlife|bgh|samsung|lg|daewoo|gadnic|bodum|vonne|fika|suono|winco|kanji|oryx|telefunken|noblex|sansei|philco|midea|hisense|candy|top\s+house|cuori|cuisinart|ninja|tramontina|hudson|essen|pyrex|luminarc|stanley|waterdog)\b/.test(tFull);
    if (/\b(sandwichera|tostadora|waflera|pava)\b/.test(t) && p > 65000) return null;
    if (/\btermo\s+electrico\b/.test(t) && p > 75000) return null;
    if (/\bcafetera\b/.test(t) && !/\b(espresso|expresso|capsulas?|nespresso|dolce\s*gusto|bar\b)\b/.test(t) && p > 85000) return null;
    if (/\b(licuadora|mixer|batidora|procesadora|minipimer)\b/.test(t) && p > 95000) return null;
    if (esTop) {
      return { etiqueta: `Peq. Electro Top ${descLbl}`.trim(), grupo: "pequenos_cocina_top", esTop: true, bonus: 0 };
    }
    const esElectroCocina = /\b(cafetera|exprimidor|juguera|tostadora|sandwichera|waflera|licuadora|batidora|mixer|minipimer|procesadora|pava|termo\s+electrico|horno\s+electrico|anafe|freidora|pochoclera|yogurtera|panquequera|parrilla\s+electrica|plancha|multiolla|arrocera)\b/.test(t);
    if (esElectroCocina && pasaDesc(65) && !/\bgeneric[oa]s?\b/.test(tFull)) {
      if (/\b(prensa\s+francesa|embolo)\b/.test(t) && p > 18000) return null;
      return { etiqueta: `Peq. Electro ${descLbl}`.trim(), grupo: "pequenos_cocina_std", esTop: false, bonus: 0 };
    }
    return null;
  }
  if (cat === "maquillaje") {
    if (p < 6000 || !pasaDesc(descMin)) return null;
    if (/\b(pincel|brocha|brush|esponja|rizador|sacapuntas|neceser)\b/.test(t)) return null;
    const esTop = /\b(maybelline|loreal|l'oreal|revlon|mac\b|lancome|estee|clinique|nyx|rimmel|vogue|nars|dior|ysl|benefit|rare\s+beauty|fenty|kiko|bissu|natura|avon|ruby\s+rose)\b/.test(tFull);
    if (!esTop) return null;
    return { etiqueta: `Maquillaje Top ${descLbl}`.trim(), grupo: "maquillaje_top", esTop: true, bonus: 0 };
  }
  if (cat === "cuidado_piel") {
    if (p < 6000 || !pasaDesc(descMin)) return null;
    const esTop = /\b(la\s+roche|roche\s+posay|cerave|vichy|eucerin|neutrogena|isdin|avene|bioderma|cetaphil|nivea|loreal|l'oreal|garnier|dermags|dermaglos|lidherma|idraet|the\s+ordinary|bagovit|bago\b|cicatricure|ponds|pond's|dove|acf\b|eximia|caviahue|cepage|tortulan|hinds|st\s+ives|uriage|ducray|a[\-\s]?derma|martiderm|sesderma|heliocare|cantabria|cosrx|anua|biore|banila)\b/.test(tFull);
    if (!esTop) return null;
    return { etiqueta: `Cuidado Piel Top ${descLbl}`.trim(), grupo: "cuidado_piel_top", esTop: true, bonus: 0 };
  }
  if (cat === "todo_hogar") {
    if (p < 10000 || !pasaDesc(descMin)) return null;
    if (/\boutlet\b/.test(t)) return null;
    const esTop = /\b(stanley|tramontina|hudson|philips|oster|black\s*\+?\s*decker|karcher|cannon|arredo|danubio|palette|intex|bestway|pelopincho|kavanag|alcoyana|jean\s+cartier|piero|la\s+cardeuse|suavestar|simmons|springwall|essen|volf|carol|pyrex|luminarc|marinex|coleman|waterdog|doite|montagne|spinit|natway|klimber|mor\b|gadnic|daewoo|ultracomb|atma|peabody|liliana|yelmo|vonne|suono|winco|bynox|alpes|bremen|lusqtoff|gardena|bodum|fika)\b/.test(tFull);
    if (esTop) {
      return { etiqueta: `Hogar Top ${descLbl}`.trim(), grupo: "todo_hogar_top", esTop: true, bonus: 0 };
    }
    const esHogarUtil = /\b(sarten(?:es)?|olla|cacerola|wok|plancha|bifera|pava|tetera|termo|mate|vaso\s+termico|selladora|envasadora|mesa\s+plegable|silla\s+plegable|reposera|carpa|gazebo|sombrilla|conservadora|heladerita|bolsa\s+de\s+dormir|almohada|acolchado|plumon|frazada|sabanas?|toallon|toalla|alfombra|cortina|organizador|estanteria|zapatero|perchero|escurridor|cesto|tacho|mopa|trapeador|aspiradora|ventilador|calefactor|estufa|lampara|velador|espejo|sillon|puff|escritorio|banqueta|set\s+de\s+(?:ollas|cacerolas|sartenes|cubiertos|vasos|copas|platos|cuchillos|toallas|hermeticos|tuppers?))\b/.test(t);
    if (esHogarUtil && pasaDesc(70)) {
      return { etiqueta: `Hogar ${descLbl}`.trim(), grupo: "todo_hogar_std", esTop: false, bonus: 0 };
    }
    return null;
  }
  return null;
}

function analizarPdpHtmlMl(htmlText, item, opts = {}) {
  const raw = String(htmlText || "");
  const low = norm(raw.replace(/<script[\s\S]*?<\/script>/gi, " ").replace(/<[^>]+>/g, " "));
  const titleNorm = norm((item && item.titulo) || "");
  const rawLow = raw.toLowerCase();

  // Extraer bloque de vendedor (evita falsos positivos con carruseles/footer)
  let sellerBlockHtml = "";
  let vendedorPdp = "";
  if (typeof DOMParser !== "undefined") {
    try {
      const sDoc = new DOMParser().parseFromString(raw, "text/html");
      const sBlock = sDoc.querySelector(".ui-pdp-seller, .ui-pdp-header__info-container");
      if (sBlock) sellerBlockHtml = sBlock.innerHTML || "";
      const sNode = sDoc.querySelector(".ui-pdp-seller__link-trigger, .ui-pdp-seller__header__title");
      if (sNode) vendedorPdp = String(sNode.textContent || "").replace(/\s+/g, " ").trim();
    } catch (_) {}
  }
  if (!sellerBlockHtml) {
    const mBlock = raw.match(/(?:class=["'][^"']*ui-pdp-seller[^"']*["']|Vendido\s+por)[\s\S]{0,350}/i);
    if (mBlock) {
      sellerBlockHtml = mBlock[0].split(/<footer\b|<\/section>|ui-recommendations|recommendations/i)[0];
    }
  }
  if (!vendedorPdp) {
    const mVend = raw.match(/Vendido\s+por\s+(?:<[^>]+>)*\s*([^<\n|"\\{}]{2,55})/i);
    if (mVend) vendedorPdp = String(mVend[1] || "").replace(/&amp;/g, "&").replace(/\s+/g, " ").trim();
  }
  vendedorPdp = vendedorPdp
    .replace(/\{[^}]*\}/g, "")
    .replace(/",\s*"[\s\S]*$/g, "")
    .replace(/^\s*vendido\s+por\s+/i, "")
    .replace(/\btienda\s+oficial\b/ig, "")
    .replace(/^["'\s]+|["'\s,]+$/g, "")
    .replace(/\s+/g, " ")
    .trim();
  if (/(?:color|font_size|text_primary|["{}])/i.test(vendedorPdp)) {
    vendedorPdp = "";
  }

  // 1) Vendedor >= 100 ventas y reputación decente (prioriza vendedor principal del buy-box)
  const sellerBlockTxt = norm(sellerBlockHtml.replace(/<[^>]+>/g, " "));
  const idxVendido = low.indexOf("vendido por");
  const vendidoSlice = idxVendido >= 0 ? low.slice(idxVendido, idxVendido + 260) : "";
  const sellerCardText = `${sellerBlockTxt} ${vendidoSlice}`.trim();

  const parseVentasFromTxt = (txt) => {
    let maxV = 0;
    for (const m of txt.matchAll(/(?:\+|mas\s+de\s+)?(\d+(?:[.,]\d+)?)\s*(mil|k|m)?\s*\+?\s*ventas?\b/g)) {
      let n = parseFloat(String(m[1]).replace(",", "."));
      const suf = m[2] || "";
      if (suf === "mil" || suf === "k") n *= 1000;
      else if (suf === "m") n *= 1000000;
      if (n > maxV) maxV = Math.round(n);
    }
    return maxV;
  };
  const ventasMain = parseVentasFromTxt(sellerCardText);

  const esOficial = Boolean(item && item.es_tienda_oficial)
    || /\btienda\s+oficial\b/i.test(sellerBlockHtml)
    || /"official_store_id"\s*:\s*[1-9]\d*/i.test(sellerBlockHtml);
  const esMercadoLider = /\bmercadolider(?:\s+(?:gold|platinum))?\b/.test(low)
    || /"power_seller_status"\s*:\s*"(?:silver|gold|platinum)"/i.test(rawLow);

  let ventas = ventasMain > 0 ? ventasMain : parseVentasFromTxt(low);
  if (ventasMain === 0) {
    const mComp = raw.match(/"completed"\s*:\s*(\d{1,8})/) || raw.match(/"sales"\s*:\s*(\d{1,8})/);
    if (mComp) {
      const nc = parseInt(mComp[1], 10);
      if (nc > ventas) ventas = nc;
    }
  }

  const malaRep = /"level_id"\s*:\s*"(?:1_red|2_orange|3_yellow)"/i.test(rawLow)
    || /"thermometer_status"\s*:\s*"(?:red|orange|yellow)"/i.test(rawLow)
    || /"color"\s*:\s*"(?:RED|ORANGE)"/i.test(sellerBlockHtml)
    || /\b(no\s+brinda\s+buena\s+atencion|mala\s+atencion|brinda\s+mala\s+atencion|demora\s+en\s+entregar\s+sus\s+productos|despacha\s+sus\s+productos\s+con\s+demora|no\s+entrega\s+a\s+tiempo)\b/.test(low);
  const bajasVentasAviso = /\b(no\s+tiene\s+suficientes\s+ventas|vendedor\s+nuevo|sin\s+reputacion)\b/.test(low);
  const tieneBloqueVendedor = /seller_reputation|power_seller_status|mercadolider|ventas?\b/i.test(rawLow) || /ventas?\b/.test(low);

  const esBootlegVendedor = Boolean(opts.esColeccionable) && (
    VENDEDORES_BOOTLEG_RE.test(vendedorPdp) ||
    VENDEDORES_BOOTLEG_RE.test((item && item.vendedor) || "") ||
    VENDEDORES_BOOTLEG_RE.test(low)
  );
  const esBootlegPdp = Boolean(opts.esColeccionable) && (
    /\b(version\s+china|calidad\s+ko|bootleg|replica\s+exacta|generica?\s+sin\s+caja|sin\s+caja\s+original)\b/.test(low) ||
    /"marca"\s*:\s*"(?:gen[eé]ric|sin\s+marca|marca\s+gen[eé]rica)/i.test(raw) ||
    /\bmarca\s*[:\-]?\s*gen[eé]ric/i.test(low)
  );

  let vendedorOk = false;
  if (malaRep || bajasVentasAviso || esBootlegVendedor || esBootlegPdp) {
    vendedorOk = false;
  } else if (ventasMain > 0 && ventasMain < 100) {
    vendedorOk = false;
  } else if (esOficial || esMercadoLider || ventas >= 100) {
    vendedorOk = true;
  } else if (ventas > 0 && ventas < 100) {
    vendedorOk = false;
  } else {
    // Si el HTML SSR no trajo widget de vendedor (lazy-load), no descartar a ciegas
    vendedorOk = Boolean(opts.bestSellers) || !tieneBloqueVendedor;
  }

  // 2) RAM física real (si aplica)
  let ramOk = true;
  let ramFisica = 0;
  const ramObj = Number(opts.ramObjetivo || 0);
  if (ramObj > 0) {
    const txtCheck = `${titleNorm} ${low.slice(0, 60000)}`;
    if (CELU_VIEJO_RE.test(titleNorm)) {
      ramOk = false;
    } else {
      const mSpec = raw.match(/Memoria\s+RAM[\s\S]{0,120}?(\d{1,2})\s*GB/i)
        || raw.match(/"id"\s*:\s*"RAM"[\s\S]{0,180}?"value_name"\s*:\s*"(\d{1,2})\s*GB"/i);
      if (mSpec) ramFisica = parseInt(mSpec[1], 10);
      const trap4 = /\b4\s*(?:gb)?\s*\+\s*4\s*(?:gb)?\b/.test(txtCheck);
      const trap12 = /\b(?:4\s*(?:gb)?\s*\+\s*8|8\s*(?:gb)?\s*\+\s*4|6\s*(?:gb)?\s*\+\s*6)\s*(?:gb)?\b/.test(txtCheck);
      const trap2 = /\b2\s*(?:gb)?\s*\+\s*2\s*(?:gb)?\b/.test(txtCheck);

      if (ramObj === 8) {
        if (trap4 || (ramFisica > 0 && ramFisica < 8) || (ramFisica === 0 && !/\b8\s*gb\b/.test(titleNorm))) {
          ramOk = false;
        }
      } else if (ramObj === 12) {
        if (trap12 || (ramFisica > 0 && ramFisica < 12) || (ramFisica === 0 && !/\b12\s*gb\b/.test(titleNorm))) {
          ramOk = false;
        }
      } else if (ramObj === 4) {
        if (trap2 || (ramFisica > 0 && ramFisica < 4) || (ramFisica === 0 && !/\b4\s*gb\b/.test(titleNorm))) {
          ramOk = false;
        }
      }
    }
  }

  // 2b) Homologación ECE 22.06 en PDP (si el título no la traía explícita, incluye JSON embebido)
  let eceOk = true;
  if (opts.requiereEce2206) {
    const ECE_RE = /(?:ece\s*(?:r?\s*)?)?22[\.\-\s]*06\b|ece[\s\-]*r?2206\b/i;
    eceOk = ECE_RE.test(low) || ECE_RE.test(raw);
  }

  // 2c) Talles disponibles en PDP (cascos, calzado, indumentaria, guantes)
  const extraerTallesPdpMl = () => {
    const esProductoConTalle = /\b(casco|zapatilla|botin|bota|borcego|ojota|sandalia|remera|campera|buzo|pantalon|jean|short|calza|guante|traje|chaleco|camisa|sweater|chomba|musculosa|vestido|pollera|malla|bikini|traje\s+de\s+bano|medias)\b/.test(titleNorm)
      || /"(?:HELMET_SIZE|FOOTWEAR_SIZE|CLOTHING_SIZE)"/i.test(raw);
    if (!esProductoConTalle) return [];

    const SIZE_ORDER = ["XXXS", "XXS", "XS", "S", "S/M", "M", "M/L", "L", "L/XL", "XL", "XL/XXL", "XXL", "2XL", "3XL", "4XL"];
    const normTalleToken = (val) => {
      let s = String(val || "").replace(/\s+/g, " ").trim().toUpperCase();
      if (!s || s.length > 24) return "";
      s = s.replace(/^TALLE\s*[:\-]?\s*/i, "").replace(/\s*\(\s*\d{2}\s*[-–]\s*\d{2}\s*CM\s*\)\s*/gi, "").trim();
      if (/^(XXXS|XXS|XS|S|M|L|XL|XXL|2XL|3XL|4XL)(?:\/(S|M|L|XL|XXL))?$/.test(s)) return s;
      const mLet = s.match(/^(XXXS|XXS|XS|S|M|L|XL|XXL|2XL|3XL|4XL)\b/);
      if (mLet && !/[A-Z]{4,}/.test(s.replace(/\bCM\b/g, ""))) return mLet[1];
      const mNum = s.match(/^(\d{2}(?:[.,]5)?)(?:\s*(?:AR|EU|CM))?$/);
      if (mNum) {
        const num = parseFloat(mNum[1].replace(",", "."));
        if ((num >= 34 && num <= 48) || (Number.isInteger(num) && num >= 53 && num <= 64)) {
          return String(num).replace(".0", "");
        }
      }
      return "";
    };

    const tallesSet = new Set();
    const addTalle = (rawVal) => {
      const tok = normTalleToken(rawVal);
      if (tok) tallesSet.add(tok);
    };

    // 1) JSON pickers (SIZE / HELMET_SIZE / FOOTWEAR_SIZE / CLOTHING_SIZE / TALLE)
    const pickerBlocks = raw.match(/"id"\s*:\s*"(?:HELMET_|FOOTWEAR_|CLOTHING_)?(?:SIZE|TALLE)"[\s\S]{0,6000}?(?="id"\s*:\s*"(?:COLOR|DESIGN|MAIN_COLOR|MODEL|PATTERN|FABRIC)"|\}\s*,\s*\{"id"|\]\s*,\s*"[a-z_]+":|$)/gi) || [];
    for (const blk of pickerBlocks) {
      if (!/"(?:products|values)"\s*:\s*\[/i.test(blk)) continue;
      const arrMatch = blk.match(/"(?:products|values)"\s*:\s*(\[[\s\S]{1,5000}?\]\s*)/i);
      const scanTxt = arrMatch ? arrMatch[1] : blk;
      for (const objMatch of scanTxt.matchAll(/\{[^{}]{1,600}\}/g)) {
        const obj = objMatch[0];
        if (/"disabled"\s*:\s*true|"status"\s*:\s*"disabled"|"out_of_stock"\s*:\s*true|"available"\s*:\s*false|"label_style"\s*:\s*"disabled"|"is_disabled"\s*:\s*true/i.test(obj)) {
          continue;
        }
        const mLabel = obj.match(/"(?:label|text|value_name|name)"\s*:\s*"([^"]{1,24})"/i);
        if (mLabel) addTalle(mLabel[1]);
      }
    }

    // 2) JSON variations con stock > 0 (escaneo balanceado por objeto para no cruzar stock entre variaciones)
    if (tallesSet.size === 0) {
      const varsIdx = raw.search(/"variations"\s*:\s*\[/i);
      if (varsIdx >= 0) {
        const arrStart = raw.indexOf("[", varsIdx);
        let depth = 0, objStart = -1, inStr = false, esc = false;
        const limit = Math.min(raw.length, arrStart + 60000);
        for (let i = arrStart + 1; i < limit; i++) {
          const ch = raw[i];
          if (inStr) {
            if (esc) esc = false;
            else if (ch === "\\") esc = true;
            else if (ch === '"') inStr = false;
            continue;
          }
          if (ch === '"') { inStr = true; continue; }
          if (ch === "{") {
            if (depth === 0) objStart = i;
            depth++;
          } else if (ch === "}") {
            depth--;
            if (depth === 0 && objStart >= 0) {
              const objStr = raw.slice(objStart, i + 1);
              objStart = -1;
              const mQty = objStr.match(/"available_quantity"\s*:\s*(\d+)/i);
              if (mQty && parseInt(mQty[1], 10) <= 0) continue;
              const mComb = objStr.match(/"attribute_combinations"\s*:\s*\[([\s\S]{0,1200}?)\]/i);
              if (mComb) {
                const comb = mComb[1];
                const ms = comb.match(/"id"\s*:\s*"(?:HELMET_|FOOTWEAR_|CLOTHING_)?(?:SIZE|TALLE)"[\s\S]{0,200}?"value_name"\s*:\s*"([^"]{1,24})"/i)
                  || comb.match(/"value_name"\s*:\s*"([^"]{1,24})"[\s\S]{0,200}?"id"\s*:\s*"(?:HELMET_|FOOTWEAR_|CLOTHING_)?(?:SIZE|TALLE)"/i);
                if (ms) addTalle(ms[1]);
              }
            }
          } else if (ch === "]" && depth === 0) {
            break;
          }
        }
      }
    }

    // 3) Fallback DOMParser (.ui-pdp-variations)
    if (tallesSet.size === 0 && typeof DOMParser !== "undefined") {
      try {
        const tDoc = new DOMParser().parseFromString(raw, "text/html");
        for (const picker of tDoc.querySelectorAll(".ui-pdp-variations__picker, .ui-pdp-outside_variations__picker, .ui-pdp-variations > div")) {
          const headTxt = norm((picker.querySelector(".ui-pdp-variations__label, label, p, span") || {}).textContent || "");
          if (!/\b(talle|tamano)\b/.test(headTxt)) continue;
          for (const el of picker.querySelectorAll("a, button, span.ui-pdp-thumbnail__label, .ui-pdp-variations__item")) {
            const cls = `${el.className || ""} ${(el.parentElement && el.parentElement.className) || ""}`.toLowerCase();
            if (cls.includes("--disabled") || cls.includes("out-of-stock") || el.getAttribute("aria-disabled") === "true" || el.hasAttribute("disabled")) {
              continue;
            }
            addTalle(el.textContent);
          }
        }
      } catch (_) {}
    }

    // 4) Fallback talle único en atributos JSON o título
    if (tallesSet.size === 0) {
      const mAttr = raw.match(/"id"\s*:\s*"(?:HELMET_|FOOTWEAR_|CLOTHING_)?SIZE"[\s\S]{0,160}?"value_name"\s*:\s*"([^"]{1,24})"/i)
        || raw.match(/"name"\s*:\s*"Talle(?:\s+del\s+casco)?"[\s\S]{0,160}?"value_name"\s*:\s*"([^"]{1,24})"/i);
      if (mAttr) addTalle(mAttr[1]);
    }
    if (tallesSet.size === 0) {
      const mTitleTalle = titleNorm.match(/\btalle\s*[:\-]?\s*(xxxs|xxs|xs|s|m|l|xl|xxl|2xl|3xl|\d{2}(?:[.,]5)?)\b/i);
      if (mTitleTalle) addTalle(mTitleTalle[1]);
    }

    const list = Array.from(tallesSet);
    list.sort((a, b) => {
      const ia = SIZE_ORDER.indexOf(a);
      const ib = SIZE_ORDER.indexOf(b);
      if (ia >= 0 && ib >= 0) return ia - ib;
      if (ia >= 0) return -1;
      if (ib >= 0) return 1;
      return parseFloat(a) - parseFloat(b);
    });
    return list.slice(0, 14);
  };
  const talles = extraerTallesPdpMl();

  // 3) Baterías (hidrolavadora) y Litros (pileta)
  const bateriaCount = detectarBateriasHidro(`${titleNorm} ${low.slice(0, 20000)}`);
  const litros = extraerLitrosPileta(`${titleNorm} ${low.slice(0, 20000)}`);

  // 4) Disponibilidad y precio real del PDP (evita alertas con precio viejo del listado)
  const pausada = /\b(publicacion\s+pausada|publicacion\s+finalizada|no\s+hay\s+stock|sin\s+stock\s+disponible|producto\s+no\s+disponible)\b/.test(low)
    || /"status"\s*:\s*"(?:paused|closed)"/i.test(rawLow);

  const parseArPrice = (val) => {
    const s = String(val || "").trim();
    if (!s) return 0;
    if (/^\d+\.\d{1,2}$/.test(s)) return Math.round(parseFloat(s));
    if (/^\d+,\d{1,2}$/.test(s)) return Math.round(parseFloat(s.replace(",", ".")));
    const d = s.replace(/[^\d]/g, "");
    return d ? parseInt(d, 10) : 0;
  };

  let precioPdp = 0;
  const mMeta1 = raw.match(/<meta[^>]+itemprop=["']price["'][^>]+content=["']([\d.,]+)["']/i)
    || raw.match(/<meta[^>]+content=["']([\d.,]+)["'][^>]+itemprop=["']price["']/i);
  if (mMeta1) precioPdp = parseArPrice(mMeta1[1]);

  if (precioPdp <= 0) {
    const mLd = raw.match(/"offers"\s*:\s*\{[^}]{0,400}?"price"\s*:\s*"?(\d+(?:\.\d+)?)"?/i);
    if (mLd) precioPdp = parseArPrice(mLd[1]);
  }
  if (precioPdp <= 0) {
    const mCur = raw.match(/"current_price"\s*:\s*\{[^}]{0,120}?"value"\s*:\s*(\d+(?:\.\d+)?)/i)
      || raw.match(/"price"\s*:\s*\{\s*"amount"\s*:\s*(\d+(?:\.\d+)?)/i);
    if (mCur) precioPdp = parseArPrice(mCur[1]);
  }
  if (precioPdp <= 0 && typeof DOMParser !== "undefined") {
    try {
      const pdpDoc = new DOMParser().parseFromString(raw, "text/html");
      const pNode = pdpDoc.querySelector(".ui-pdp-price__second-line .andes-money-amount__fraction");
      if (pNode && !pNode.closest(".andes-money-amount--previous, [class*='installment'], [class*='cuota'], [class*='tax'], [class*='impuesto']")) {
        precioPdp = parseArPrice(pNode.textContent);
      }
      if (precioPdp <= 0) {
        for (const amt of pdpDoc.querySelectorAll(".ui-pdp-price__main-container .andes-money-amount, .ui-pdp-price__second-line .andes-money-amount")) {
          if (amt.closest(".andes-money-amount--previous, [class*='installment'], [class*='cuota'], [class*='tax'], [class*='impuesto'], s")) continue;
          const frac = amt.querySelector(".andes-money-amount__fraction");
          if (frac) {
            precioPdp = parseArPrice(frac.textContent);
            if (precioPdp > 0) break;
          }
        }
      }
    } catch (_) {}
  }
  if (precioPdp <= 0) {
    const mDomRe = raw.match(/ui-pdp-price__second-line[\s\S]{0,400}?andes-money-amount__fraction[^>]*>\s*([\d.]+)\s*</i);
    if (mDomRe) precioPdp = parseArPrice(mDomRe[1]);
  }

  let precioListaPdp = 0;
  const mPrev = raw.match(/"previous_price"\s*:\s*\{[^}]{0,120}?"value"\s*:\s*(\d+(?:\.\d+)?)/i)
    || raw.match(/"original_price"\s*:\s*(\d+(?:\.\d+)?)/i);
  if (mPrev) precioListaPdp = parseArPrice(mPrev[1]);

  let motivo = "ok";
  if (pausada) motivo = "pausada";
  else if (esBootlegVendedor || esBootlegPdp) motivo = "vendedor_bootleg";
  else if (!vendedorOk) motivo = malaRep ? "mala_reputacion" : `ventas_insuficientes(${ventas})`;
  else if (!ramOk) motivo = `ram_no_real(obj=${ramObj},spec=${ramFisica})`;
  else if (!eceOk) motivo = "sin_ece_2206";
  return { ok: !pausada && vendedorOk && ramOk && eceOk, pausada, precioPdp, precioListaPdp, vendedorOk, vendedorPdp, ramOk, eceOk, talles, ventas, ramFisica, bateriaCount, litros, esOficial, motivo };
}

function prepararGruposAutoMl(items, entry) {
  const modo = String((entry && entry.modo) || "top_por_grupo");
  const maxPorGrupo = Number((entry && entry.max_por_grupo) || 2);
  const maxTotal = Number((entry && entry.max_total) || 0);
  const grupos = new Map();
  const pushGrupo = (key, it, score) => {
    it._scoreAutoMl = score;
    if (!grupos.has(key)) grupos.set(key, []);
    grupos.get(key).push(it);
  };

  for (const raw of (items || [])) {
    const it = { ...raw };
    const t = norm(it.titulo);
    const p = Number(it.precio) || 0;
    const desc = Number(it.descuento) || 0;
    if (p <= 0) continue;

    if (modo === "todas") {
      const regla = evaluarReglasBot(it);
      if (!regla) continue;
      it._regla = regla;
      pushGrupo("todas", it, (desc * 2) - (p / 100000));
      continue;
    }

    if (modo === "neumaticos") {
      const tg = t;
      if (!neumaticoOk(tg)) continue;
      const rod = neumaticoRod(tg);
      if (!rod) continue;
      const esTop = neumaticoTop(tg);
      const minP = esTop ? NEU_MIN_TOP[rod] : NEU_MIN_STD[rod];
      const capP = esTop ? NEU_CAP_TOP[rod] : NEU_CAP_STD[rod];
      if (!capP || p < minP || p > capP) continue;
      it._regla = esTop ? `Neumático R${rod} Top -${desc}%` : `Neumático R${rod} -${desc}%`;
      pushGrupo(`R${rod}_${esTop ? "top" : "baja"}`, it, (desc * 3) - (p / 10000));
      continue;
    }

    if (modo === "celulares_ram") {
      if (CELU_VIEJO_RE.test(t)) continue;
      if (/\b(funda|vidrio|templado|cable|cargador|repuesto|modulo|bateria|auricular|tablet|ipad|carcasa|protector)\b/.test(t)) continue;
      const CELU_TOP_RE = /\b(samsung|galaxy|motorola|moto\b|iphone|apple|xiaomi|poco|redmi|pixel|honor|nothing|oneplus)\b/;
      const CELU_MID_RE = /\b(realme|oppo|tecno|infinix|nubia|zte|tcl|vivo|huawei)\b/;
      const CELU_CLON_BASICO_RE = /\b(i2[456]\s*ultra|desbloqueados?\s+i\d+|lagenio|oukitel|ulefone|doogee|blackview|cubot|umidigi|hotwav|fossibot|caterpillar|cat\s*b\d+|blu\b|kodak|hyundai|philco|noblex|kanji|quantum|sky\s+devices|soymomo|con\s+teclas|teclas|tapita|boton\s+sos|adulto\s+mayor|pantalla\s*[12](?:[.,]\d)?)\b/;
      if (CELU_CLON_BASICO_RE.test(t)) continue;
      if (/\bs2[456]\s*ultra\b/.test(t) && !/\b(samsung|galaxy)\b/.test(t)) continue;
      if (/\b1[567]\s*pro\s*max\b/.test(t) && !/\b(iphone|apple)\b/.test(t)) continue;
      const esTop = CELU_TOP_RE.test(t);
      const esMid = CELU_MID_RE.test(t);
      if (!esTop && !esMid) continue;
      const ramObj = Number((entry && entry.ram_objetivo) || 0);
      if (ramObj === 8 && /\b4\s*(?:gb)?\s*\+\s*4\s*(?:gb)?\b/.test(t)) continue;
      if (ramObj === 12 && /\b(?:4\s*\+\s*8|8\s*\+\s*4|6\s*\+\s*6)\b/.test(t)) continue;
      if (ramObj === 4 && /\b2\s*\+\s*2\b/.test(t)) continue;
      if (ramObj === 4 && (p < 70000 || p > 195000)) continue;
      if (ramObj === 8 && (esTop ? (p < 150000 || p > 410000) : (p < 150000 || p > 399999))) continue;
      if (t.includes("camon 30s pro") && p > 355000) continue;
      if (ramObj === 12 && (esTop ? (p < 300000 || p > 620000) : (p < 280000 || p > 520000))) continue;
      it._regla = `${ramObj}GB RAM real (${esTop ? "Top" : "Mid"})`;
      pushGrupo(`celu_${ramObj}_${esTop ? "top" : "std"}`, it, (esTop ? 20 : 0) - (p / 10000));
      continue;
    }

    if (modo === "hidro_baterias") {
      if (!/\bhidrolavadora\b/.test(t) || !/\b(inalambric|bateria|portatil|21v|24v|36v|48v)\b/.test(t)) continue;
      if (/\b(repuesto|boquilla|pico|manguera|filtro|bateria\s+sola|solo\s+bateria|cargador\s+solo|adaptador|espumador|lanza\s+sola)\b/.test(t)) continue;
      if (p < 12000 || p > 45000) continue;
      const nBat = detectarBateriasHidro(t);
      const bonusCal = (/\bbrushless\b/.test(t) ? 18 : 0) + (/\bvalija|maletin\b/.test(t) ? 10 : 0) + (/\b(30|35|40|45|50|60)\s*bar\b/.test(t) ? 12 : 0) + (desc * 0.8);
      it._baterias = nBat;
      it._regla = `Hidro Inalámbrica (${nBat === 2 ? "2 bat" : "1 bat"})`;
      pushGrupo(nBat === 2 ? "2_bat" : "1_bat", it, bonusCal - (p / 10000));
      continue;
    }

    if (modo === "piletas_litros") {
      if (!/\bpileta\b/.test(t)) continue;
      if (/\b(cobertor|cubre|bomba|filtro|escalera|barrefondo|cloro|parche|tapiz|lona|manguera|kit\s+limpieza|boya|red\s+saca|reparacion|repuesto|cano\s+de|esquinero|pelotero|inflable\s+bebe)\b/.test(t)) continue;
      const litros = extraerLitrosPileta(t);
      const esTop = PILETA_MARCA_TOP_RE.test(t);
      const ratio = litros > 0 ? (litros / p) * 1000 : 0;
      it._litros = litros;
      it._regla = litros > 0 ? `Pileta ${litros}L -${desc}%` : `Pileta -${desc}%`;
      pushGrupo("piletas", it, ratio + (esTop ? 15 : 0) + (desc * 0.5));
      continue;
    }

    // modo === "top_por_grupo"
    if (entry && entry.solo_bot) {
      let regla = evaluarReglasBot(it);
      if (!regla && String(entry.url || "").includes("casco-ece-22-06") &&
          /\bcasco\b/.test(t) && !CASCO_BAD_RE.test(t) && CASCO_MARCA_CONOCIDA_RE.test(t)) {
        const tipo = cascoTipo(t);
        const esTopCasco = cascoTop(t);
        if (tipo === "rebatible" && esTopCasco && p >= 60000 && p <= 194999) regla = "Casco Rebatible ECE 22.06 Top < $195k";
        else if (tipo === "rebatible" && !esTopCasco && p >= 45000 && p <= 134999) regla = "Casco Rebatible ECE 22.06 < $135k";
        else if (tipo === "cross" && esTopCasco && p >= 55000 && p <= 174999) regla = "Casco Cross ECE 22.06 Top < $175k";
        else if (tipo === "cross" && !esTopCasco && p >= 40000 && p <= 124999) regla = "Casco Cross ECE 22.06 < $125k";
        else if (tipo === "jet" && esTopCasco && p >= 35000 && p <= 109999) regla = "Casco Jet/Retro ECE 22.06 Top < $110k";
        else if (tipo === "jet" && !esTopCasco && p >= 25000 && p <= 89999) regla = "Casco Jet/Retro ECE 22.06 < $90k";
        else if (tipo === "integral" && esTopCasco && p >= 50000 && p <= 154999) regla = "Casco Integral ECE 22.06 Top < $155k";
        else if (tipo === "integral" && !esTopCasco && p >= 35000 && p <= 109999) regla = "Casco Integral ECE 22.06 < $110k";
        if (regla) it._requierePdpEce2206 = true;
      }
      if (!regla && String(entry.url || "").includes("con-wi-fi")) {
        regla = evaluarReglasBot({ ...it, titulo: `${it.titulo} wifi` });
      }
      if (!regla) continue;
      it._regla = regla;
      pushGrupo(regla, it, (desc * 2) - (p / 100000));
    } else if (entry && entry.categoria_filtro) {
      const resCat = evaluarCategoriaAutoMl(it, entry);
      if (!resCat) continue;
      it._regla = resCat.etiqueta;
      pushGrupo(resCat.grupo, it, (desc * 2) + (resCat.esTop ? 10 : 0) + (resCat.bonus || 0) - (p / 50000));
    }
  }

  for (const [k, arr] of grupos.entries()) {
    arr.sort((a, b) => (b._scoreAutoMl - a._scoreAutoMl) || (a.precio - b.precio));
    grupos.set(k, arr);
  }
  return { grupos, modo, maxPorGrupo, maxTotal };
}

function seleccionarGanadoresAutoMl(items, entry) {
  const { grupos, modo, maxPorGrupo, maxTotal } = prepararGruposAutoMl(items, entry);
  const out = [];
  if (modo === "todas") {
    return grupos.get("todas") || [];
  }
  if (modo === "piletas_litros") {
    const arr = grupos.get("piletas") || [];
    return arr.slice(0, maxTotal > 0 ? maxTotal : 2);
  }
  for (const arr of grupos.values()) {
    out.push(...arr.slice(0, maxPorGrupo > 0 ? maxPorGrupo : 2));
  }
  return maxTotal > 0 ? out.slice(0, maxTotal) : out;
}

const _pdpMlCache = new Map();
async function verificarPdpMl(item, opts = {}) {
  const cacheKey = `${item.uid}|${opts.ramObjetivo || 0}`;
  if (_pdpMlCache.has(cacheKey)) return _pdpMlCache.get(cacheKey);
  const ctrl = (typeof AbortController !== "undefined") ? new AbortController() : null;
  const timer = ctrl ? setTimeout(() => { try { ctrl.abort(); } catch (_) {} }, 10000) : null;
  try {
    const fetchOpts = {
      credentials: "include",
      headers: { Accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" },
    };
    if (ctrl) fetchOpts.signal = ctrl.signal;
    const resp = await fetch(item.link, fetchOpts);
    if (!resp.ok) {
      return { ok: false, pausada: false, precioPdp: 0, precioListaPdp: 0, vendedorOk: false, vendedorPdp: "", ramOk: true, eceOk: true, talles: [], ventas: 0, ramFisica: 0, motivo: `http_${resp.status}` };
    }
    const htmlText = await resp.text();
    const res = analizarPdpHtmlMl(htmlText, item, opts);
    _pdpMlCache.set(cacheKey, res);
    return res;
  } catch (err) {
    return { ok: false, pausada: false, precioPdp: 0, precioListaPdp: 0, vendedorOk: false, vendedorPdp: "", ramOk: true, ventas: 0, ramFisica: 0, motivo: "timeout_o_red" };
  } finally {
    if (timer) clearTimeout(timer);
  }
}

async function syncAutoMlEntriesFromGithub(silent = false) {
  try {
    const resp = await fetch(`${GITHUB_ML_BUSQUEDAS_URL}?t=${Date.now()}`, { cache: "no-store" });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const data = await resp.json();
    if (!Array.isArray(data)) throw new Error("Formato inválido");
    const entries = data.filter((x) => x && x.activo !== false && typeof x.url === "string" && x.url.includes("mercadolibre.com.ar"));
    if (entries.length === 0) throw new Error("Sin links activos en GitHub");
    const joined = entries.map((x) => x.url.trim()).join("\n");
    autoMlConfig.urls = joined;
    if (els.autoMlUrlsInput) els.autoMlUrlsInput.value = joined;
    await chrome.storage.local.set({ autoMlUrls: joined });
    if (!silent) setAutoMlStatus(`🔄 ${entries.length} búsqueda(s) sincronizadas desde GitHub.`, "ok");
    return entries;
  } catch (err) {
    if (!silent) setAutoMlStatus(`⚠️ No se pudo leer GitHub: ${err && err.message ? err.message : err}`, "err");
    return null;
  }
}

async function syncAutoMlFromGithub(silent = false) {
  const entries = await syncAutoMlEntriesFromGithub(silent);
  return entries ? entries.map((x) => x.url.trim()) : null;
}

const isAutoMlTab = typeof location !== "undefined" && String(location.search || "").includes("automl_tab=1");

function setAutoMlStatus(msg, kind = "info", persistRunning = null) {
  setStatus(msg, kind);
  if (els.autoMlStatus) {
    els.autoMlStatus.textContent = msg;
    els.autoMlStatus.classList.remove("hidden");
    if (kind === "err") {
      els.autoMlStatus.style.borderColor = "#ef4444";
      els.autoMlStatus.style.color = "#fecaca";
    } else if (kind === "ok") {
      els.autoMlStatus.style.borderColor = "#22c55e";
      els.autoMlStatus.style.color = "#bbf7d0";
    } else {
      els.autoMlStatus.style.borderColor = "#38bdf8";
      els.autoMlStatus.style.color = "#e0f2fe";
    }
  }
  if (persistRunning !== null && typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
    try {
      chrome.storage.local.set({ autoMlRunState: { running: Boolean(persistRunning), msg, kind, ts: Date.now() } });
    } catch (_) {}
  }
}

async function runAutoMlListScan() {
  // Chrome cierra el popup al cambiar de pestaña y mata el escaneo;
  // desde el popup abrimos una pestaña propia para que corra sin cortarse.
  if (!isAutoMlTab && typeof chrome !== "undefined" && chrome.tabs && typeof chrome.tabs.create === "function" && chrome.runtime && typeof chrome.runtime.getURL === "function") {
    const tabUrl = chrome.runtime.getURL("popup.html?automl_tab=1&autostart=1");
    setAutoMlStatus("🚀 Abriendo Auto-ML en pestaña dedicada para que no se corte...", "ok", true);
    chrome.tabs.create({ url: tabUrl, active: true });
    return;
  }
  let selfTabId = null;
  let selfWinId = null;
  if (typeof chrome !== "undefined" && chrome.tabs && typeof chrome.tabs.getCurrent === "function") {
    try {
      const curSelf = await new Promise((resolve) => chrome.tabs.getCurrent((t) => resolve(t || null)));
      if (curSelf) {
        selfTabId = curSelf.id || null;
        selfWinId = curSelf.windowId || null;
      }
    } catch (_) {}
  }
  if (els.runAutoMlBtn) {
    els.runAutoMlBtn.disabled = true;
    els.runAutoMlBtn.textContent = "⏳ Escaneando...";
  }
  setAutoMlStatus("🔄 Sincronizando lista desde GitHub...", "info", true);
  const searchLogs = [];
  const pushSearchLog = (line) => {
    searchLogs.push(line);
    if (els.autoMlLog) {
      els.autoMlLog.textContent = searchLogs.join("\n");
      els.autoMlLog.classList.remove("hidden");
      els.autoMlLog.scrollTop = els.autoMlLog.scrollHeight;
    }
  };
  if (els.autoMlLog) {
    els.autoMlLog.textContent = "";
    els.autoMlLog.classList.add("hidden");
  }
  if (els.autoMlGeminiWrap) els.autoMlGeminiWrap.classList.add("hidden");
  if (els.autoMlGeminiList) els.autoMlGeminiList.value = "";

  const allSeenMap = new Map();
  const ganadoresFinales = [];
  let captchaStopMsg = "";
  let sentCount = 0;
  let totalSecCount = 0;
  let lastAffReason = "";
  let busquedasOk = 0;
  let busquedasConError = 0;
  let busquedasVacias = 0;
  let candidatosPrePdp = 0;
  let rechazadosVendedor = 0;
  let rechazadosRam = 0;
  let rechazadosPrecioPdp = 0;
  let bloqueadosAfiliado = 0;
  let scanWinId = null;
  let scanTabId = null;

  const canUseBgTab = (
    typeof chrome !== "undefined" &&
    ((chrome.windows && typeof chrome.windows.create === "function") || (chrome.tabs && typeof chrome.tabs.create === "function")) &&
    chrome.scripting &&
    typeof chrome.scripting.executeScript === "function"
  );

  const esUrlKeywordMl = (u) => {
    try {
      const path = new URL(String(u || "")).pathname;
      return !/\/_(?:OrderId|CostoEnvio|PriceRange|Discount|Container|Desde)/i.test(path);
    } catch (_) {
      return true;
    }
  };

  const abrirVentanaEscaneo = async (targetUrl) => {
    if (typeof chrome !== "undefined" && chrome.windows && typeof chrome.windows.create === "function") {
      try {
        const win = await chrome.windows.create({
          url: targetUrl,
          type: "normal",
          width: 1020,
          height: 700,
          left: 40,
          top: 40,
          focused: true,
        });
        if (win && win.id && Array.isArray(win.tabs) && win.tabs[0] && win.tabs[0].id) {
          scanWinId = win.id;
          scanTabId = win.tabs[0].id;
          return true;
        }
      } catch (_) {}
    }
    if (typeof chrome !== "undefined" && chrome.tabs && typeof chrome.tabs.create === "function") {
      const created = await chrome.tabs.create({ url: targetUrl, active: true });
      if (created && created.id) {
        scanWinId = null;
        scanTabId = created.id;
        return true;
      }
    }
    return false;
  };

  const escanearViaTabOculta = async (targetUrl, isFirstPage = true) => {
    if (!canUseBgTab) return { items: [], nextUrl: "", cardsCount: 0, stoppedReason: "", noResults: false, tabErr: "no_tabs_api" };
    try {
      let navOk = false;
      let triedSameOriginFetch = false;
      if (!scanTabId) {
        if (await abrirVentanaEscaneo(targetUrl)) {
          navOk = await waitTabComplete(scanTabId, 12000, false, true);
        }
      } else {
        // Fast-path: una vez abierta la pestaña ML, probar fetch() same-origin SIN navegar ni robar foco
        await new Promise((r) => setTimeout(r, 350 + Math.floor(Math.random() * 300)));
        triedSameOriginFetch = true;
        try {
          const fExecFast = await chrome.scripting.executeScript({
            target: { tabId: scanTabId },
            func: extraerUrlPorFetch,
            args: [targetUrl],
          });
          const fFast = fExecFast && fExecFast[0] ? fExecFast[0].result : null;
          if (fFast && fFast.blocked) {
            return { items: [], nextUrl: "", cardsCount: 0, stoppedReason: fFast.reason || "ML pidió verificación", noResults: false, tabErr: "" };
          }
          if (fFast && Array.isArray(fFast.items) && fFast.items.length > 0) {
            return {
              items: fFast.items,
              nextUrl: String(fFast.nextUrl || ""),
              cardsCount: Number(fFast.cardsCount) || fFast.items.length,
              stoppedReason: "",
              noResults: false,
              tabErr: "",
              viaFetchMl: true,
            };
          }
        } catch (_) {}

        if (typeof chrome.tabs.update === "function") {
          navOk = await navigateTabAndWait(scanTabId, targetUrl, 12000);
          if (!navOk) {
            // Si la ventana/tab fue cerrada o no respondió, recrearla una vez
            let alive = false;
            try {
              alive = await new Promise((resolve) => {
                chrome.tabs.get(scanTabId, (t) => resolve(Boolean(t && t.id && !(chrome.runtime && chrome.runtime.lastError))));
              });
            } catch (_) { alive = false; }
            if (!alive) {
              scanWinId = null;
              scanTabId = null;
              if (await abrirVentanaEscaneo(targetUrl)) {
                navOk = await waitTabComplete(scanTabId, 12000, false, true);
              }
            }
          }
        }
      }
      if (!scanTabId) return { items: [], nextUrl: "", cardsCount: 0, stoppedReason: "", noResults: false, tabErr: "tab_create_fail" };
      const pollDelays = [600, 1000, 1400];
      let payload = null;
      let items = [];
      let stoppedReason = "";
      for (let attempt = 0; attempt < pollDelays.length; attempt++) {
        await new Promise((r) => setTimeout(r, pollDelays[attempt]));
        const execRes = await chrome.scripting.executeScript({
          target: { tabId: scanTabId },
          func: extraerDePaginaML,
        });
        payload = execRes && execRes[0] ? execRes[0].result : null;
        items = (payload && Array.isArray(payload.items)) ? payload.items : [];
        stoppedReason = (payload && payload.stoppedReason) ? String(payload.stoppedReason) : "";
        if (items.length === 0 && !stoppedReason && !(payload && payload.noResults)) {
          try {
            const mainExec = await chrome.scripting.executeScript({
              target: { tabId: scanTabId },
              world: "MAIN",
              func: extraerDesdeMainWorldML,
            });
            const mainRes = mainExec && mainExec[0] ? mainExec[0].result : null;
            if (mainRes && Array.isArray(mainRes.items) && mainRes.items.length > 0) {
              return {
                items: mainRes.items,
                nextUrl: String(mainRes.nextUrl || (payload && payload.nextUrl) || ""),
                cardsCount: Number(mainRes.cardsCount) || mainRes.items.length,
                stoppedReason: "",
                noResults: false,
                tabErr: "",
                viaMainWorld: true,
              };
            }
          } catch (_) {}
        }
        if (items.length > 0 || stoppedReason || (payload && payload.noResults)) break;
      }
      if (!triedSameOriginFetch && items.length === 0 && !stoppedReason && !(payload && payload.noResults)) {
        try {
          const fExec = await chrome.scripting.executeScript({
            target: { tabId: scanTabId },
            func: extraerUrlPorFetch,
            args: [targetUrl],
          });
          const fRes = fExec && fExec[0] ? fExec[0].result : null;
          if (fRes && fRes.blocked) {
            stoppedReason = fRes.reason || "ML pidió verificación";
          } else if (fRes && Array.isArray(fRes.items) && fRes.items.length > 0) {
            return {
              items: fRes.items,
              nextUrl: String(fRes.nextUrl || ""),
              cardsCount: Number(fRes.cardsCount) || fRes.items.length,
              stoppedReason: "",
              noResults: false,
              tabErr: "",
            };
          }
        } catch (_) {}
      }
      if (isFirstPage && payload && payload.noResults && !stoppedReason) {
        // Reintento único y rápido si ML devolvió "no encontramos resultados"
        await new Promise((r) => setTimeout(r, 2500));
        await navigateTabAndWait(scanTabId, targetUrl, 12000);
        await new Promise((r) => setTimeout(r, 900));
        const retryRes = await chrome.scripting.executeScript({
          target: { tabId: scanTabId },
          func: extraerDePaginaML,
        });
        payload = retryRes && retryRes[0] ? retryRes[0].result : null;
        items = (payload && Array.isArray(payload.items)) ? payload.items : [];
        stoppedReason = (payload && payload.stoppedReason) ? String(payload.stoppedReason) : "";
      }
      if (!payload || typeof payload !== "object") {
        return { items: [], nextUrl: "", cardsCount: 0, stoppedReason, noResults: false, tabErr: navOk ? "tab_no_payload" : "tab_timeout" };
      }
      const noResults = Boolean(payload.noResults);
      const diagStr = payload.diag ? String(payload.diag) : "";
      return {
        items,
        nextUrl: String(payload.nextUrl || ""),
        cardsCount: Number(payload.cardsCount) || items.length,
        stoppedReason,
        noResults,
        tabErr: items.length === 0 ? (noResults ? "ml_sin_resultados" : (diagStr ? `tab_0p[${diagStr}]` : (navOk ? "tab_0p" : "tab_timeout"))) : "",
      };
    } catch (err) {
      const msg = String(err && err.message ? err.message : err).slice(0, 60);
      console.warn("[Auto-ML] Fallback ventana escaneo falló:", msg);
      scanWinId = null;
      scanTabId = null;
      return { items: [], nextUrl: "", cardsCount: 0, stoppedReason: "", noResults: false, tabErr: `tab_err:${msg}` };
    }
  };

  try {
    const ghEntries = await syncAutoMlEntriesFromGithub(true);
    let entries = [];
    if (ghEntries && ghEntries.length > 0) {
      entries = ghEntries;
    } else {
      const rawText = String(els.autoMlUrlsInput ? els.autoMlUrlsInput.value : autoMlConfig.urls);
      entries = rawText
        .split(/\r?\n/)
        .map((l) => l.trim())
        .filter((l) => l.startsWith("http") && l.toLowerCase().includes("mercadolibre.com.ar"))
        .map((url, idx) => ({
          nombre: `Link ${idx + 1}`,
          url,
          max_paginas: 3,
          modo: "top_por_grupo",
          solo_bot: els.autoMlSoloBotCheck ? Boolean(els.autoMlSoloBotCheck.checked) : true,
          max_por_grupo: 2,
        }));
    }
    if (entries.length === 0) {
      setAutoMlStatus("⚠️ Pegá al menos 1 link válido de mercadolibre.com.ar.", "err");
      return;
    }
    const pagesCap = Math.min(6, Math.max(1, parseInt(els.autoMlPagesInput ? els.autoMlPagesInput.value : autoMlConfig.pages, 10) || 3));
    const useSoloOficial = els.autoMlSoloOficialCheck ? Boolean(els.autoMlSoloOficialCheck.checked) : false;
    const useResetManual = els.autoMlResetCheck ? Boolean(els.autoMlResetCheck.checked) : true;
    activeScanKey = "__AUTO_ML_LIST__";

    for (let uIdx = 0; uIdx < entries.length; uIdx++) {
      const entry = entries[uIdx];
      const maxPags = Math.min(pagesCap, Math.max(1, Number(entry.max_paginas) || pagesCap));
      let curUrl = String(entry.url || "").split("#")[0].trim();
      const startOff = (typeof currentOffsetFromUrl === "function") ? currentOffsetFromUrl(curUrl) : 1;
      const itemsEntry = [];
      const entrySeen = new Set();
      let entryError = false;
      let entryUsedTab = false;
      let lastFetchDiag = "";
      let lastTabDiag = "";

      for (let p = 1; p <= maxPags; p++) {
        if (els.counterLabel) {
          els.counterLabel.textContent = `${uIdx + 1}/${entries.length} · ${entry.etiqueta || entry.nombre} · p${p}/${maxPags}`;
        }
        setAutoMlStatus(`🤖 [${uIdx + 1}/${entries.length}] ${entry.nombre} (pág ${p}/${maxPags}) · Enviadas: ${sentCount}`, "info", true);
        let parsed = { items: [], nextUrl: "", cardsCount: 0 };
        let needTabFallback = false;

        if (entryUsedTab && p > 1 && canUseBgTab) {
          needTabFallback = true;
        } else if (esUrlKeywordMl(curUrl) && canUseBgTab) {
          // URLs con keyword sufren soft-ban si primero les pegamos con fetch() CORS
          needTabFallback = true;
          lastFetchDiag = "kw_tab";
        } else {
          try {
            const resp = await fetch(curUrl, {
              credentials: "include",
              headers: { Accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" },
            });
            const fLow = (resp.url || "").toLowerCase();
            if (fLow.includes("account-verification") || fLow.includes("/login") || fLow.includes("captcha")) {
              captchaStopMsg = `ML pidió verificación/login en "${entry.nombre}"`;
              break;
            }
            if (!resp.ok) {
              needTabFallback = true;
              lastFetchDiag = `http_${resp.status}`;
              console.warn(`[Auto-ML] HTTP ${resp.status} en "${entry.nombre}" (pág ${p}) — pruebo tab oculta`);
            } else {
              const htmlText = await resp.text();
              if (
                /account-verification|suspicious_traffic|g-recaptcha|hcaptcha|cf-turnstile/i.test(htmlText) &&
                !htmlText.includes("poly-card") &&
                !htmlText.includes("__PRELOADED_STATE__") &&
                !htmlText.includes("_n.ctx.r")
              ) {
                captchaStopMsg = `ML mostró verificación en "${entry.nombre}"`;
                break;
              }
              parsed = parseMlHtmlInPopup(htmlText, curUrl);
              if (!parsed.items || parsed.items.length === 0) {
                needTabFallback = true;
                lastFetchDiag = "fetch_0p";
              }
            }
          } catch (err) {
            needTabFallback = true;
            lastFetchDiag = "net_err";
            console.warn(`[Auto-ML] Error red en "${entry.nombre}":`, err && err.message ? err.message : err);
          }
        }

        if (needTabFallback && canUseBgTab) {
          const tabRes = await escanearViaTabOculta(curUrl, p === 1, `[${uIdx + 1}/${entries.length}] ${entry.nombre}`);
          if (tabRes.stoppedReason) {
            captchaStopMsg = `${tabRes.stoppedReason} en "${entry.nombre}"`;
            break;
          }
          if (tabRes.items.length > 0) {
            parsed = tabRes;
            entryUsedTab = true;
          } else if (parsed.items.length === 0) {
            if (tabRes.noResults && p === 1) {
              lastTabDiag = "ml_sin_resultados";
            } else {
              lastTabDiag = tabRes.tabErr || "tab_0p";
              if (p === 1) entryError = true;
            }
          }
        } else if (needTabFallback && (!parsed.items || parsed.items.length === 0)) {
          entryError = true;
          break;
        }

        const entrySoloOficial = useSoloOficial || Boolean(entry.solo_oficial);
        for (const it of parsed.items) {
          if (entrySoloOficial && !it.es_tienda_oficial) continue;
          if (!entrySeen.has(it.uid)) {
            entrySeen.add(it.uid);
            itemsEntry.push(it);
          }
          if (!allSeenMap.has(it.uid)) allSeenMap.set(it.uid, it);
        }
        if (parsed.cardsCount === 0 && parsed.items.length === 0) break;
        if (p < maxPags) {
          if (parsed.nextUrl) {
            curUrl = parsed.nextUrl.split("#")[0];
          } else if (parsed.items.length >= 40 && typeof buildNextDesdeUrl === "function") {
            curUrl = buildNextDesdeUrl(curUrl, startOff + p * 48);
          } else {
            break;
          }
          await new Promise((r) => setTimeout(r, 650 + Math.floor(Math.random() * 450)));
        }
      }
      if (captchaStopMsg) {
        busquedasConError++;
        pushSearchLog(`✕ ${entry.nombre}: ${captchaStopMsg}`);
        break;
      }
      if (itemsEntry.length === 0) {
        if (entryError) {
          busquedasConError++;
          const diagDetail = [lastFetchDiag, lastTabDiag].filter(Boolean).join(", ");
          pushSearchLog(`✕ ${entry.nombre}: error${diagDetail ? ` (${diagDetail})` : ""}`);
        } else {
          busquedasOk++;
          busquedasVacias++;
          pushSearchLog(`○ ${entry.nombre}: 0p${lastTabDiag ? ` (${lastTabDiag})` : ""}`);
        }
        continue;
      }
      if (entryError) busquedasConError++;
      else busquedasOk++;

      const { grupos, modo, maxPorGrupo, maxTotal } = prepararGruposAutoMl(itemsEntry, entry);
      const optsPdp = {
        bestSellers: String(entry.url || "").includes("BestSellers_YES"),
        esColeccionable: /funko|mcfarlane|banpresto/i.test(String(entry.nombre || "")),
      };
      if (entry.verificar_pdp_ram) optsPdp.ramObjetivo = entry.ram_objetivo;
      const verificadosEntry = [];
      let entryCand = 0;
      let entryRejPrecio = 0;
      let entryRejVend = 0;
      let entryRejRam = 0;
      let entryRejAff = 0;
      let entryRejTg = 0;
      let entryRejEce = 0;
      let entryYaEnviados = 0;
      let entrySent = 0;
      let poolList = [];
      if (modo === "todas") {
        poolList = [{ arr: grupos.get("todas") || [], cap: maxTotal > 0 ? maxTotal : 25 }];
      } else if (modo === "piletas_litros") {
        poolList = [{ arr: grupos.get("piletas") || [], cap: maxTotal > 0 ? maxTotal : 2 }];
      } else {
        for (const arr of grupos.values()) {
          poolList.push({ arr, cap: maxPorGrupo > 0 ? maxPorGrupo : 2 });
        }
      }
      const totalPoolCap = poolList.reduce((acc, g) => acc + Math.min(g.arr.length, g.cap), 0);

      for (const { arr, cap } of poolList) {
        let elegidosGrupo = 0;
        for (const cand of arr) {
          if (elegidosGrupo >= cap) break;
          if (!useResetManual && isSentRecently(cand.uid)) {
            entryYaEnviados++;
            continue;
          }
          candidatosPrePdp++;
          entryCand++;
          setAutoMlStatus(`🔍 [${uIdx + 1}/${entries.length}] ${entry.nombre}: verificando PDP ${entryCand}/${Math.max(entryCand, totalPoolCap)} · OK: ${verificadosEntry.length} · Enviadas: ${sentCount}`, "info", true);
          const candOptsPdp = cand._requierePdpEce2206 ? { ...optsPdp, requiereEce2206: true } : optsPdp;
          const verif = await verificarPdpMl(cand, candOptsPdp);
          await new Promise((r) => setTimeout(r, 200));
          if (verif.pausada) {
            rechazadosPrecioPdp++;
            entryRejPrecio++;
            continue;
          }
          if (!verif.ok) {
            if (!verif.vendedorOk) {
              rechazadosVendedor++;
              entryRejVend++;
            } else if (!verif.ramOk) {
              rechazadosRam++;
              entryRejRam++;
            } else if (verif.eceOk === false) {
              entryRejEce++;
            }
            continue;
          }
          if (verif.vendedorPdp) {
            cand.vendedor = verif.vendedorPdp;
          }
          if (Array.isArray(verif.talles) && verif.talles.length > 0) {
            cand.talles = verif.talles;
          }
          if (verif.precioPdp > 0) {
            const precioListado = cand.precio;
            cand.precio = verif.precioPdp;
            if (verif.precioListaPdp > cand.precio) {
              cand.precio_lista = verif.precioListaPdp;
              cand.descuento = Math.round(((cand.precio_lista - cand.precio) / cand.precio_lista) * 100);
            }
            const recheck = prepararGruposAutoMl([cand], entry);
            if (recheck.grupos.size === 0 || verif.precioPdp > precioListado * 1.15) {
              rechazadosPrecioPdp++;
              entryRejPrecio++;
              continue;
            }
            const firstArr = recheck.grupos.values().next().value;
            if (firstArr && firstArr[0] && firstArr[0]._regla) {
              cand._regla = firstArr[0]._regla;
            }
          }
          if (modo === "hidro_baterias" && verif.bateriaCount) {
            cand._regla = `Hidro Inalámbrica (${verif.bateriaCount === 2 ? "2 bat" : "1 bat"})`;
          }
          if (modo === "piletas_litros" && verif.litros > 0) {
            cand._regla = `Pileta ${verif.litros}L -${cand.descuento || 0}%`;
          }
          if (entry.etiqueta && cand._regla) {
            cand._regla = `${entry.etiqueta} · ${cand._regla}`;
          }
          verificadosEntry.push(cand);
          ganadoresFinales.push(cand);
          elegidosGrupo++;
        }
      }

      if (verificadosEntry.length > 0 && tgConfig.token && tgConfig.chatId) {
        setAutoMlStatus(`🔗 [${uIdx + 1}/${entries.length}] ${entry.nombre}: generando /sec/ para ${verificadosEntry.length} oferta(s)...`, "info", true);
        const affSum = await prepararLinksAfiliado(verificadosEntry);
        totalSecCount += affSum.secCount || 0;
        if (affSum.reason && affSum.reason !== "ok" && affSum.reason !== "skipped") {
          lastAffReason = affSum.reason;
        }
        const aEnviar = affConfig.requireAff
          ? verificadosEntry.filter((it) => hasAffiliate(it))
          : verificadosEntry;
        if (affConfig.requireAff && aEnviar.length < verificadosEntry.length) {
          const frenadas = verificadosEntry.length - aEnviar.length;
          bloqueadosAfiliado += frenadas;
          entryRejAff += frenadas;
          if (affConfig.autoSec) {
            setAutoMlStatus(`⚠️ No se pudo generar /sec/... (${lastAffReason || "sin_link"}) — ${bloqueadosAfiliado} frenada(s)`, "err", true);
          }
        }
        const tgDelay = String(tgConfig.chatId || "").trim().startsWith("-100") ? 2200 : 700;
        for (const it of aEnviar) {
          it._primeraVez = !historicoSet.has(it.uid);
          setAutoMlStatus(`📤 [${uIdx + 1}/${entries.length}] ${entry.nombre}: enviando ${entrySent + 1}/${aEnviar.length} a Telegram...`, "info", true);
          try {
            if (await sendOneToTelegram(it)) {
              vistosMap[it.uid] = { exp: Date.now() + TTL_VISTOS_MS, precio: it.precio };
              historicoSet.add(it.uid);
              sentCount++;
              entrySent++;
              await new Promise((r) => setTimeout(r, tgDelay));
            }
          } catch (_) {
            entryRejTg++;
          }
        }
        await chrome.storage.local.set({
          vistos_ml_ext: vistosMap,
          historico_ml_ext: Array.from(historicoSet).slice(-15000),
        });
      }

      const rejParts = [];
      if (entryRejPrecio > 0) rejParts.push(`-${entryRejPrecio} precio`);
      if (entryRejVend > 0) rejParts.push(`-${entryRejVend} vend`);
      if (entryRejRam > 0) rejParts.push(`-${entryRejRam} ram`);
      if (entryRejEce > 0) rejParts.push(`-${entryRejEce} ece`);
      if (entryRejAff > 0) rejParts.push(`-${entryRejAff} aff`);
      if (entryRejTg > 0) rejParts.push(`-${entryRejTg} tg`);
      if (entryYaEnviados > 0) rejParts.push(`${entryYaEnviados} ya env`);
      const icon = entrySent > 0 ? "✓" : (entryCand > 0 ? "•" : "·");
      const viaTab = entryUsedTab ? " [tab]" : "";
      pushSearchLog(
        `${icon} ${entry.nombre}${viaTab}: ${itemsEntry.length}p | ${entryCand}c | ${entrySent}env${rejParts.length ? ` (${rejParts.join(", ")})` : ""}`
      );
    }

    rawItems = Array.from(allSeenMap.values());
    filteredItems = ganadoresFinales;
    selectedUids.clear();
    renderList();

    if (ganadoresFinales.length > 0 && els.autoMlGeminiList) {
      const fmtArs = (n) => "$" + Math.round(Number(n) || 0).toLocaleString("es-AR");
      const geminiLines = [
        "Compará estos productos de Mercado Libre Argentina con sus precios reales e históricos en Argentina (indicá APROBADA, REVISAR o DESCARTADA):",
        ...ganadoresFinales.map((it, idx) => {
          const desc = Number(it.descuento) || 0;
          const marcaCand = String(it.marca || it.vendedor || "").trim();
          const tituloNorm = norm(it.titulo);
          const marcaTxt = (marcaCand && !tituloNorm.includes(norm(marcaCand))) ? ` (${marcaCand})` : "";
          const descTxt = desc > 0 ? ` (-${desc}%)` : "";
          return `${idx + 1}. ${it.titulo}${marcaTxt} — ${fmtArs(it.precio)}${descTxt}`;
        }),
      ];
      els.autoMlGeminiList.value = geminiLines.join("\n");
      if (els.autoMlGeminiWrap) els.autoMlGeminiWrap.classList.remove("hidden");
    } else if (els.autoMlGeminiWrap) {
      els.autoMlGeminiWrap.classList.add("hidden");
    }

    if (ganadoresFinales.length > 0 && !(tgConfig.token && tgConfig.chatId)) {
      ganadoresFinales.forEach((i) => selectedUids.add(i.uid));
      renderList();
      setAutoMlStatus(`⚠️ Configurá Telegram en ⚙️ Config para enviar ${ganadoresFinales.length} oferta(s) nueva(s) de Auto-ML.`, "err", false);
    } else {
      const affInfo = totalSecCount > 0
        ? ` | /sec/: ${totalSecCount}`
        : (lastAffReason ? ` | afiliado: ${lastAffReason}` : "");
      const warnAff = (bloqueadosAfiliado > 0 && affConfig.requireAff && affConfig.autoSec)
        ? ` · ⚠️ ${bloqueadosAfiliado} frenada(s) sin /sec/ (${lastAffReason || "sin_link"})`
        : "";
      const diag = `búsq OK ${busquedasOk}/${entries.length}, vacías ${busquedasVacias}, err ${busquedasConError}, cand ${candidatosPrePdp}, -prec ${rechazadosPrecioPdp}, -vend ${rechazadosVendedor}, -ram ${rechazadosRam}`;
      setAutoMlStatus(
        `🤖 Auto-ML listo: ${diag}, pubs ${rawItems.length}, Enviadas: ${sentCount}${affInfo}${warnAff}${captchaStopMsg ? " · Corte: " + captchaStopMsg : ""}`,
        (captchaStopMsg || bloqueadosAfiliado > 0) ? "err" : "ok",
        false
      );
    }
  } catch (err) {
    setAutoMlStatus(`❌ Error en Auto-ML: ${err && err.message ? err.message : err}`, "err", false);
  } finally {
    if (scanWinId && typeof chrome !== "undefined" && chrome.windows && typeof chrome.windows.remove === "function") {
      try {
        await chrome.windows.remove(scanWinId);
      } catch (_) {}
      scanWinId = null;
      scanTabId = null;
    } else if (scanTabId && typeof chrome !== "undefined" && chrome.tabs && typeof chrome.tabs.remove === "function") {
      try {
        await chrome.tabs.remove(scanTabId);
      } catch (_) {}
      scanTabId = null;
    }
    if (_autoMlLbTabCreatedByUs && _autoMlLbTabId && typeof chrome !== "undefined" && chrome.tabs && typeof chrome.tabs.remove === "function") {
      try {
        await chrome.tabs.remove(_autoMlLbTabId);
      } catch (_) {}
      _autoMlLbTabId = null;
      _autoMlLbTabCreatedByUs = false;
    }
    if (selfWinId && typeof chrome !== "undefined" && chrome.windows && typeof chrome.windows.update === "function") {
      try {
        await chrome.windows.update(selfWinId, { focused: true });
      } catch (_) {}
    }
    if (selfTabId && typeof chrome !== "undefined" && chrome.tabs && typeof chrome.tabs.update === "function") {
      try {
        await chrome.tabs.update(selfTabId, { active: true });
      } catch (_) {}
    }
    if (els.runAutoMlBtn) {
      els.runAutoMlBtn.disabled = false;
      els.runAutoMlBtn.textContent = "▶️ Escanear y enviar";
    }
  }
}

async function loadStorage() {
  const data = await chrome.storage.local.get([
    "tgToken", "tgChatId", "tgAutoTopic",
    "tgTopicElectro", "tgTopicHardware", "tgTopicDeportes", "tgTopicVarios", "tgTopicMl",
    "vistos_ml_ext", "historico_ml_ext",
    "mlMattWord", "mlMattTool", "mlRequireAff", "mlAutoSec", "mlAffSample",
    "autoMlUrls", "autoMlPages", "autoMlInterval", "autoMlSoloBot", "autoMlSoloOficial", "autoMlReset",
  ]);
  tgConfig.token = (data.tgToken || "").trim();
  tgConfig.chatId = (data.tgChatId || "").trim();
  tgConfig.autoTopic = data.tgAutoTopic === undefined ? true : Boolean(data.tgAutoTopic);
  tgConfig.topicElectro = String(data.tgTopicElectro || "2").trim();
  tgConfig.topicHardware = String(data.tgTopicHardware || "3").trim();
  tgConfig.topicDeportes = String(data.tgTopicDeportes || "4").trim();
  tgConfig.topicVarios = String(data.tgTopicVarios || "5").trim();
  tgConfig.topicMl = parseTopicMlInput(data.tgTopicMl || "");
  els.tgTokenInput.value = tgConfig.token;
  els.tgChatIdInput.value = tgConfig.chatId;
  if (els.autoTopicCheck) els.autoTopicCheck.checked = tgConfig.autoTopic;
  if (els.topicElectroInput) els.topicElectroInput.value = tgConfig.topicElectro;
  if (els.topicHardwareInput) els.topicHardwareInput.value = tgConfig.topicHardware;
  if (els.topicDeportesInput) els.topicDeportesInput.value = tgConfig.topicDeportes;
  if (els.topicVariosInput) els.topicVariosInput.value = tgConfig.topicVarios;
  if (els.topicMlInput) els.topicMlInput.value = tgConfig.topicMl;

  affConfig.mattWord = (data.mlMattWord || "").trim();
  affConfig.mattTool = (data.mlMattTool || "").trim();
  affConfig.requireAff = Boolean(data.mlRequireAff);
  affConfig.autoSec = data.mlAutoSec === undefined ? true : Boolean(data.mlAutoSec);
  if (els.affSampleInput && data.mlAffSample) els.affSampleInput.value = String(data.mlAffSample).trim();
  if (els.mattWordInput) els.mattWordInput.value = affConfig.mattWord;
  if (els.mattToolInput) els.mattToolInput.value = affConfig.mattTool;
  if (els.requireAffCheck) els.requireAffCheck.checked = affConfig.requireAff;
  if (els.autoSecCheck) els.autoSecCheck.checked = affConfig.autoSec;

  autoMlConfig.urls = (typeof data.autoMlUrls === "string" && data.autoMlUrls.trim()) ? data.autoMlUrls.trim() : DEFAULT_AUTO_ML_URLS;
  autoMlConfig.pages = Math.min(6, Math.max(1, parseInt(data.autoMlPages, 10) || 4));
  autoMlConfig.interval = parseInt(data.autoMlInterval, 10) || 0;
  autoMlConfig.soloBot = data.autoMlSoloBot === undefined ? true : Boolean(data.autoMlSoloBot);
  autoMlConfig.soloOficial = Boolean(data.autoMlSoloOficial);
  autoMlConfig.reset = data.autoMlReset === undefined ? true : Boolean(data.autoMlReset);
  if (els.autoMlUrlsInput) els.autoMlUrlsInput.value = autoMlConfig.urls;
  if (els.autoMlPagesInput) els.autoMlPagesInput.value = String(autoMlConfig.pages);
  if (els.autoMlIntervalSelect) els.autoMlIntervalSelect.value = String(autoMlConfig.interval);
  if (els.autoMlSoloBotCheck) els.autoMlSoloBotCheck.checked = autoMlConfig.soloBot;
  if (els.autoMlSoloOficialCheck) els.autoMlSoloOficialCheck.checked = autoMlConfig.soloOficial;
  if (els.autoMlResetCheck) els.autoMlResetCheck.checked = autoMlConfig.reset;

  const now = Date.now();
  const rawV = data.vistos_ml_ext || {};
  vistosMap = {};
  for (const [k, v] of Object.entries(rawV)) {
    if (v && v.exp > now) vistosMap[k] = v;
  }
  historicoSet = new Set(Array.isArray(data.historico_ml_ext) ? data.historico_ml_ext : []);
}

if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", async () => {
    [
      "toggleAutoMlBtn", "autoMlPanel", "autoMlUrlsInput", "autoMlPagesInput",
      "autoMlIntervalSelect", "autoMlSoloBotCheck", "autoMlSoloOficialCheck", "autoMlResetCheck",
      "syncAutoMlGithubBtn", "saveAutoMlBtn", "runAutoMlBtn", "autoMlStatus", "autoMlLog",
      "autoMlGeminiWrap", "autoMlGeminiList", "copyAutoMlGeminiBtn",
      "toggleConfigBtn", "configPanel", "tgTokenInput", "tgChatIdInput",
      "autoTopicCheck", "topicElectroInput", "topicHardwareInput", "topicDeportesInput", "topicVariosInput",
      "topicMlInput", "detectTopicMlBtn",
      "affSampleInput", "mattWordInput", "mattToolInput", "autoSecCheck",
      "requireAffCheck", "detectAffTagBtn", "openLinkBuilderBtn",
      "saveConfigBtn", "clearHistoryBtn", "presetSelect", "precioMaxInput",
      "soloBotCheck", "soloOficialCheck", "soloNuevosCheck", "excluirBasuraCheck", "keywordInput",
      "topicOverrideSelect",
      "counterLabel", "selectAllBtn", "selectNoneBtn", "scan4Btn", "reloadBtn",
      "resultsList", "statusBar", "copySelectedBtn", "sendTelegramBtn",
    ].forEach((id) => { els[id] = $(id); });

    await loadStorage();

    if (isAutoMlTab) {
      document.body.style.width = "680px";
      document.body.style.margin = "16px auto";
      if (els.autoMlPanel) els.autoMlPanel.classList.remove("hidden");
      if (String(location.search || "").includes("autostart=1")) {
        setTimeout(() => { runAutoMlListScan(); }, 150);
      }
    } else if (chrome && chrome.storage && chrome.storage.local) {
      try {
        const stData = await chrome.storage.local.get(["autoMlRunState"]);
        const st = stData && stData.autoMlRunState;
        if (st && st.msg && (Date.now() - Number(st.ts || 0)) < 10 * 60 * 1000) {
          const prefix = st.running ? "🟢 Corriendo en pestaña: " : "";
          setAutoMlStatus(`${prefix}${st.msg}`, st.kind || "info");
        }
      } catch (_) {}
    }

    // Actualización en vivo mientras background.js recorre págs 1..4
    if (chrome && chrome.runtime && chrome.runtime.onMessage) {
      chrome.runtime.onMessage.addListener((msg) => {
        if (!msg || msg.type !== "SCAN_PROGRESS") return;
        if (activeScanKey && msg.scanKey && msg.scanKey !== activeScanKey) return;
        if (Array.isArray(msg.items) && msg.items.length > 0) {
          rawItems = msg.items;
          applyFiltersAndRender();
        }
        if (msg.loadingPage) {
          els.counterLabel.textContent = `Leyendo pág ${msg.loadingPage}/${msg.limitPages}...`;
          setStatus(`Leyendo pág ${msg.loadingPage}/${msg.limitPages} en 2º plano... (${rawItems.length} pubs)`, "info");
        }
      });
    }

    if (els.toggleAutoMlBtn && els.autoMlPanel) {
      els.toggleAutoMlBtn.addEventListener("click", () => {
        els.configPanel.classList.add("hidden");
        els.autoMlPanel.classList.toggle("hidden");
      });
    }
    if (els.syncAutoMlGithubBtn) {
      els.syncAutoMlGithubBtn.addEventListener("click", () => syncAutoMlFromGithub(false));
    }
    if (els.saveAutoMlBtn) {
      els.saveAutoMlBtn.addEventListener("click", async () => {
        autoMlConfig.urls = els.autoMlUrlsInput ? els.autoMlUrlsInput.value.trim() : DEFAULT_AUTO_ML_URLS;
        autoMlConfig.pages = Math.min(6, Math.max(1, parseInt(els.autoMlPagesInput ? els.autoMlPagesInput.value : "4", 10) || 4));
        autoMlConfig.interval = parseInt(els.autoMlIntervalSelect ? els.autoMlIntervalSelect.value : "0", 10) || 0;
        autoMlConfig.soloBot = els.autoMlSoloBotCheck ? Boolean(els.autoMlSoloBotCheck.checked) : true;
        autoMlConfig.soloOficial = els.autoMlSoloOficialCheck ? Boolean(els.autoMlSoloOficialCheck.checked) : false;
        autoMlConfig.reset = els.autoMlResetCheck ? Boolean(els.autoMlResetCheck.checked) : true;
        await chrome.storage.local.set({
          autoMlUrls: autoMlConfig.urls,
          autoMlPages: autoMlConfig.pages,
          autoMlInterval: autoMlConfig.interval,
          autoMlSoloBot: autoMlConfig.soloBot,
          autoMlSoloOficial: autoMlConfig.soloOficial,
          autoMlReset: autoMlConfig.reset,
        });
        try {
          await chrome.runtime.sendMessage({ action: "CONFIG_AUTO_ML_ALARM", intervalMinutes: autoMlConfig.interval });
        } catch (_) {}
        setStatus(
          autoMlConfig.interval > 0
            ? `✅ Lista Auto-ML guardada (revisión de badge cada ${autoMlConfig.interval} min).`
            : "✅ Lista Auto-ML guardada.",
          "ok"
        );
      });
    }
    if (els.runAutoMlBtn) {
      els.runAutoMlBtn.addEventListener("click", runAutoMlListScan);
    }
    if (els.copyAutoMlGeminiBtn) {
      els.copyAutoMlGeminiBtn.addEventListener("click", async () => {
        const txt = (els.autoMlGeminiList && els.autoMlGeminiList.value) ? els.autoMlGeminiList.value : "";
        if (!txt) {
          setAutoMlStatus("ℹ️ Todavía no hay listado para copiar.", "info");
          return;
        }
        try {
          if (navigator && navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
            await navigator.clipboard.writeText(txt);
          } else if (els.autoMlGeminiList) {
            els.autoMlGeminiList.select();
            document.execCommand("copy");
          }
          setAutoMlStatus("✅ Listado copiado para pegar en Gemini.", "ok");
        } catch (_) {
          if (els.autoMlGeminiList) {
            els.autoMlGeminiList.focus();
            els.autoMlGeminiList.select();
          }
          setAutoMlStatus("⚠️ No se pudo copiar automático: seleccioné el texto para Ctrl+C.", "err");
        }
      });
    }

    els.toggleConfigBtn.addEventListener("click", () => {
      if (els.autoMlPanel) els.autoMlPanel.classList.add("hidden");
      els.configPanel.classList.toggle("hidden");
    });

    if (els.affSampleInput) {
      els.affSampleInput.addEventListener("input", async () => {
        const raw = els.affSampleInput.value.trim();
        const parsed = parseAffiliateSample(raw);
        if (parsed.isShortlink) {
          setStatus("Expandiendo link corto de afiliado ML...", "info");
          const resolved = await resolveShortAffiliateUrl(raw);
          if (resolved.mattWord || resolved.mattTool) {
            if (resolved.mattWord && els.mattWordInput) els.mattWordInput.value = resolved.mattWord;
            if (resolved.mattTool && els.mattToolInput) els.mattToolInput.value = resolved.mattTool;
            setStatus("✅ Tag detectado automáticamente desde tu link corto. Apretá Guardar.", "ok");
          } else {
            setStatus("ML no expuso matt_word en ese link corto. Probá ⚡ Detectar mi tag ML o pegá tu tag en matt_word.", "info");
          }
          return;
        }
        if (parsed.mattWord || parsed.mattTool) {
          if (parsed.mattWord && els.mattWordInput) els.mattWordInput.value = parsed.mattWord;
          if (parsed.mattTool && els.mattToolInput) els.mattToolInput.value = parsed.mattTool;
          setStatus("✅ Parámetros de referido ML detectados. Apretá Guardar.", "ok");
        }
      });
    }

    if (els.detectTopicMlBtn) {
      els.detectTopicMlBtn.addEventListener("click", detectTopicMlFromTelegram);
    }

    if (els.detectAffTagBtn) {
      els.detectAffTagBtn.addEventListener("click", async () => {
        setStatus("Buscando tu tag en Link Builder ML...", "info");
        try {
          const ctx = await fetchMlLinkBuilderContext();
          if (!ctx.loggedIn) {
            setStatus("Iniciá sesión en mercadolibre.com.ar primero y volvé a probar.", "err");
            return;
          }
          if (ctx.detectedTag) {
            if (els.mattWordInput) els.mattWordInput.value = ctx.detectedTag;
            setStatus(`✅ Tag detectado: ${ctx.detectedTag}. Apretá Guardar.`, "ok");
          } else if (ctx.csrf) {
            setStatus("Sesión ML activa ✅ (auto /sec/... listo). Si tenés un tag personalizado, pegalo en matt_word.", "ok");
          } else {
            setStatus("No se pudo detectar el tag automáticamente. Pegá tu tag en matt_word o abrí Link Builder.", "info");
          }
        } catch (_) {
          setStatus("Error conectando con Link Builder ML. Revisá tu sesión en mercadolibre.com.ar.", "err");
        }
      });
    }

    if (els.openLinkBuilderBtn) {
      els.openLinkBuilderBtn.addEventListener("click", () => {
        chrome.tabs.create({ url: "https://www.mercadolibre.com.ar/afiliados/linkbuilder" });
      });
    }

    els.saveConfigBtn.addEventListener("click", async () => {
      tgConfig.token = els.tgTokenInput.value.trim();
      tgConfig.chatId = els.tgChatIdInput.value.trim();
      tgConfig.autoTopic = els.autoTopicCheck ? Boolean(els.autoTopicCheck.checked) : true;
      tgConfig.topicElectro = els.topicElectroInput ? els.topicElectroInput.value.trim() : "2";
      tgConfig.topicHardware = els.topicHardwareInput ? els.topicHardwareInput.value.trim() : "3";
      tgConfig.topicDeportes = els.topicDeportesInput ? els.topicDeportesInput.value.trim() : "4";
      tgConfig.topicVarios = els.topicVariosInput ? els.topicVariosInput.value.trim() : "5";
      tgConfig.topicMl = els.topicMlInput ? parseTopicMlInput(els.topicMlInput.value) : "";
      if (els.topicMlInput) els.topicMlInput.value = tgConfig.topicMl;
      affConfig.mattWord = els.mattWordInput ? els.mattWordInput.value.trim() : "";
      affConfig.mattTool = els.mattToolInput ? els.mattToolInput.value.trim() : "";
      affConfig.requireAff = els.requireAffCheck ? Boolean(els.requireAffCheck.checked) : false;
      affConfig.autoSec = els.autoSecCheck ? Boolean(els.autoSecCheck.checked) : true;
      await chrome.storage.local.set({
        tgToken: tgConfig.token,
        tgChatId: tgConfig.chatId,
        tgAutoTopic: tgConfig.autoTopic,
        tgTopicElectro: tgConfig.topicElectro,
        tgTopicHardware: tgConfig.topicHardware,
        tgTopicDeportes: tgConfig.topicDeportes,
        tgTopicVarios: tgConfig.topicVarios,
        tgTopicMl: tgConfig.topicMl,
        mlMattWord: affConfig.mattWord,
        mlMattTool: affConfig.mattTool,
        mlRequireAff: affConfig.requireAff,
        mlAutoSec: affConfig.autoSec,
        mlAffSample: els.affSampleInput ? els.affSampleInput.value.trim() : "",
      });
      els.configPanel.classList.add("hidden");
      renderList();
      setStatus("✅ Configuración guardada en el navegador.", "ok");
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
    els.soloBotCheck.addEventListener("change", applyFiltersAndRender);
    els.soloOficialCheck.addEventListener("change", applyFiltersAndRender);
    if (els.soloNuevosCheck) els.soloNuevosCheck.addEventListener("change", applyFiltersAndRender);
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
    els.scan4Btn.addEventListener("click", () => scanActiveTab(false, 4, true));
    els.reloadBtn.addEventListener("click", async () => {
      let pages = 1;
      try {
        const [t] = await chrome.tabs.query({ active: true, currentWindow: true });
        const u = (t && t.url) ? t.url.toLowerCase() : "";
        if (u.includes("mercadolibre.com.ar") && !u.includes("/p/mla")) {
          pages = 4;
        }
      } catch (_) {}
      await scanActiveTab(false, pages, true);
    });
    els.copySelectedBtn.addEventListener("click", handleCopySelected);
    els.sendTelegramBtn.addEventListener("click", handleSendTelegram);

    let autoPages = 1;
    try {
      const [initTab] = await chrome.tabs.query({ active: true, currentWindow: true });
      const initUrl = (initTab && initTab.url) ? initTab.url.toLowerCase() : "";
      if (initUrl.includes("mercadolibre.com.ar") && !initUrl.includes("/p/mla")) {
        autoPages = 4;
      }
    } catch (_) {}
    await scanActiveTab(true, autoPages, false);
  });
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    evaluarReglasBot,
    buildTextForX,
    detectPresetFromUrl,
    detectTopicIdForItem,
    detectTopicRubroForItem,
    buildAffiliateLink,
    parseAffiliateSample,
    generarLinksAfiliadoML,
    fetchMlLinkBuilderContext,
    resolveShortAffiliateUrl,
    buildNextDesdeUrl,
  };
}
