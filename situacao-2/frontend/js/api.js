/* ==========================================================================
   Sara Cupcakes — utilitários compartilhados do front-end
   ========================================================================== */
(function () {
  "use strict";

  const API_BASE = "/api/v1";
  const CART_KEY = "sara_cart_v1";
  const LAST_ORDER_KEY = "sara_last_order_v1";

  class ApiError extends Error {
    constructor(status, payload) {
      const error = (payload && payload.error) || {};
      super(error.message || "Não foi possível concluir a operação.");
      this.name = "ApiError";
      this.status = status;
      this.code = error.code || "ERRO";
      this.details = error.details || [];
    }
  }

  async function api(path, options) {
    const opts = Object.assign({ method: "GET", headers: {} }, options || {});
    const headers = new Headers(opts.headers || {});
    headers.set("Accept", "application/json");
    let body = opts.body;
    if (body && !(body instanceof FormData) && typeof body !== "string") {
      headers.set("Content-Type", "application/json");
      body = JSON.stringify(body);
    }
    const response = await fetch(API_BASE + path, {
      method: opts.method,
      headers,
      body,
      credentials: "same-origin",
    });
    let payload = null;
    if (response.status !== 204) {
      const contentType = response.headers.get("content-type") || "";
      if (contentType.includes("application/json")) {
        payload = await response.json();
      } else {
        payload = await response.text();
      }
    }
    if (!response.ok) {
      throw new ApiError(response.status, payload);
    }
    if (opts.raw) return payload;
    return payload && Object.prototype.hasOwnProperty.call(payload, "data") ? payload.data : payload;
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function formatMoney(cents) {
    const value = Number(cents || 0) / 100;
    return new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(value);
  }

  function formatDateBR(isoDate) {
    if (!isoDate) return "";
    const parts = String(isoDate).slice(0, 10).split("-");
    if (parts.length !== 3) return isoDate;
    return parts[2] + "/" + parts[1] + "/" + parts[0];
  }

  function formatDateTimeBR(iso) {
    if (!iso) return "";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return iso;
    return new Intl.DateTimeFormat("pt-BR", {
      day: "2-digit", month: "2-digit", year: "numeric",
      hour: "2-digit", minute: "2-digit",
    }).format(date);
  }

  function formatWeekday(isoDate) {
    if (!isoDate) return "";
    const date = new Date(isoDate + "T12:00:00");
    return new Intl.DateTimeFormat("pt-BR", { weekday: "short" }).format(date).replace(".", "");
  }

  function debounce(fn, wait) {
    let timer = null;
    return function () {
      const args = arguments;
      clearTimeout(timer);
      timer = setTimeout(function () { fn.apply(null, args); }, wait);
    };
  }

  function qs(selector, root) { return (root || document).querySelector(selector); }
  function qsa(selector, root) { return Array.prototype.slice.call((root || document).querySelectorAll(selector)); }

  function readCart() {
    try {
      const raw = window.localStorage.getItem(CART_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed.filter(function (item) { return item && item.id && item.quantity > 0; }) : [];
    } catch (_error) {
      return [];
    }
  }

  function writeCart(items) {
    try {
      window.localStorage.setItem(CART_KEY, JSON.stringify(items));
    } catch (_error) {
      /* armazenamento indisponível: o carrinho continua apenas na memória da página */
    }
    updateCartBadge(items);
  }

  function cartCount(items) {
    return (items || readCart()).reduce(function (total, item) { return total + Number(item.quantity || 0); }, 0);
  }

  function updateCartBadge(items) {
    const count = cartCount(items);
    qsa("[data-cart-count]").forEach(function (node) {
      node.textContent = String(count);
      node.setAttribute("aria-label", count + " item(ns) no carrinho");
    });
  }

  function addToCart(product, quantity) {
    const qty = Math.max(1, Number(quantity || 1));
    const items = readCart();
    const available = Number(product.available_quantity || 0);
    if (available <= 0) {
      toast("Este produto está esgotado no momento.", "error");
      return false;
    }
    const existing = items.find(function (item) { return item.id === product.id; });
    const nextQuantity = (existing ? existing.quantity : 0) + qty;
    if (nextQuantity > available) {
      toast("A quantidade disponível é " + available + ".", "error");
      return false;
    }
    if (existing) {
      existing.quantity = nextQuantity;
      existing.price_cents = product.price_cents;
      existing.name = product.name;
      existing.available_quantity = available;
      existing.image_url = product.image_url;
    } else {
      items.push({
        id: product.id,
        slug: product.slug,
        name: product.name,
        price_cents: product.price_cents,
        image_url: product.image_url,
        available_quantity: available,
        quantity: qty,
      });
    }
    writeCart(items);
    toast(product.name + " foi adicionado ao carrinho.", "success");
    return true;
  }

  function updateCartQuantity(productId, quantity) {
    const items = readCart();
    const item = items.find(function (entry) { return entry.id === productId; });
    if (!item) return;
    const qty = Math.max(0, Number(quantity || 0));
    if (qty === 0) {
      removeFromCart(productId);
      return;
    }
    item.quantity = Math.min(qty, Number(item.available_quantity || qty));
    writeCart(items);
  }

  function removeFromCart(productId) {
    writeCart(readCart().filter(function (item) { return item.id !== productId; }));
  }

  function clearCart() { writeCart([]); }

  function cartSubtotal(items) {
    return (items || readCart()).reduce(function (total, item) {
      return total + Number(item.price_cents || 0) * Number(item.quantity || 0);
    }, 0);
  }

  let storePromise = null;
  function getStore(force) {
    if (force || !storePromise) {
      storePromise = api("/store/public").catch(function (error) {
        storePromise = null;
        throw error;
      });
    }
    return storePromise;
  }

  function saveLastOrder(order) {
    try {
      window.sessionStorage.setItem(LAST_ORDER_KEY, JSON.stringify(order));
    } catch (_error) { /* ignora */ }
  }

  function readLastOrder() {
    try {
      const raw = window.sessionStorage.getItem(LAST_ORDER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (_error) {
      return null;
    }
  }

  function toast(message, type) {
    let stack = qs(".toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.className = "toast-stack";
      stack.setAttribute("role", "status");
      stack.setAttribute("aria-live", "polite");
      document.body.appendChild(stack);
    }
    const node = document.createElement("div");
    node.className = "toast " + (type || "");
    node.textContent = message;
    stack.appendChild(node);
    window.setTimeout(function () { node.remove(); }, 4200);
  }

  function setBusy(button, busy, label) {
    if (!button) return;
    if (busy) {
      button.dataset.originalText = button.textContent;
      button.disabled = true;
      button.textContent = label || "Aguarde...";
    } else {
      button.disabled = false;
      if (button.dataset.originalText) button.textContent = button.dataset.originalText;
    }
  }

  function imageUrl(product) {
    return (product && product.image_url) || "/assets/img/produtos/placeholder.svg";
  }

  function productCard(product) {
    const soldOut = product.esgotado || Number(product.available_quantity) <= 0;
    const category = (product.categories && product.categories[0] && product.categories[0].name) || "Cupcake";
    return (
      '<article class="product-card' + (soldOut ? " sold-out" : "") + '">' +
        '<a class="product-media" href="/produto/' + encodeURIComponent(product.slug) + '" aria-label="Ver ' + escapeHtml(product.name) + '">' +
          '<img src="' + escapeHtml(imageUrl(product)) + '" alt="' + escapeHtml(product.name) + '" loading="lazy" width="800" height="600">' +
          (soldOut ? '<span class="stamp">Esgotado</span>' : "") +
        '</a>' +
        '<div class="product-body">' +
          '<span class="tag">' + escapeHtml(category) + '</span>' +
          '<h3><a href="/produto/' + encodeURIComponent(product.slug) + '">' + escapeHtml(product.name) + '</a></h3>' +
          '<p>' + escapeHtml(product.description) + '</p>' +
          '<p class="stock-note' + (!soldOut && Number(product.available_quantity) <= 3 ? " low" : "") + '">' +
            (soldOut ? "Sem estoque no momento" : "Disponível: " + Number(product.available_quantity)) +
          '</p>' +
          '<div class="product-foot">' +
            '<strong>' + formatMoney(product.price_cents) + '</strong>' +
            (soldOut
              ? '<button class="btn small" type="button" disabled>Esgotado</button>'
              : '<button class="btn small primary" type="button" data-add="' + escapeHtml(product.id) + '">Adicionar</button>') +
          '</div>' +
        '</div>' +
      '</article>'
    );
  }

  function statusClass(status) {
    if (status === "cancelado") return "cancelado";
    if (status === "pago" || status === "entregue") return "pago";
    return "";
  }

  function getQuery(name) {
    return new URLSearchParams(window.location.search).get(name);
  }

  document.addEventListener("DOMContentLoaded", function () {
    updateCartBadge();
  });

  window.Sara = {
    api: api,
    ApiError: ApiError,
    escapeHtml: escapeHtml,
    formatMoney: formatMoney,
    formatDateBR: formatDateBR,
    formatDateTimeBR: formatDateTimeBR,
    formatWeekday: formatWeekday,
    debounce: debounce,
    qs: qs,
    qsa: qsa,
    readCart: readCart,
    writeCart: writeCart,
    cartCount: cartCount,
    updateCartBadge: updateCartBadge,
    addToCart: addToCart,
    updateCartQuantity: updateCartQuantity,
    removeFromCart: removeFromCart,
    clearCart: clearCart,
    cartSubtotal: cartSubtotal,
    getStore: getStore,
    saveLastOrder: saveLastOrder,
    readLastOrder: readLastOrder,
    toast: toast,
    setBusy: setBusy,
    imageUrl: imageUrl,
    productCard: productCard,
    statusClass: statusClass,
    getQuery: getQuery,
  };
})();
