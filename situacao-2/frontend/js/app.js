/* ==========================================================================
   Vitrine — carrega configurações, categorias e produtos da API.
   ========================================================================== */
(function () {
  "use strict";

  const S = window.Sara;
  const grid = S.qs("#product-grid");
  const status = S.qs("#catalog-status");
  const empty = S.qs("#catalog-empty");
  const search = S.qs("#search");
  const category = S.qs("#category-filter");
  const onlyAvailable = S.qs("#only-available");
  let productsById = new Map();
  let allProducts = [];

  function summarizeHours(hours) {
    if (!hours || !hours.length) return "";
    const open = hours.filter(function (day) { return day.is_open; });
    if (!open.length) return "Loja temporariamente fechada.";
    const first = open[0];
    const last = open[open.length - 1];
    const range = first.weekday === last.weekday
      ? first.label
      : first.label.replace("-feira", "") + " a " + last.label.replace("-feira", "");
    return range + ", " + first.open_time + "–" + last.close_time + ". " +
      hours.filter(function (day) { return !day.is_open; }).map(function (day) { return day.label + " fechado"; }).join(", ") + ".";
  }

  const WEEKDAY_INDEX = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };

  function storeClock() {
    const parts = new Intl.DateTimeFormat("en-US", {
      timeZone: "America/Sao_Paulo",
      weekday: "short",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    }).formatToParts(new Date());
    const values = {};
    parts.forEach(function (part) { values[part.type] = part.value; });
    return {
      weekday: WEEKDAY_INDEX[values.weekday],
      minutes: Number(values.hour) * 60 + Number(values.minute),
    };
  }

  function timeToMinutes(value) {
    const match = /^(\d{1,2}):(\d{2})/.exec(String(value || ""));
    return match ? Number(match[1]) * 60 + Number(match[2]) : null;
  }

  function updateOpenBadge(hours) {
    const badge = S.qs("#store-status");
    if (!badge) return;
    if (!hours || !hours.length) {
      badge.hidden = true;
      return;
    }
    const now = storeClock();
    if (typeof now.weekday !== "number" || !Number.isFinite(now.minutes)) {
      badge.hidden = true;
      return;
    }
    const today = hours.find(function (day) { return Number(day.weekday) === now.weekday; });
    const opensAt = today && today.is_open ? timeToMinutes(today.open_time) : null;
    const closesAt = today && today.is_open ? timeToMinutes(today.close_time) : null;
    if (opensAt !== null && closesAt !== null && now.minutes >= opensAt && now.minutes < closesAt) {
      badge.className = "open-badge is-open";
      badge.textContent = "Aberto agora · fecha às " + today.close_time;
      badge.hidden = false;
      return;
    }
    let next = null;
    for (let offset = 0; offset < 7; offset += 1) {
      const weekday = (now.weekday + offset) % 7;
      const day = hours.find(function (item) { return Number(item.weekday) === weekday; });
      if (!day || !day.is_open) continue;
      const start = timeToMinutes(day.open_time);
      if (start === null) continue;
      if (offset === 0 && start <= now.minutes) continue;
      next = { day: day, offset: offset };
      break;
    }
    if (!next) {
      badge.hidden = true;
      return;
    }
    const when = next.offset === 0
      ? "hoje"
      : next.offset === 1
        ? "amanhã"
        : next.day.label.replace("-feira", "").toLowerCase();
    badge.className = "open-badge is-closed";
    badge.textContent = "Fechado · abre " + when + " às " + next.day.open_time;
    badge.hidden = false;
  }

  async function loadStore() {
    try {
      const store = await S.getStore();
      S.qs("#store-city").textContent = store.city + " — " + store.state;
      S.qs("#store-fee").textContent = S.formatMoney(store.delivery_fee_cents);
      S.qs("#store-eta").textContent = store.delivery_estimated_minutes + " minutos";
      S.qs("#store-hours").textContent = summarizeHours(store.business_hours);
      if (Array.isArray(store.business_hours)) {
        updateOpenBadge(store.business_hours);
        window.setInterval(function () { updateOpenBadge(store.business_hours); }, 60000);
      }
      document.title = store.store_name + " — Cupcakes gourmet em " + store.city + "/" + store.state;
    } catch (error) {
      S.toast(error.message || "Não foi possível carregar a loja.", "error");
    }
  }

  async function loadCategories() {
    try {
      const categories = await S.api("/categories");
      categories.forEach(function (item) {
        const option = document.createElement("option");
        option.value = item.slug;
        option.textContent = item.name + " (" + item.product_count + ")";
        category.appendChild(option);
      });
    } catch (_error) {
      /* o filtro de categorias é opcional */
    }
  }

  async function loadProducts() {
    const params = new URLSearchParams();
    if (search.value.trim()) params.set("q", search.value.trim());
    if (category.value) params.set("category", category.value);
    params.set("per_page", "100");
    status.hidden = false;
    status.className = "alert info";
    status.textContent = "Carregando sabores...";
    empty.hidden = true;
    try {
      const payload = await S.api("/products?" + params.toString());
      allProducts = payload || [];
      productsById = new Map(allProducts.map(function (item) { return [item.id, item]; }));
      applyView();
    } catch (error) {
      status.hidden = false;
      status.className = "alert error";
      status.textContent = error.message || "Não foi possível carregar os produtos.";
      grid.innerHTML = "";
    }
  }

  function applyView() {
    const list = onlyAvailable.checked
      ? allProducts.filter(function (product) { return product.disponivel; })
      : allProducts;
    grid.innerHTML = list.map(S.productCard).join("");
    status.hidden = true;
    empty.hidden = list.length > 0;
    empty.textContent = allProducts.length
      ? "Nenhum sabor disponível agora."
      : "Nenhum sabor encontrado com esses filtros.";
  }

  grid.addEventListener("click", function (event) {
    const button = event.target.closest("[data-add]");
    if (!button) return;
    const product = productsById.get(button.getAttribute("data-add"));
    if (!product) return;
    const added = S.addToCart(product, 1);
    if (added) {
      button.textContent = "Adicionado";
      window.setTimeout(function () { button.textContent = "Adicionar"; }, 1200);
    }
  });

  search.addEventListener("input", S.debounce(loadProducts, 320));
  category.addEventListener("change", loadProducts);
  onlyAvailable.addEventListener("change", applyView);

  loadStore();
  loadCategories();
  loadProducts();
})();
