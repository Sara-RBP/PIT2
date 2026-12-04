/* ==========================================================================
   Detalhe do produto.
   ========================================================================== */
(function () {
  "use strict";

  const S = window.Sara;
  const container = S.qs("#product-detail");
  const slug = decodeURIComponent(window.location.pathname.split("/").filter(Boolean).pop() || "");
  let product = null;
  let quantity = 1;

  function render(item) {
    const soldOut = item.esgotado || Number(item.available_quantity) <= 0;
    const category = (item.categories && item.categories[0] && item.categories[0].name) || "Cupcake";
    document.title = item.name + " — Sara Cupcakes";
    S.qs("#breadcrumb-name").textContent = item.name;
    container.innerHTML =
      '<div class="detail-image">' +
        '<img src="' + S.escapeHtml(S.imageUrl(item)) + '" alt="' + S.escapeHtml(item.name) + '" width="800" height="600">' +
        (soldOut ? '<span class="stamp">Esgotado</span>' : "") +
      '</div>' +
      '<div class="detail-copy">' +
        '<span class="tag">' + S.escapeHtml(category) + '</span>' +
        '<h1>' + S.escapeHtml(item.name) + '</h1>' +
        '<p class="price">' + S.formatMoney(item.price_cents) + ' <small>/ unidade</small></p>' +
        '<p>' + S.escapeHtml(item.description) + '</p>' +
        '<dl class="detail-list">' +
          '<div><dt>Ingredientes</dt><dd>' + S.escapeHtml(item.ingredients) + '</dd></div>' +
          '<div><dt>Disponibilidade</dt><dd>' + (soldOut ? "Sem estoque no momento" : "Disponível: " + Number(item.available_quantity)) + '</dd></div>' +
          '<div><dt>Entrega</dt><dd>Somente em Araucária/PR, com agendamento de horário.</dd></div>' +
        '</dl>' +
        (soldOut
          ? '<div class="alert warning" role="status"><strong>Este produto está esgotado no momento.</strong><span>Você pode voltar depois ou escolher outro sabor.</span></div>'
          : '<div class="alert info"><strong>Feito no dia.</strong><span>Escolha a data e o horário na etapa de checkout.</span></div>') +
        '<div class="buy-row">' +
          '<div class="qty" aria-label="Quantidade">' +
            '<button type="button" id="qty-minus" aria-label="Diminuir quantidade"' + (soldOut ? " disabled" : "") + '>−</button>' +
            '<span id="qty-value">1</span>' +
            '<button type="button" id="qty-plus" aria-label="Aumentar quantidade"' + (soldOut ? " disabled" : "") + '>+</button>' +
          '</div>' +
          '<button class="btn primary" type="button" id="add-button"' + (soldOut ? ' disabled aria-disabled="true"' : "") + '>' +
            (soldOut ? "Adicionar ao carrinho" : "Adicionar ao carrinho") +
          '</button>' +
        '</div>' +
        '<a class="link" href="/">← Ver outros sabores</a>' +
      '</div>';

    const minus = S.qs("#qty-minus");
    const plus = S.qs("#qty-plus");
    const value = S.qs("#qty-value");
    const add = S.qs("#add-button");
    if (soldOut) return;

    minus.addEventListener("click", function () {
      quantity = Math.max(1, quantity - 1);
      value.textContent = String(quantity);
    });
    plus.addEventListener("click", function () {
      quantity = Math.min(Number(item.available_quantity), quantity + 1);
      value.textContent = String(quantity);
    });
    add.addEventListener("click", function () {
      if (S.addToCart(item, quantity)) {
        add.textContent = "Adicionado ao carrinho";
        window.setTimeout(function () { add.textContent = "Adicionar ao carrinho"; }, 1400);
      }
    });
  }

  async function load() {
    try {
      product = await S.api("/products/" + encodeURIComponent(slug));
      render(product);
      loadOthers();
    } catch (error) {
      container.innerHTML =
        '<div class="empty-state" style="grid-column:1/-1">' +
          '<h1>Produto não encontrado</h1>' +
          '<p>' + S.escapeHtml(error.message || "Este produto não está disponível.") + '</p>' +
          '<a class="btn primary" href="/">Voltar à vitrine</a>' +
        '</div>';
    }
  }

  async function loadOthers() {
    try {
      const products = await S.api("/products?per_page=100");
      window._otherProducts = products.filter(function (item) { return item.id !== product.id; }).slice(0, 3);
      S.qs("#other-products").innerHTML = window._otherProducts.map(S.productCard).join("");
    } catch (_error) {
      /* seção opcional */
    }
  }

  S.qs("#other-products").addEventListener("click", function (event) {
    const button = event.target.closest("[data-add]");
    if (!button) return;
    const other = (window._otherProducts || []).find(function (item) {
      return item.id === button.getAttribute("data-add");
    });
    if (!other) return;
    const added = S.addToCart(other, 1);
    if (added) {
      button.textContent = "Adicionado";
      window.setTimeout(function () { button.textContent = "Adicionar"; }, 1200);
    }
  });

  load();
})();
