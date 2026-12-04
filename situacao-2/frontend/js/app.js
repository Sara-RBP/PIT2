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
  let productsById = new Map();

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

  async function loadStore() {
    try {
      const store = await S.getStore();
      S.qs("#store-city").textContent = store.city + " — " + store.state;
      S.qs("#store-fee").textContent = S.formatMoney(store.delivery_fee_cents);
      S.qs("#store-eta").textContent = store.delivery_estimated_minutes + " minutos";
      S.qs("#store-hours").textContent = summarizeHours(store.business_hours);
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
      const products = payload || [];
      productsById = new Map(products.map(function (item) { return [item.id, item]; }));
      if (!products.length) {
        grid.innerHTML = "";
        empty.hidden = false;
        status.hidden = true;
        return;
      }
      grid.innerHTML = products.map(S.productCard).join("");
      status.hidden = true;
    } catch (error) {
      status.hidden = false;
      status.className = "alert error";
      status.textContent = error.message || "Não foi possível carregar os produtos.";
      grid.innerHTML = "";
    }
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

  loadStore();
  loadCategories();
  loadProducts();
})();
