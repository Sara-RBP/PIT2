/* ==========================================================================
   Checkout — validação, CEP, slots, preview e criação do pedido.
   ========================================================================== */
(function () {
  "use strict";

  const S = window.Sara;
  const form = S.qs("#checkout-form");
  const alertBox = S.qs("#form-alert");
  const previewButton = S.qs("#preview-button");
  const confirmButton = S.qs("#confirm-button");
  const previewBox = S.qs("#preview-box");
  const cepInput = S.qs("#cep");
  const couponInput = S.qs("#coupon");
  let cart = S.readCart();
  let store = null;
  let fee = 800;
  let cepData = null;
  let slotsByDate = [];
  let selectedSlot = null;
  let preview = null;
  let previewPayload = null;

  const FIELD_MAP = {
    "customer.name": "customer-name",
    "customer.email": "customer-email",
    "customer.phone": "customer-phone",
    "address.street": "street",
    "address.number": "number",
    "address.neighborhood": "neighborhood",
    cep: "cep",
    delivery_date: "slot",
    delivery_start_time: "slot",
    coupon_code: "coupon",
    items: "cart",
  };

  if (!cart.length) {
    window.location.replace("/carrinho");
    return;
  }

  function digits(value) { return String(value || "").replace(/\D/g, ""); }

  function clearErrors() {
    S.qsa(".field small.error").forEach(function (node) { node.hidden = true; node.textContent = ""; });
    S.qsa("[aria-invalid='true']").forEach(function (node) { node.removeAttribute("aria-invalid"); });
    alertBox.hidden = true;
  }

  function setError(field, message) {
    const id = FIELD_MAP[field] || field;
    const error = S.qs("#error-" + id);
    if (error) {
      error.textContent = message;
      error.hidden = false;
    }
    const input = S.qs("#" + id);
    if (input) input.setAttribute("aria-invalid", "true");
    if (!alertBox.hidden) {
      alertBox.textContent = alertBox.textContent + " " + message;
    }
  }

  function showAlert(message) {
    alertBox.textContent = message;
    alertBox.hidden = false;
  }

  function renderSummary() {
    const subtotal = S.cartSubtotal(cart);
    S.qs("#checkout-items").innerHTML = cart.map(function (item) {
      return '<li><span>' + Number(item.quantity) + '× ' + S.escapeHtml(item.name) + '</span><strong>' +
        S.formatMoney(item.price_cents * item.quantity) + '</strong></li>';
    }).join("");
    S.qs("#checkout-subtotal").textContent = S.formatMoney(subtotal);
    S.qs("#checkout-fee").textContent = S.formatMoney(fee);
    S.qs("#checkout-discount").textContent = S.formatMoney(0);
    S.qs("#checkout-total").textContent = S.formatMoney(subtotal + fee);
    S.updateCartBadge(cart);
  }

  function invalidatePreview() {
    preview = null;
    previewPayload = null;
    previewBox.hidden = true;
    confirmButton.hidden = true;
    previewButton.hidden = false;
    previewButton.textContent = "Revisar pedido";
    renderSummary();
  }

  function payload() {
    return {
      cep: digits(cepInput.value),
      customer: {
        name: S.qs("#customer-name").value.trim(),
        email: S.qs("#customer-email").value.trim(),
        phone: digits(S.qs("#customer-phone").value),
      },
      address: {
        street: S.qs("#street").value.trim(),
        number: S.qs("#number").value.trim(),
        complement: S.qs("#complement").value.trim(),
        neighborhood: S.qs("#neighborhood").value.trim(),
      },
      items: cart.map(function (item) { return { product_id: item.id, quantity: Number(item.quantity) }; }),
      coupon_code: couponInput.value.trim().toUpperCase() || null,
      delivery_date: selectedSlot ? selectedSlot.date : null,
      delivery_start_time: selectedSlot ? selectedSlot.start_time : null,
      payment_method: "pix",
    };
  }

  function validate() {
    clearErrors();
    const data = payload();
    let ok = true;
    if (data.customer.name.length < 2) { setError("customer.name", "Informe seu nome completo."); ok = false; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.customer.email)) { setError("customer.email", "Informe um e-mail válido."); ok = false; }
    if (data.customer.phone.length < 10 || data.customer.phone.length > 15) { setError("customer.phone", "Informe o WhatsApp com DDD."); ok = false; }
    if (data.cep.length !== 8) { setError("cep", "Informe um CEP com 8 dígitos."); ok = false; }
    if (data.address.street.length < 2) { setError("address.street", "Informe a rua."); ok = false; }
    if (!data.address.number) { setError("address.number", "Informe o número."); ok = false; }
    if (data.address.neighborhood.length < 2) { setError("address.neighborhood", "Informe o bairro."); ok = false; }
    if (!selectedSlot) { setError("delivery_date", "Escolha um horário de entrega."); ok = false; }
    if (!cart.length) { showAlert("Seu carrinho está vazio."); ok = false; }
    if (!ok) {
      const first = S.qs("[aria-invalid='true']");
      if (first) first.focus();
    }
    return ok;
  }

  async function lookupCep() {
    const value = digits(cepInput.value);
    cepData = null;
    if (value.length !== 8) {
      setError("cep", "Informe um CEP com 8 dígitos.");
      return;
    }
    const button = S.qs("#cep-button");
    S.setBusy(button, true, "Consultando...");
    S.qs("#cep-status").className = "";
    S.qs("#cep-status").textContent = "Consultando CEP...";
    try {
      const data = await S.api("/delivery/cep/" + value);
      cepData = data;
      fee = data.delivery_fee_cents;
      if (!S.qs("#street").value.trim()) S.qs("#street").value = data.street || "";
      if (!S.qs("#neighborhood").value.trim()) S.qs("#neighborhood").value = data.neighborhood || "";
      S.qs("#cep-status").className = "ok";
      S.qs("#cep-status").textContent = "✓ " + data.city + "/" + data.state + " — " + S.formatMoney(data.delivery_fee_cents) + " · " + data.delivery_estimated_minutes + " min";
      S.qs("#delivery-hint").textContent = "Taxa fixa de " + S.formatMoney(data.delivery_fee_cents) + " · Prazo estimado de " + data.delivery_estimated_minutes + " minutos · IBGE " + data.ibge_code;
      S.qs("#error-cep").hidden = true;
      cepInput.removeAttribute("aria-invalid");
      invalidatePreview();
    } catch (error) {
      cepData = null;
      S.qs("#cep-status").className = "error";
      S.qs("#cep-status").textContent = error.message;
      setError("cep", error.message);
    } finally {
      S.setBusy(button, false);
    }
  }

  function reasonLabel(reason) {
    return {
      passado: "passado",
      antecedencia: "fora da antecedência",
      reservado: "reservado",
      bloqueado: "bloqueado",
      fechado: "fechado",
    }[reason] || "indisponível";
  }

  function renderSlots(date) {
    const day = slotsByDate.find(function (item) { return item.date === date; });
    if (!day) return;
    S.qs("#slot-grid").innerHTML = day.slots.map(function (slot) {
      const selected = selectedSlot && selectedSlot.date === day.date && selectedSlot.start_time === slot.start_time;
      return '<button type="button" class="slot' + (selected ? " selected" : "") + '" ' +
        'data-date="' + S.escapeHtml(day.date) + '" data-time="' + S.escapeHtml(slot.start_time) + '" ' +
        'aria-pressed="' + (selected ? "true" : "false") + '" ' + (slot.available ? "" : "disabled") + '>' +
        S.escapeHtml(slot.start_time) +
        '<span>' + (slot.available ? "disponível" : S.escapeHtml(reasonLabel(slot.reason))) + '</span>' +
        '</button>';
    }).join("");
  }

  function renderDays() {
    const container = S.qs("#slot-days");
    const availableDays = slotsByDate.filter(function (day) {
      return day.slots.some(function (slot) { return slot.available; });
    });
    if (!availableDays.length) {
      container.innerHTML = "";
      S.qs("#slot-grid").innerHTML = '<div class="alert warning" style="grid-column:1/-1"><strong>Nenhum horário disponível.</strong><span>Tente novamente mais tarde ou entre em contato pelo WhatsApp.</span></div>';
      return;
    }
    container.innerHTML = availableDays.map(function (day, index) {
      return '<button type="button" class="slot-day' + (index === 0 ? " selected" : "") + '" data-day="' + day.date + '" role="tab" aria-selected="' + (index === 0 ? "true" : "false") + '">' +
        '<strong>' + S.formatWeekday(day.date) + '</strong>' + S.formatDateBR(day.date).slice(0, 5) +
        '</button>';
    }).join("");
    const first = availableDays[0];
    selectedSlot = null;
    renderSlots(first.date);
  }

  async function loadSlots() {
    try {
      slotsByDate = await S.api("/delivery/slots?days=14");
      renderDays();
    } catch (error) {
      S.qs("#slot-grid").innerHTML = '<div class="alert error" style="grid-column:1/-1">' + S.escapeHtml(error.message) + '</div>';
    }
  }

  function renderPreview(data) {
    const items = (data.items || []).map(function (item) {
      return '<li><span>' + Number(item.quantity) + '× ' + S.escapeHtml(item.name) + '</span><strong>' + S.formatMoney(item.line_total_cents) + '</strong></li>';
    }).join("");
    const coupon = data.coupon
      ? '<div class="summary-row"><span>Cupom ' + S.escapeHtml(data.coupon.code) + '</span><strong>− ' + S.formatMoney(data.coupon.discount_cents) + '</strong></div>'
      : "";
    S.qs("#preview-details").innerHTML =
      '<ul class="preview-items">' + items + '</ul>' +
      coupon +
      '<div class="summary-row"><span>Entrega em</span><strong>' + S.escapeHtml(data.delivery.city) + '/' + S.escapeHtml(data.delivery.state) + '</strong></div>' +
      '<div class="summary-row"><span>Horário</span><strong>' + S.formatDateBR(data.slot.date) + ' · ' + S.escapeHtml(data.slot.start_time) + '–' + S.escapeHtml(data.slot.end_time) + '</strong></div>' +
      '<div class="summary-row"><span>Taxa</span><strong>' + S.formatMoney(data.delivery.fee_cents) + '</strong></div>' +
      '<div class="summary-total"><span>Total</span><strong>' + S.formatMoney(data.total_cents) + '</strong></div>';
    previewBox.hidden = false;
    S.qs("#checkout-discount").textContent = S.formatMoney(data.discount_cents);
    S.qs("#checkout-total").textContent = S.formatMoney(data.total_cents);
    S.qs("#checkout-fee").textContent = S.formatMoney(data.delivery.fee_cents);
  }

  async function review() {
    if (!validate()) return;
    clearErrors();
    const body = payload();
    S.setBusy(previewButton, true, "Revisando...");
    try {
      preview = await S.api("/checkout/preview", { method: "POST", body: body });
      previewPayload = body;
      renderPreview(preview);
      previewButton.hidden = true;
      confirmButton.hidden = false;
      confirmButton.disabled = false;
    } catch (error) {
      showAlert(error.message);
      (error.details || []).forEach(function (detail) {
        setError(detail.field, detail.message);
      });
      if (error.code === "SLOT_INDISPONIVEL") {
        selectedSlot = null;
        loadSlots();
      }
    } finally {
      S.setBusy(previewButton, false);
    }
  }

  async function confirmOrder() {
    if (!preview || !previewPayload) return;
    S.setBusy(confirmButton, true, "Criando pedido...");
    try {
      const order = await S.api("/orders", { method: "POST", body: previewPayload });
      S.saveLastOrder(order);
      S.clearCart();
      window.location.href = "/pedido?numero=" + encodeURIComponent(order.order_number);
    } catch (error) {
      showAlert(error.message);
      (error.details || []).forEach(function (detail) { setError(detail.field, detail.message); });
      S.setBusy(confirmButton, false);
      if (error.code === "SLOT_INDISPONIVEL" || error.code === "ESTOQUE_INSUFICIENTE" || error.code === "PRODUTO_INDISPONIVEL") {
        invalidatePreview();
        loadSlots();
      }
    }
  }

  form.addEventListener("input", function (event) {
    if (event.target === cepInput) {
      cepData = null;
      S.qs("#cep-status").className = "";
      S.qs("#cep-status").textContent = "Entrega somente em Araucária/PR.";
    }
    if (event.target === couponInput) {
      S.qs("#coupon-status").textContent = "O desconto é validado ao revisar o pedido.";
    }
    invalidatePreview();
  });

  S.qs("#cep-button").addEventListener("click", lookupCep);
  cepInput.addEventListener("blur", function () {
    if (digits(cepInput.value).length === 8 && !cepData) lookupCep();
  });

  S.qs("#coupon-button").addEventListener("click", function () {
    couponInput.value = couponInput.value.trim().toUpperCase();
    if (!couponInput.value) {
      S.qs("#coupon-status").textContent = "Informe um código para aplicar.";
      return;
    }
    S.qs("#coupon-status").textContent = "Cupom " + couponInput.value + " será validado ao revisar o pedido.";
    invalidatePreview();
  });

  S.qs("#slot-days").addEventListener("click", function (event) {
    const button = event.target.closest("[data-day]");
    if (!button) return;
    S.qsa("#slot-days .slot-day").forEach(function (node) {
      node.classList.remove("selected");
      node.setAttribute("aria-selected", "false");
    });
    button.classList.add("selected");
    button.setAttribute("aria-selected", "true");
    selectedSlot = null;
    invalidatePreview();
    renderSlots(button.getAttribute("data-day"));
  });

  S.qs("#slot-grid").addEventListener("click", function (event) {
    const button = event.target.closest(".slot[data-time]");
    if (!button || button.disabled) return;
    selectedSlot = { date: button.getAttribute("data-date"), start_time: button.getAttribute("data-time") };
    S.qsa("#slot-grid .slot").forEach(function (node) {
      node.classList.remove("selected");
      node.setAttribute("aria-pressed", "false");
    });
    button.classList.add("selected");
    button.setAttribute("aria-pressed", "true");
    S.qs("#error-slot").hidden = true;
    invalidatePreview();
  });

  previewButton.addEventListener("click", review);
  confirmButton.addEventListener("click", confirmOrder);

  async function init() {
    renderSummary();
    try {
      store = await S.getStore();
      fee = store.delivery_fee_cents;
      S.qs("#checkout-fee").textContent = S.formatMoney(fee);
      S.qs("#checkout-total").textContent = S.formatMoney(S.cartSubtotal(cart) + fee);
      S.qs("#delivery-hint").textContent = "Taxa fixa de " + S.formatMoney(store.delivery_fee_cents) + " · Prazo estimado de " + store.delivery_estimated_minutes + " minutos · Entrega em " + store.city + "/" + store.state + ".";
    } catch (_error) {
      /* a API ainda valida a taxa no preview */
    }
    loadSlots();
  }

  init();
})();
