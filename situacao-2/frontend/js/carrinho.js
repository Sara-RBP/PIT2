/* ==========================================================================
   Carrinho — estado local + revalidação de disponibilidade na API.
   ========================================================================== */
(function () {
  "use strict";

  const S = window.Sara;
  const list = S.qs("#cart-items");
  const empty = S.qs("#cart-empty");
  const summary = S.qs("#cart-summary");
  const checkoutButton = S.qs("#go-checkout");
  let fee = 800;
  let items = S.readCart();
  let hasUnavailable = false;

  function render() {
    S.updateCartBadge(items);
    if (!items.length) {
      list.innerHTML = "";
      empty.hidden = false;
      summary.hidden = true;
      return;
    }
    empty.hidden = true;
    summary.hidden = false;
    hasUnavailable = items.some(function (item) {
      return Number(item.available_quantity || 0) < Number(item.quantity || 0);
    });
    list.innerHTML = items.map(function (item) {
      const unavailable = Number(item.available_quantity || 0) < Number(item.quantity || 0);
      return (
        '<article class="cart-item" data-id="' + S.escapeHtml(item.id) + '">' +
          '<a class="thumb" href="/produto/' + encodeURIComponent(item.slug) + '">' +
            '<img src="' + S.escapeHtml(S.imageUrl(item)) + '" alt="' + S.escapeHtml(item.name) + '" width="96" height="76">' +
          '</a>' +
          '<div class="cart-info">' +
            '<h3><a href="/produto/' + encodeURIComponent(item.slug) + '">' + S.escapeHtml(item.name) + '</a></h3>' +
            '<p>' + S.formatMoney(item.price_cents) + ' / unidade</p>' +
            '<span class="stock-note' + (unavailable ? " low" : "") + '">' +
              (unavailable ? "Disponível apenas " + Number(item.available_quantity || 0) : "Disponível: " + Number(item.available_quantity || 0)) +
            '</span>' +
            '<button class="remove" type="button" data-remove="' + S.escapeHtml(item.id) + '">Remover</button>' +
          '</div>' +
          '<div class="qty" aria-label="Quantidade de ' + S.escapeHtml(item.name) + '">' +
            '<button type="button" data-minus="' + S.escapeHtml(item.id) + '" aria-label="Diminuir">−</button>' +
            '<span>' + Number(item.quantity) + '</span>' +
            '<button type="button" data-plus="' + S.escapeHtml(item.id) + '" aria-label="Aumentar">+</button>' +
          '</div>' +
          '<strong class="line-total">' + S.formatMoney(item.price_cents * item.quantity) + '</strong>' +
        '</article>'
      );
    }).join("");

    const subtotal = S.cartSubtotal(items);
    S.qs("#summary-subtotal").textContent = S.formatMoney(subtotal);
    S.qs("#summary-fee").textContent = S.formatMoney(fee);
    S.qs("#summary-total").textContent = S.formatMoney(subtotal + fee);
    checkoutButton.disabled = hasUnavailable;
    checkoutButton.textContent = hasUnavailable ? "Ajuste as quantidades" : "Ir para o checkout";
  }

  function persist() {
    S.writeCart(items);
    render();
  }

  list.addEventListener("click", function (event) {
    const remove = event.target.closest("[data-remove]");
    if (remove) {
      items = items.filter(function (item) { return item.id !== remove.getAttribute("data-remove"); });
      persist();
      return;
    }
    const minus = event.target.closest("[data-minus]");
    if (minus) {
      const item = items.find(function (entry) { return entry.id === minus.getAttribute("data-minus"); });
      if (item) {
        item.quantity = Math.max(0, item.quantity - 1);
        items = items.filter(function (entry) { return entry.quantity > 0; });
        persist();
      }
      return;
    }
    const plus = event.target.closest("[data-plus]");
    if (plus) {
      const item = items.find(function (entry) { return entry.id === plus.getAttribute("data-plus"); });
      if (item) {
        if (item.quantity >= Number(item.available_quantity || 0)) {
          S.toast("A quantidade disponível é " + Number(item.available_quantity || 0) + ".", "error");
          return;
        }
        item.quantity += 1;
        persist();
      }
    }
  });

  async function revalidate() {
    try {
      const store = await S.getStore();
      fee = store.delivery_fee_cents;
      const products = await S.api("/products?per_page=100");
      const byId = new Map(products.map(function (product) { return [product.id, product]; }));
      const next = [];
      items.forEach(function (item) {
        const product = byId.get(item.id);
        if (!product) {
          S.toast(item.name + " não está mais disponível e foi removido.", "error");
          return;
        }
        item.name = product.name;
        item.slug = product.slug;
        item.price_cents = product.price_cents;
        item.image_url = product.image_url;
        item.available_quantity = product.available_quantity;
        if (product.esgotado) {
          S.toast(item.name + " está esgotado. Remova para continuar.", "error");
          item.available_quantity = 0;
        }
        if (item.quantity > item.available_quantity) item.quantity = Math.max(1, item.available_quantity);
        next.push(item);
      });
      items = next;
      S.writeCart(items);
      render();
    } catch (error) {
      S.toast(error.message || "Não foi possível atualizar o carrinho.", "error");
      render();
    }
  }

  render();
  revalidate();
})();
