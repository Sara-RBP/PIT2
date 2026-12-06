/* ==========================================================================
   Confirmação e consulta de pedido.
   ========================================================================== */
(function () {
  "use strict";

  const S = window.Sara;
  const confirmation = S.qs("#confirmation");
  const statusPanel = S.qs("#status-panel");
  const lookupCard = S.qs("#lookup-card");
  const lookupForm = S.qs("#lookup-form");
  const lookupError = S.qs("#lookup-error");
  const queryNumber = S.getQuery("numero");
  const lastOrder = S.readLastOrder();

  function whatsappLink(phone, orderNumber) {
    const digits = String(phone || "").replace(/\D/g, "");
    const text = encodeURIComponent("Olá! Gostaria de falar sobre o pedido #" + orderNumber + " da Sara Cupcakes.");
    return digits ? "https://wa.me/" + digits + "?text=" + text : "#";
  }

  function timeline(history) {
    if (!history || !history.length) return "";
    return '<ul class="timeline">' + history.map(function (item) {
      return '<li><strong>' + S.escapeHtml(item.to_status_label || item.to_status) + '</strong>' +
        '<span>' + S.formatDateTimeBR(item.created_at) + (item.note ? " · " + S.escapeHtml(item.note) : "") + '</span></li>';
    }).join("") + '</ul>';
  }

  function renderConfirmation(order) {
    confirmation.hidden = false;
    lookupCard.hidden = true;
    statusPanel.hidden = true;
    confirmation.innerHTML =
      '<div class="order-card">' +
        '<div class="alert success"><strong>Pedido criado com sucesso!</strong><span>Guarde o número e o e-mail para acompanhar.</span></div>' +
        '<div style="display:flex;justify-content:space-between;gap:12px;align-items:flex-start;margin:18px 0 8px">' +
          '<div><span class="eyebrow">Pedido</span><div class="order-number">#' + S.escapeHtml(order.order_number) + '</div></div>' +
          '<span class="status-pill ' + S.statusClass(order.status) + '">' + S.escapeHtml(order.status_label) + '</span>' +
        '</div>' +
        '<div class="order-meta">' +
          '<div><span>Total</span><strong>' + S.formatMoney(order.total_cents) + '</strong></div>' +
          '<div><span>Entrega</span><strong>' + S.formatDateBR(order.delivery.date) + ' · ' + S.escapeHtml(order.delivery.start_time) + '–' + S.escapeHtml(order.delivery.end_time) + '</strong></div>' +
          '<div><span>Cidade</span><strong>' + S.escapeHtml(order.delivery.city) + '/' + S.escapeHtml(order.delivery.state) + '</strong></div>' +
          '<div><span>Expira em</span><strong>' + S.formatDateTimeBR(order.expires_at) + '</strong></div>' +
        '</div>' +
        '<h3>Itens</h3>' +
        '<ul class="preview-items">' + (order.items || []).map(function (item) {
          return '<li><span>' + Number(item.quantity) + '× ' + S.escapeHtml(item.name) + '</span><strong>' + S.formatMoney(item.line_total_cents) + '</strong></li>';
        }).join("") + '</ul>' +
        '<div class="pix-box">' +
          '<strong>Pague com PIX</strong>' +
          '<p style="margin:6px 0 0">Chave PIX (' + S.escapeHtml(order.pix.holder) + '):</p>' +
          '<code id="pix-key">' + S.escapeHtml(order.pix.key) + '</code>' +
          '<div class="pix-actions no-print">' +
            '<button class="btn small ghost" type="button" id="copy-pix">Copiar chave PIX</button>' +
            '<a class="btn small primary" target="_blank" rel="noopener" href="' + whatsappLink(order.pix.whatsapp, order.order_number) + '">Enviar comprovante no WhatsApp</a>' +
            '<button class="btn small ghost" type="button" data-print-order>Imprimir</button>' +
          '</div>' +
          '<p class="hint" style="margin-top:10px">' + S.escapeHtml(order.pix.instructions) + '</p>' +
        '</div>' +
        '<p class="hint">O status será atualizado depois que a loja confirmar o pagamento. Use o número <strong>#' + S.escapeHtml(order.order_number) + '</strong> e o e-mail informado para consultar.</p>' +
      '</div>';

    const copy = S.qs("#copy-pix");
    copy.addEventListener("click", async function () {
      try {
        await navigator.clipboard.writeText(order.pix.key);
        copy.textContent = "Chave copiada!";
      } catch (_error) {
        const range = document.createRange();
        range.selectNodeContents(S.qs("#pix-key"));
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        copy.textContent = "Selecione e copie";
      }
      window.setTimeout(function () { copy.textContent = "Copiar chave PIX"; }, 1800);
    });
  }

  function renderStatus(order) {
    statusPanel.hidden = false;
    lookupCard.hidden = true;
    confirmation.hidden = true;
    statusPanel.innerHTML =
      '<div class="order-card">' +
        '<div style="display:flex;justify-content:space-between;gap:12px;align-items:flex-start">' +
          '<div><span class="eyebrow">Pedido</span><div class="order-number">#' + S.escapeHtml(order.order_number) + '</div></div>' +
          '<span class="status-pill ' + S.statusClass(order.status) + '">' + S.escapeHtml(order.status_label) + '</span>' +
        '</div>' +
        '<div class="order-meta">' +
          '<div><span>Pagamento</span><strong>' + S.escapeHtml(order.payment_status_label) + '</strong></div>' +
          '<div><span>Total</span><strong>' + S.formatMoney(order.total_cents) + '</strong></div>' +
          '<div><span>Entrega</span><strong>' + S.formatDateBR(order.delivery.date) + ' · ' + S.escapeHtml(order.delivery.start_time) + '–' + S.escapeHtml(order.delivery.end_time) + '</strong></div>' +
          '<div><span>Cidade</span><strong>' + S.escapeHtml(order.delivery.city) + '/' + S.escapeHtml(order.delivery.state) + '</strong></div>' +
        '</div>' +
        '<h3>Itens</h3>' +
        '<ul class="preview-items">' + (order.items || []).map(function (item) {
          return '<li><span>' + Number(item.quantity) + '× ' + S.escapeHtml(item.name) + '</span></li>';
        }).join("") + '</ul>' +
        '<h3 style="margin-top:20px">Histórico</h3>' +
        timeline(order.history) +
        '<div class="order-actions no-print">' +
          '<button class="btn ghost small" type="button" data-print-order>Imprimir comprovante</button>' +
          '<button class="btn ghost small" type="button" id="new-lookup">Consultar outro pedido</button>' +
        '</div>' +
      '</div>';
    S.qs("#new-lookup").addEventListener("click", resetLookup);
  }

  function resetLookup() {
    statusPanel.hidden = true;
    confirmation.hidden = true;
    lookupCard.hidden = false;
    S.qs("#lookup-number").value = "";
    S.qs("#lookup-email").value = "";
    S.qs("#lookup-number").focus();
  }

  async function lookup(number, email) {
    const button = S.qs("#lookup-button");
    S.setBusy(button, true, "Consultando...");
    lookupError.hidden = true;
    try {
      const order = await S.api("/orders/lookup", {
        method: "POST",
        body: { order_number: Number(number), email: email },
      });
      renderStatus(order);
    } catch (error) {
      lookupError.textContent = error.message;
      lookupError.hidden = false;
    } finally {
      S.setBusy(button, false);
    }
  }

  lookupForm.addEventListener("submit", function (event) {
    event.preventDefault();
    const number = S.qs("#lookup-number").value.trim();
    const email = S.qs("#lookup-email").value.trim();
    if (!/^\d+$/.test(number)) {
      lookupError.textContent = "Informe o número do pedido.";
      lookupError.hidden = false;
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      lookupError.textContent = "Informe o e-mail usado no pedido.";
      lookupError.hidden = false;
      return;
    }
    lookup(Number(number), email);
  });

  document.addEventListener("click", function (event) {
    if (event.target.closest("[data-print-order]")) window.print();
  });

  if (lastOrder && (!queryNumber || String(lastOrder.order_number) === String(queryNumber))) {
    renderConfirmation(lastOrder);
  } else {
    lookupCard.hidden = false;
    if (queryNumber) S.qs("#lookup-number").value = queryNumber;
    S.qs("#lookup-email").focus();
  }
})();
