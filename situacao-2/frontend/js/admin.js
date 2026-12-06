/* ==========================================================================
   Sara Cupcakes — painel administrativo (SPA em JavaScript puro).
   ========================================================================== */
(function () {
  "use strict";

  const S = window.Sara;
  const TITLES = {
    dashboard: "Visão geral",
    orders: "Pedidos",
    products: "Produtos",
    categories: "Categorias",
    coupons: "Cupons",
    slots: "Horários de entrega",
    settings: "Configurações",
  };

  const STATUS_OPTIONS = [
    ["aguardando_pagamento", "Aguardando pagamento"],
    ["pago", "Pago"],
    ["em_preparo", "Em preparo"],
    ["pronto_para_entrega", "Pronto para entrega"],
    ["saiu_para_entrega", "Saiu para entrega"],
    ["entregue", "Entregue"],
    ["cancelado", "Cancelado"],
  ];

  let csrfToken = "";
  let currentTab = "dashboard";
  const modal = S.qs("#modal");
  const modalTitle = S.qs("#modal-title");
  const modalBody = S.qs("#modal-body");
  const modalFoot = S.qs("#modal-foot");
  const content = S.qs("#admin-content");
  let modalOnClose = null;

  function api(path, options) {
    const opts = Object.assign({ method: "GET", headers: {}, raw: true }, options || {});
    const headers = new Headers(opts.headers || {});
    if (csrfToken) headers.set("X-CSRF-Token", csrfToken);
    let body = opts.body;
    if (body && !(body instanceof FormData) && typeof body !== "string") {
      headers.set("Content-Type", "application/json");
      body = JSON.stringify(body);
    }
    return S.api(path, Object.assign({}, opts, { headers, body })).catch(function (error) {
      if (error.status === 401 && window.location.pathname !== "/admin/login") {
        window.location.replace("/admin/login");
        return Promise.reject(error);
      }
      return Promise.reject(error);
    });
  }

  /* ------------------------------ utilidades ------------------------------ */

  function showError(message) {
    S.toast(message, "error");
  }

  function pill(status) {
    const map = {
      aguardando_pagamento: "warn",
      pago: "ok",
      em_preparo: "info",
      pronto_para_entrega: "info",
      saiu_para_entrega: "info",
      entregue: "ok",
      cancelado: "bad",
      pendente: "warn",
      aprovado: "ok",
      reembolsado: "bad",
    };
    return '<span class="pill ' + (map[status] || "") + '">' + S.escapeHtml(status) + "</span>";
  }

  function emptyRow(colspan, message) {
    return '<tr><td class="empty-row" colspan="' + colspan + '">' + S.escapeHtml(message || "Nenhum registro encontrado.") + "</td></tr>";
  }

  function openModal(title, bodyHtml, footHtml, onClose) {
    modalTitle.textContent = title;
    modalBody.innerHTML = bodyHtml;
    modalFoot.innerHTML = footHtml || "";
    modalOnClose = onClose || null;
    modal.hidden = false;
    document.body.classList.add("modal-open");
    S.qs("#modal-close").focus();
  }

  function closeModal() {
    modal.hidden = true;
    S.qsa('#modal-body img[src^="blob:"]').forEach(function (img) { URL.revokeObjectURL(img.src); });
    modalBody.innerHTML = "";
    modalFoot.innerHTML = "";
    document.body.classList.remove("modal-open");
    if (modalOnClose) { modalOnClose(); modalOnClose = null; }
  }

  function confirmDialog(message, onConfirm) {
    openModal(
      "Confirmação",
      '<p style="margin:0">' + S.escapeHtml(message) + "</p>",
      '<button class="btn ghost" type="button" data-close>Cancelar</button>' +
        '<button class="btn danger" type="button" data-confirm>Confirmar</button>',
      null
    );
    S.qs("[data-close]").addEventListener("click", closeModal);
    S.qs("[data-confirm]").addEventListener("click", function () {
      closeModal();
      onConfirm();
    });
  }

  function promptForm(title, fieldsHtml, submitLabel, onSubmit) {
    openModal(
      title,
      '<form class="admin-form" id="modal-form">' + fieldsHtml + '</form>',
      '<button class="btn ghost" type="button" data-close>Cancelar</button>' +
        '<button class="btn primary" type="submit" form="modal-form">' + S.escapeHtml(submitLabel || "Salvar") + "</button>"
    );
    S.qs("[data-close]").addEventListener("click", closeModal);
    S.qs("#modal-form").addEventListener("submit", function (event) {
      event.preventDefault();
      const data = {};
      S.qsa("#modal-form input, #modal-form select, #modal-form textarea").forEach(function (input) {
        if (input.type === "checkbox") data[input.name] = input.checked;
        else if (input.name) data[input.name] = input.value;
      });
      onSubmit(data, this);
    });
  }

  function field(label, name, value, options) {
    const opts = options || {};
    const type = opts.type || "text";
    const attrs = [];
    if (opts.required) attrs.push("required");
    if (opts.min !== undefined) attrs.push('min="' + S.escapeHtml(opts.min) + '"');
    if (opts.max !== undefined) attrs.push('max="' + S.escapeHtml(opts.max) + '"');
    if (opts.step !== undefined) attrs.push('step="' + S.escapeHtml(opts.step) + '"');
    if (opts.placeholder) attrs.push('placeholder="' + S.escapeHtml(opts.placeholder) + '"');
    if (opts.maxlength) attrs.push('maxlength="' + S.escapeHtml(opts.maxlength) + '"');
    const input =
      type === "textarea"
        ? '<textarea id="f-' + name + '" name="' + name + '" ' + attrs.join(" ") + ">" + S.escapeHtml(value == null ? "" : value) + "</textarea>"
        : '<input id="f-' + name + '" name="' + name + '" type="' + type + '" value="' + S.escapeHtml(value == null ? "" : value) + '" ' + attrs.join(" ") + ">";
    return '<div class="field"><label for="f-' + name + '">' + S.escapeHtml(label) + "</label>" + input + "</div>";
  }

  function selectField(label, name, value, entries) {
    return '<div class="field"><label for="f-' + name + '">' + S.escapeHtml(label) + "</label>" +
      '<select id="f-' + name + '" name="' + name + '">' +
      entries.map(function (entry) {
        const selected = String(entry[0]) === String(value) ? " selected" : "";
        return '<option value="' + S.escapeHtml(entry[0]) + '"' + selected + ">" + S.escapeHtml(entry[1]) + "</option>";
      }).join("") +
      "</select></div>";
  }

  /* ------------------------------- sessão --------------------------------- */

  async function boot() {
    try {
      const data = await S.api("/admin/session");
      if (!data || !data.authenticated) {
        window.location.replace("/admin/login");
        return;
      }
      csrfToken = data.csrf_token || "";
      S.qs("#admin-user-name").textContent = data.user.name || data.user.email;
      S.qs("#admin-user-email").textContent = data.user.email;
      render("dashboard");
    } catch (_error) {
      window.location.replace("/admin/login");
    }
  }

  S.qs("#logout-button").addEventListener("click", async function () {
    try {
      await api("/admin/logout", { method: "POST" });
    } catch (_error) { /* segue mesmo com erro */ }
    window.location.replace("/admin/login");
  });

  S.qs("#menu-toggle").addEventListener("click", function () {
    S.qs("#admin-sidebar").classList.toggle("open");
  });

  S.qs("#modal-close").addEventListener("click", closeModal);
  modal.addEventListener("click", function (event) {
    if (event.target === modal) closeModal();
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !modal.hidden) closeModal();
  });

  /* ---------------------------- navegação -------------------------------- */

  S.qsa(".admin-nav button[data-tab]").forEach(function (button) {
    button.addEventListener("click", function () {
      S.qs("#admin-sidebar").classList.remove("open");
      render(button.getAttribute("data-tab"));
    });
  });

  function render(tab) {
    currentTab = tab;
    S.qsa(".admin-nav button[data-tab]").forEach(function (button) {
      button.classList.toggle("active", button.getAttribute("data-tab") === tab);
    });
    S.qs("#admin-title").textContent = TITLES[tab] || "";
    content.innerHTML = '<div class="skeleton" style="height:120px"></div>';
    window.scrollTo(0, 0);
    RENDERERS[tab]().catch(function (error) {
      content.innerHTML = '<div class="alert error">' + S.escapeHtml(error.message || "Erro ao carregar.") + "</div>";
    });
  }

  /* ------------------------------ dashboard ------------------------------- */

  async function renderDashboard() {
    const data = (await api("/admin/dashboard")).data;
    content.innerHTML =
      (data.config_warning
        ? '<div class="alert warning" style="margin-bottom:16px"><strong>Atenção:</strong> ' + S.escapeHtml(data.config_warning) + "</div>"
        : "") +
      '<div class="stat-grid">' +
        statCard("Pedidos hoje", data.orders_today, "criados hoje") +
        statCard("Aguardando pagamento", data.orders_pending_payment, "reservados por 30 min") +
        statCard("Em andamento", data.orders_in_progress, "pagos e em preparo") +
        statCard("Entregues hoje", data.orders_delivered_today, "pedidos concluídos") +
        statCard("Receita de hoje", data.revenue_today_formatted, "pagamentos confirmados") +
        statCard("Produtos esgotados", data.products_sold_out, "com estoque zero") +
      "</div>" +
      '<div class="admin-grid-2">' +
        '<div class="admin-panel"><h3>Próximos horários livres</h3>' +
          (data.next_slots.length
            ? '<ul class="history-list">' + data.next_slots.map(function (slot) {
                return "<li>" + S.formatDateBR(slot.date) + " <strong>" + S.escapeHtml(slot.start_time) + "–" + S.escapeHtml(slot.end_time) + "</strong><span>disponível</span></li>";
              }).join("") + "</ul>"
            : "<p class='muted' style='font-size:.84rem;color:var(--gray-500);margin:0'>Nenhum horário livre na janela.</p>") +
        "</div>" +
        '<div class="admin-panel"><h3>Atalhos</h3>' +
          '<p style="font-size:.86rem;color:var(--gray-500)">Use o menu lateral para gerenciar pedidos, produtos, cupons e horários de entrega.</p>' +
          '<div class="admin-actions">' +
            '<button class="btn small primary" type="button" data-goto="orders">Ver pedidos</button>' +
            '<button class="btn small ghost" type="button" data-goto="slots">Bloquear horários</button>' +
            '<button class="btn small ghost" type="button" data-goto="settings">Configurações</button>' +
          "</div>" +
        "</div>" +
      "</div>";
    S.qsa("[data-goto]").forEach(function (button) {
      button.addEventListener("click", function () { render(button.getAttribute("data-goto")); });
    });
  }

  function statCard(label, value, hint) {
    return '<div class="stat-card"><span>' + S.escapeHtml(label) + "</span><strong>" + S.escapeHtml(value == null ? "—" : value) + "</strong><small>" + S.escapeHtml(hint || "") + "</small></div>";
  }

  /* ------------------------------- pedidos -------------------------------- */

  let ordersPage = 1;

  async function renderOrders() {
    ordersPage = 1;
    content.innerHTML =
      '<div class="admin-section-head">' +
        "<div><h2>Pedidos</h2><p>Confirme pagamentos e acompanhe a entrega.</p></div>" +
      "</div>" +
      '<div class="admin-panel">' +
        '<div class="admin-filters">' +
          '<label>Status<select id="orders-status"><option value="">Todos</option>' +
            STATUS_OPTIONS.map(function (entry) { return '<option value="' + entry[0] + '">' + entry[1] + "</option>"; }).join("") +
          "</select></label>" +
          '<label>Busca<input id="orders-q" type="search" placeholder="Nome, e-mail ou número"></label>' +
          '<label>De<input id="orders-from" type="date"></label>' +
          '<label>Até<input id="orders-to" type="date"></label>' +
          '<button class="btn small primary" type="button" id="orders-filter">Filtrar</button>' +
          '<button class="btn small ghost" type="button" id="orders-refresh">Atualizar</button>' +
        "</div>" +
      "</div>" +
      '<div class="table-wrap"><table class="admin-table" id="orders-table"><thead><tr>' +
        "<th>Pedido</th><th>Cliente</th><th>Status</th><th>Pagamento</th><th>Entrega</th><th>Total</th><th>Ações</th>" +
      "</tr></thead><tbody><tr><td class='empty-row' colspan='7'>Carregando...</td></tr></tbody></table></div>" +
      '<div class="admin-actions" style="margin-top:12px" id="orders-pagination"></div>';

    S.qs("#orders-filter").addEventListener("click", function () { ordersPage = 1; loadOrders(); });
    S.qs("#orders-refresh").addEventListener("click", function () { ordersPage = 1; loadOrders(); });
    loadOrders();
  }

  async function loadOrders() {
    const params = new URLSearchParams();
    params.set("page", String(ordersPage));
    params.set("per_page", "10");
    if (S.qs("#orders-status").value) params.set("status", S.qs("#orders-status").value);
    if (S.qs("#orders-q").value.trim()) params.set("q", S.qs("#orders-q").value.trim());
    if (S.qs("#orders-from").value) params.set("date_from", S.qs("#orders-from").value);
    if (S.qs("#orders-to").value) params.set("date_to", S.qs("#orders-to").value);
    const payload = await api("/admin/orders?" + params.toString());
    const orders = payload.data || [];
    const meta = payload.meta || {};
    const tbody = S.qs("#orders-table tbody");
    tbody.innerHTML = orders.length
      ? orders.map(function (order) {
          return "<tr>" +
            "<td class='nowrap'><strong>#" + S.escapeHtml(order.order_number) + "</strong><br><span class='muted'>" + S.formatDateTimeBR(order.created_at) + "</span></td>" +
            "<td>" + S.escapeHtml(order.customer_name) + "<br><span class='muted'>" + S.escapeHtml(order.customer_phone || order.customer_email) + "</span></td>" +
            "<td>" + pill(order.status) + "</td>" +
            "<td>" + pill(order.payment_status) + "</td>" +
            "<td class='nowrap'>" + S.formatDateBR(order.delivery_date) + "<br><span class='muted'>" + S.escapeHtml(order.delivery_start_time) + "–" + S.escapeHtml(order.delivery_end_time) + "</span></td>" +
            "<td class='nowrap'><strong>" + S.escapeHtml(order.total_formatted) + "</strong></td>" +
            "<td><div class='actions'>" +
              '<button class="btn tiny ghost" type="button" data-view="' + order.id + '">Ver</button>' +
              (order.status === "aguardando_pagamento" ? '<button class="btn tiny primary" type="button" data-pay="' + order.id + '">Confirmar pagamento</button>' : "") +
              (order.status === "aguardando_pagamento" ? '<button class="btn tiny danger" type="button" data-cancel="' + order.id + '">Cancelar</button>' : "") +
            "</div></td>" +
          "</tr>";
        }).join("")
      : emptyRow(7);
    S.qs("#orders-pagination").innerHTML =
      '<button class="btn tiny ghost" type="button" data-page="' + (ordersPage - 1) + '"' + (ordersPage <= 1 ? " disabled" : "") + ">← Anterior</button>" +
      '<span class="pill">Página ' + ordersPage + " de " + Math.max(1, Math.ceil(meta.total / 10)) + " · " + meta.total + " pedidos</span>" +
      '<button class="btn tiny ghost" type="button" data-page="' + (ordersPage + 1) + '"' + (ordersPage * 10 >= meta.total ? " disabled" : "") + ">Próxima →</button>";

    S.qsa("#orders-table [data-view]").forEach(function (button) {
      button.addEventListener("click", function () { viewOrder(button.getAttribute("data-view")); });
    });
    S.qsa("#orders-table [data-pay]").forEach(function (button) {
      button.addEventListener("click", function () {
        confirmDialog("Confirmar o pagamento deste pedido? O estoque será baixado e o pedido entra em preparo.", function () {
          api("/admin/orders/" + button.getAttribute("data-pay") + "/confirm-payment", { method: "PATCH", body: {} })
            .then(function () { S.toast("Pagamento confirmado.", "success"); loadOrders(); })
            .catch(function (error) { showError(error.message); loadOrders(); });
        });
      });
    });
    S.qsa("#orders-table [data-cancel]").forEach(function (button) {
      button.addEventListener("click", function () {
        confirmDialog("Cancelar este pedido? Estoque, cupom e horário serão liberados.", function () {
          api("/admin/orders/" + button.getAttribute("data-cancel") + "/cancel", { method: "PATCH", body: { reason: "cancelado_pelo_admin" } })
            .then(function () { S.toast("Pedido cancelado.", "success"); loadOrders(); })
            .catch(function (error) { showError(error.message); loadOrders(); });
        });
      });
    });
    S.qsa("#orders-pagination [data-page]").forEach(function (button) {
      button.addEventListener("click", function () {
        ordersPage = Number(button.getAttribute("data-page"));
        loadOrders();
      });
    });
  }

  async function viewOrder(orderId) {
    const order = (await api("/admin/orders/" + orderId)).data;
    const actions = [];
    if (order.status === "aguardando_pagamento") {
      actions.push('<button class="btn primary" type="button" data-pay>' + "Confirmar pagamento" + "</button>");
      actions.push('<button class="btn danger" type="button" data-cancel>' + "Cancelar pedido" + "</button>");
    }
    const nextMap = {
      pago: "em_preparo",
      em_preparo: "pronto_para_entrega",
      pronto_para_entrega: "saiu_para_entrega",
      saiu_para_entrega: "entregue",
    };
    if (nextMap[order.status]) {
      actions.push('<button class="btn primary" type="button" data-next>' + "Avançar para " + S.escapeHtml(nextMap[order.status]) + "</button>");
    }
    openModal(
      "Pedido #" + order.order_number,
      '<div class="detail-grid">' +
        '<div class="detail-block"><h4>Status</h4><p>' + pill(order.status) + " " + pill(order.payment_status) + "</p>" +
          (order.cancel_reason ? "<p>Motivo do cancelamento: " + S.escapeHtml(order.cancel_reason_label || order.cancel_reason) + "</p>" : "") +
          "<p>Pagamento confirmado: " + (order.payment_confirmed_at ? S.formatDateTimeBR(order.payment_confirmed_at) : "—") + "</p></div>" +
        '<div class="detail-block"><h4>Cliente</h4><p>' + S.escapeHtml(order.customer.name) + "</p><p>" + S.escapeHtml(order.customer.email) + "</p><p>" + S.escapeHtml(order.customer.phone) + "</p></div>" +
        '<div class="detail-block"><h4>Entrega</h4><p>' + S.escapeHtml(order.address.street) + ", " + S.escapeHtml(order.address.number) + (order.address.complement ? " — " + S.escapeHtml(order.address.complement) : "") + "</p><p>" + S.escapeHtml(order.address.neighborhood) + " · " + S.escapeHtml(order.address.city) + "/" + S.escapeHtml(order.address.state) + " · CEP " + S.escapeHtml(order.address.cep) + "</p><p>" + S.formatDateBR(order.delivery.date) + " · " + S.escapeHtml(order.delivery.start_time) + "–" + S.escapeHtml(order.delivery.end_time) + "</p></div>" +
        '<div class="detail-block"><h4>Valores</h4><p>Subtotal: ' + S.formatMoney(order.subtotal_cents) + "</p><p>Desconto" + (order.coupon_code ? " (" + S.escapeHtml(order.coupon_code) + ")" : "") + ": " + S.formatMoney(order.discount_cents) + "</p><p>Entrega: " + S.formatMoney(order.delivery_fee_cents) + "</p><p><strong>Total: " + S.formatMoney(order.total_cents) + "</strong></p></div>" +
        '<div class="detail-block full"><h4>Itens</h4>' +
          '<ul class="history-list">' + order.items.map(function (item) {
            return "<li>" + Number(item.quantity) + "× " + S.escapeHtml(item.name) + " <strong>" + S.formatMoney(item.line_total_cents) + "</strong></li>";
          }).join("") + "</ul></div>" +
        '<div class="detail-block full"><h4>Histórico</h4>' +
          '<ul class="history-list">' + order.history.map(function (item) {
            return "<li><strong>" + S.escapeHtml(item.to_status_label || item.to_status) + "</strong>" +
              "<span>" + S.formatDateTimeBR(item.created_at) + (item.note ? " · " + S.escapeHtml(item.note) : "") + "</span></li>";
          }).join("") + "</ul></div>" +
      "</div>",
      actions.join("") + '<button class="btn ghost" type="button" data-print>Imprimir</button>' +
        '<button class="btn ghost" type="button" data-close>' + "Fechar" + "</button>"
    );
    S.qsa("[data-close]").forEach(function (button) { button.addEventListener("click", closeModal); });
    const print = S.qs("[data-print]");
    if (print) print.addEventListener("click", function () { window.print(); });
    const pay = S.qs("[data-pay]");
    if (pay) pay.addEventListener("click", function () {
      api("/admin/orders/" + orderId + "/confirm-payment", { method: "PATCH", body: {} })
        .then(function (updated) { S.toast("Pagamento confirmado.", "success"); viewOrder(updated.data.id); loadOrders(); })
        .catch(function (error) { showError(error.message); closeModal(); loadOrders(); });
    });
    const cancel = S.qs("[data-cancel]");
    if (cancel) cancel.addEventListener("click", function () {
      api("/admin/orders/" + orderId + "/cancel", { method: "PATCH", body: { reason: "cancelado_pelo_admin" } })
        .then(function (updated) { S.toast("Pedido cancelado.", "success"); viewOrder(updated.data.id); loadOrders(); })
        .catch(function (error) { showError(error.message); });
    });
    const next = S.qs("[data-next]");
    if (next) next.addEventListener("click", function () {
      api("/admin/orders/" + orderId + "/status", { method: "PATCH", body: { status: nextMap[order.status] } })
        .then(function (updated) { S.toast("Status atualizado.", "success"); viewOrder(updated.data.id); loadOrders(); })
        .catch(function (error) { showError(error.message); });
    });
  }

  /* ------------------------------ produtos -------------------------------- */

  async function renderProducts() {
    const payload = await api("/admin/products?per_page=100");
    const categories = (await api("/admin/categories")).data;
    const products = payload.data || [];
    content.innerHTML =
      '<div class="admin-section-head">' +
        "<div><h2>Produtos</h2><p>" + (payload.meta ? payload.meta.total : products.length) + " produto(s) — estoque e reservas em tempo real.</p></div>" +
        '<div class="admin-actions">' +
          '<button class="btn small primary" type="button" id="product-create">Novo produto</button>' +
        "</div>" +
      "</div>" +
      '<div class="admin-panel"><div class="admin-filters">' +
        '<label>Busca<input id="products-search" type="search" placeholder="Nome do produto"></label>' +
        '<label>Ordenar<select id="products-sort">' +
          '<option value="">Padrão</option>' +
          '<option value="name">Nome A–Z</option>' +
          '<option value="price-asc">Menor preço</option>' +
          '<option value="price-desc">Maior preço</option>' +
          '<option value="stock-asc">Menor estoque</option>' +
        "</select></label>" +
        '<label class="check"><input type="checkbox" id="products-inactive"> Mostrar inativos</label>' +
      "</div></div>" +
      '<div class="table-wrap"><table class="admin-table"><thead><tr>' +
        "<th></th><th>Produto</th><th>Preço</th><th>Estoque</th><th>Reservado</th><th>Disponível</th><th>Categorias</th><th>Ações</th>" +
      "</tr></thead><tbody id='products-body'></tbody></table></div>";
    renderProductRows(products, categories);
    S.qs("#product-create").addEventListener("click", function () { productForm(null, categories); });
    S.qs("#products-inactive").addEventListener("change", function () { renderProductRows(products, categories); });
    S.qs("#products-sort").addEventListener("change", function () { renderProductRows(products, categories); });
    S.qs("#products-search").addEventListener("input", S.debounce(function () {
      renderProductRows(products, categories);
    }, 200));
  }

  function normalizeText(value) {
    return String(value || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  }

  function renderProductRows(products, categories) {
    const showInactive = S.qs("#products-inactive").checked;
    const term = normalizeText(S.qs("#products-search").value.trim());
    const sort = S.qs("#products-sort").value;
    const body = S.qs("#products-body");
    const visible = products.filter(function (product) {
      return (showInactive || product.is_active) &&
        (!term || normalizeText(product.name).indexOf(term) !== -1);
    });
    if (sort === "name") {
      visible.sort(function (a, b) { return a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" }); });
    } else if (sort === "price-asc") {
      visible.sort(function (a, b) { return Number(a.price_cents) - Number(b.price_cents); });
    } else if (sort === "price-desc") {
      visible.sort(function (a, b) { return Number(b.price_cents) - Number(a.price_cents); });
    } else if (sort === "stock-asc") {
      visible.sort(function (a, b) { return Number(a.available_quantity) - Number(b.available_quantity); });
    }
    body.innerHTML = visible.length
      ? visible.map(function (product) {
          return "<tr>" +
            '<td><img class="thumb" src="' + S.escapeHtml(S.imageUrl(product)) + '" alt="" width="42" height="36"></td>' +
            "<td><strong>" + S.escapeHtml(product.name) + "</strong><br><span class='muted'>" + S.escapeHtml(product.slug) + (product.is_active ? "" : " · inativo") + "</span></td>" +
            '<td class="nowrap">' + S.escapeHtml(product.price_formatted) + "</td>" +
            "<td>" + Number(product.stock_quantity) + "</td>" +
            "<td>" + Number(product.reserved_quantity) + "</td>" +
            '<td class="nowrap">' + (Number(product.available_quantity) <= 0 ? pill("esgotado") : Number(product.available_quantity)) + "</td>" +
            "<td>" + product.categories.map(function (cat) { return '<span class="pill">' + S.escapeHtml(cat.name) + "</span>"; }).join(" ") + "</td>" +
            "<td><div class='actions'>" +
              '<button class="btn tiny ghost" type="button" data-edit="' + product.id + '">Editar</button>' +
              '<button class="btn tiny ghost" type="button" data-stock="' + product.id + '">Estoque</button>' +
              (product.is_active ? '<button class="btn tiny danger" type="button" data-delete="' + product.id + '">Desativar</button>' : "") +
            "</div></td>" +
          "</tr>";
        }).join("")
      : emptyRow(8, "Nenhum produto encontrado.");

    S.qsa("#products-body [data-edit]").forEach(function (button) {
      button.addEventListener("click", function () {
        const product = products.find(function (item) { return item.id === button.getAttribute("data-edit"); });
        productForm(product, categories);
      });
    });
    S.qsa("#products-body [data-stock]").forEach(function (button) {
      button.addEventListener("click", function () {
        const product = products.find(function (item) { return item.id === button.getAttribute("data-stock"); });
        stockForm(product);
      });
    });
    S.qsa("#products-body [data-delete]").forEach(function (button) {
      button.addEventListener("click", function () {
        const product = products.find(function (item) { return item.id === button.getAttribute("data-delete"); });
        confirmDialog("Desativar \"" + product.name + "\"? O produto deixa de aparecer na vitrine.", function () {
          api("/admin/products/" + product.id, { method: "DELETE" })
            .then(function () { S.toast("Produto desativado.", "success"); renderProducts(); })
            .catch(function (error) { showError(error.message); });
        });
      });
    });
  }

  function productForm(product, categories) {
    const isNew = !product;
    const categoryIds = new Set(product ? product.categories.map(function (cat) { return cat.id; }) : categories.map(function (cat) { return cat.id; }));
    const checked = product && product.categories && product.categories.length
      ? product.categories.map(function (cat) { return cat.id; })
      : categories.map(function (cat) { return cat.id; });
    const checkboxes = categories.map(function (cat) {
      return '<label><input type="checkbox" name="category_ids" value="' + cat.id + '"' + (checked.includes(cat.id) ? " checked" : "") + ">" + S.escapeHtml(cat.name) + "</label>";
    }).join("");
    const currentImage = product && product.image_url ? S.imageUrl(product) : "";
    const fields =
      field("Nome", "name", product ? product.name : "", { required: true, maxlength: 120 }) +
      '<div class="field"><label for="f-description">Descrição</label><textarea id="f-description" name="description" required>' + S.escapeHtml(product ? product.description : "") + "</textarea></div>" +
      '<div class="field"><label for="f-ingredients">Ingredientes</label><textarea id="f-ingredients" name="ingredients" required>' + S.escapeHtml(product ? product.ingredients : "") + "</textarea></div>" +
      '<div class="form-grid">' +
        field("Preço (centavos)", "price_cents", product ? product.price_cents : "", { type: "number", min: 1, required: true }) +
        field("Estoque", "stock_quantity", product ? product.stock_quantity : 0, { type: "number", min: 0, required: true }) +
      "</div>" +
      '<div class="field"><label>Imagem (WebP/PNG/JPG, até 4 MB)</label>' +
        '<input id="f-image" name="image" type="file" accept="image/*">' +
        '<div class="image-preview" id="image-preview"' + (currentImage ? "" : " hidden") + ">" +
          '<img id="image-preview-img"' + (currentImage ? ' src="' + S.escapeHtml(currentImage) + '"' : "") + ' alt="Pré-visualização da imagem">' +
          '<small id="image-preview-meta">' + (currentImage ? "Imagem atual" : "") + "</small>" +
        "</div>" +
      "</div>" +
      '<div class="field"><label>Categorias</label><div class="check-list">' + checkboxes + "</div></div>";

    promptForm(isNew ? "Novo produto" : "Editar produto", fields, isNew ? "Criar" : "Salvar", function (data, form) {
      const body = new FormData();
      Object.keys(data).forEach(function (key) {
        if (key === "category_ids") return;
        body.append(key, data[key]);
      });
      S.qsa('#modal-form input[name="category_ids"]:checked').forEach(function (input) {
        body.append("category_ids", input.value);
      });
      const file = S.qs("#f-image").files[0];
      if (file) body.append("image", file);
      const request = isNew
        ? api("/admin/products", { method: "POST", body })
        : api("/admin/products/" + product.id, { method: "PUT", body });
      request
        .then(function () { S.toast(isNew ? "Produto criado." : "Produto atualizado.", "success"); closeModal(); renderProducts(); })
        .catch(function (error) {
          showError(error.message);
          (error.details || []).forEach(function (detail) { showError(detail.message); });
        });
    });

    const imageInput = S.qs("#f-image");
    let previewUrl = null;
    const resetPreview = function () {
      if (currentImage) {
        S.qs("#image-preview-img").src = currentImage;
        S.qs("#image-preview-meta").textContent = "Imagem atual";
        S.qs("#image-preview").hidden = false;
      } else {
        S.qs("#image-preview").hidden = true;
      }
    };
    imageInput.addEventListener("change", function () {
      const file = imageInput.files[0];
      const preview = S.qs("#image-preview");
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
        previewUrl = null;
      }
      if (!file) {
        resetPreview();
        return;
      }
      if (["image/webp", "image/png", "image/jpeg"].indexOf(file.type) === -1) {
        showError("Selecione um arquivo de imagem (WebP, PNG ou JPG).");
        imageInput.value = "";
        resetPreview();
        return;
      }
      if (file.size > 4 * 1024 * 1024) {
        showError("A imagem deve ter no máximo 4 MB.");
        imageInput.value = "";
        resetPreview();
        return;
      }
      previewUrl = URL.createObjectURL(file);
      S.qs("#image-preview-img").src = previewUrl;
      S.qs("#image-preview-meta").textContent = file.name + " · " + Math.ceil(file.size / 1024) + " KB";
      preview.hidden = false;
    });
  }

  function stockForm(product) {
    const fields =
      '<div class="alert info" style="margin-bottom:12px"><strong>' + S.escapeHtml(product.name) + "</strong><span>Estoque: " + Number(product.stock_quantity) + " · Reservado: " + Number(product.reserved_quantity) + " · Disponível: " + Number(product.available_quantity) + "</span></div>" +
      selectField("Tipo de movimento", "movement_type", "reposicao", [["reposicao", "Reposição"], ["ajuste", "Ajuste"]]) +
      field("Quantidade", "quantity", "", { type: "number", min: 1, required: true }) +
      '<div class="field" id="direction-field" hidden>' + selectField("Direção", "direction", "entrada", [["entrada", "Entrada"], ["saida", "Saída"]]) + "</div>" +
      field("Observação (opcional)", "note", "");
    promptForm("Movimentar estoque", fields, "Salvar", function (data) {
      api("/admin/products/" + product.id + "/stock", { method: "PATCH", body: data })
        .then(function () { S.toast("Estoque atualizado.", "success"); closeModal(); renderProducts(); })
        .catch(function (error) { showError(error.message); });
    });
    S.qs("#f-movement_type").addEventListener("change", function () {
      S.qs("#direction-field").hidden = this.value !== "ajuste";
    });
  }

  /* ------------------------------ categorias ------------------------------ */

  async function renderCategories() {
    const categories = (await api("/admin/categories")).data;
    content.innerHTML =
      '<div class="admin-section-head">' +
        "<div><h2>Categorias</h2><p>Organize os sabores do catálogo.</p></div>" +
        '<div class="admin-actions"><button class="btn small primary" type="button" id="category-create">Nova categoria</button></div>' +
      "</div>" +
      '<div class="table-wrap"><table class="admin-table"><thead><tr>' +
        "<th>Nome</th><th>Slug</th><th>Produtos</th><th>Ações</th>" +
      "</tr></thead><tbody>" +
      (categories.length
        ? categories.map(function (category) {
            return "<tr>" +
              "<td><strong>" + S.escapeHtml(category.name) + "</strong><br><span class='muted'>" + S.escapeHtml(category.description || "") + "</span></td>" +
              "<td>" + S.escapeHtml(category.slug) + "</td>" +
              "<td>" + Number(category.product_count || 0) + "</td>" +
              "<td><div class='actions'>" +
                '<button class="btn tiny ghost" type="button" data-edit="' + category.id + '">Editar</button>' +
                '<button class="btn tiny danger" type="button" data-delete="' + category.id + '">Excluir</button>' +
              "</div></td></tr>";
          }).join("")
        : emptyRow(4)) +
      "</tbody></table></div>";

    S.qs("#category-create").addEventListener("click", function () {
      categoryForm(null);
    });
    S.qsa("[data-edit]").forEach(function (button) {
      button.addEventListener("click", function () {
        const category = categories.find(function (item) { return item.id === button.getAttribute("data-edit"); });
        categoryForm(category);
      });
    });
    S.qsa("[data-delete]").forEach(function (button) {
      button.addEventListener("click", function () {
        const category = categories.find(function (item) { return item.id === button.getAttribute("data-delete"); });
        confirmDialog("Excluir a categoria \"" + category.name + "\"? Categorias com produtos não podem ser excluídas.", function () {
          api("/admin/categories/" + category.id, { method: "DELETE" })
            .then(function () { S.toast("Categoria excluída.", "success"); renderCategories(); })
            .catch(function (error) { showError(error.message); });
        });
      });
    });
  }

  function categoryForm(category) {
    const isNew = !category;
    const fields =
      field("Nome", "name", category ? category.name : "", { required: true, maxlength: 80 }) +
      '<div class="field"><label for="f-description">Descrição (opcional)</label><textarea id="f-description" name="description">' + S.escapeHtml(category && category.description ? category.description : "") + "</textarea></div>";
    promptForm(isNew ? "Nova categoria" : "Editar categoria", fields, isNew ? "Criar" : "Salvar", function (data) {
      const request = isNew
        ? api("/admin/categories", { method: "POST", body: data })
        : api("/admin/categories/" + category.id, { method: "PUT", body: data });
      request
        .then(function () { S.toast(isNew ? "Categoria criada." : "Categoria atualizada.", "success"); closeModal(); renderCategories(); })
        .catch(function (error) {
          showError(error.message);
          (error.details || []).forEach(function (detail) { showError(detail.message); });
        });
    });
  }

  /* -------------------------------- cupons --------------------------------- */

  async function renderCoupons() {
    const coupons = (await api("/admin/coupons")).data;
    content.innerHTML =
      '<div class="admin-section-head">' +
        "<div><h2>Cupons de desconto</h2><p>Percentual ou valor fixo, com validade e limite de uso.</p></div>" +
        '<div class="admin-actions"><button class="btn small primary" type="button" id="coupon-create">Novo cupom</button></div>' +
      "</div>" +
      '<div class="table-wrap"><table class="admin-table"><thead><tr>' +
        "<th>Código</th><th>Tipo</th><th>Valor</th><th>Pedido mínimo</th><th>Usos</th><th>Validade</th><th>Status</th><th>Ações</th>" +
      "</tr></thead><tbody>" +
      (coupons.length
        ? coupons.map(function (coupon) {
            return "<tr>" +
              "<td><strong>" + S.escapeHtml(coupon.code) + "</strong></td>" +
              "<td>" + S.escapeHtml(coupon.type_label) + "</td>" +
              "<td>" + (coupon.type === "percentual" ? coupon.value + "%" : S.formatMoney(Math.round(coupon.value * 100))) + "</td>" +
              "<td>" + S.formatMoney(coupon.min_order_cents) + "</td>" +
              "<td>" + Number(coupon.used_count) + " / " + (coupon.max_uses == null ? "∞" : Number(coupon.max_uses)) + "</td>" +
              "<td class='nowrap'>" + (coupon.starts_at ? S.formatDateBR(coupon.starts_at) : "—") + " até " + (coupon.expires_at ? S.formatDateBR(coupon.expires_at) : "—") + "</td>" +
              "<td>" + (coupon.is_active ? pill("ativo") : pill("inativo")) + "</td>" +
              "<td><div class='actions'>" +
                '<button class="btn tiny ghost" type="button" data-edit="' + coupon.id + '">Editar</button>' +
                '<button class="btn tiny danger" type="button" data-delete="' + coupon.id + '">Excluir</button>' +
              "</div></td></tr>";
          }).join("")
        : emptyRow(8)) +
      "</tbody></table></div>";

    S.qs("#coupon-create").addEventListener("click", function () { couponForm(null); });
    S.qsa("[data-edit]").forEach(function (button) {
      button.addEventListener("click", function () {
        const coupon = coupons.find(function (item) { return item.id === button.getAttribute("data-edit"); });
        couponForm(coupon);
      });
    });
    S.qsa("[data-delete]").forEach(function (button) {
      button.addEventListener("click", function () {
        const coupon = coupons.find(function (item) { return item.id === button.getAttribute("data-delete"); });
        confirmDialog("Excluir o cupom " + coupon.code + "? Ele deixa de valer imediatamente.", function () {
          api("/admin/coupons/" + coupon.id, { method: "DELETE" })
            .then(function () { S.toast("Cupom excluído.", "success"); renderCoupons(); })
            .catch(function (error) { showError(error.message); });
        });
      });
    });
  }

  function datetimeLocal(iso) {
    if (!iso) return "";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "";
    const pad = function (n) { return String(n).padStart(2, "0"); };
    return date.getFullYear() + "-" + pad(date.getMonth() + 1) + "-" + pad(date.getDate()) + "T" + pad(date.getHours()) + ":" + pad(date.getMinutes());
  }

  function couponForm(coupon) {
    const isNew = !coupon;
    const type = coupon ? coupon.type : "percentual";
    const fields =
      field("Código", "code", coupon ? coupon.code : "", { required: true, maxlength: 40, placeholder: "OUTONO15" }) +
      '<div class="form-grid">' +
        selectField("Tipo", "type", type, [["percentual", "Percentual (%)"], ["valor_fixo", "Valor fixo (R$)"]]) +
        field("Valor", "value", coupon ? coupon.value : "", { type: "number", step: "0.01", min: "0.01", required: true }) +
      "</div>" +
      '<div class="form-grid">' +
        field("Pedido mínimo (centavos)", "min_order_cents", coupon ? coupon.min_order_cents : 0, { type: "number", min: 0, required: true }) +
        field("Máximo de usos (vazio = sem limite)", "max_uses", coupon && coupon.max_uses != null ? coupon.max_uses : "", { type: "number", min: 1 }) +
      "</div>" +
      '<div class="form-grid">' +
        field("Início da validade", "starts_at", coupon ? datetimeLocal(coupon.starts_at) : "", { type: "datetime-local" }) +
        field("Fim da validade", "expires_at", coupon ? datetimeLocal(coupon.expires_at) : "", { type: "datetime-local" }) +
      "</div>" +
      '<div class="field"><label style="display:flex;gap:8px;align-items:center;font-size:.86rem"><input type="checkbox" name="is_active" style="width:auto"' + (coupon ? (coupon.is_active ? " checked" : "") : " checked") + "> Cupom ativo</label></div>";
    promptForm(isNew ? "Novo cupom" : "Editar cupom", fields, isNew ? "Criar" : "Salvar", function (data) {
      const body = {
        code: String(data.code || "").trim(),
        type: data.type,
        value: parseFloat(data.value),
        min_order_cents: parseInt(data.min_order_cents || "0", 10),
        max_uses: data.max_uses ? parseInt(data.max_uses, 10) : null,
        starts_at: data.starts_at || null,
        expires_at: data.expires_at || null,
        is_active: Boolean(data.is_active),
      };
      const request = isNew
        ? api("/admin/coupons", { method: "POST", body })
        : api("/admin/coupons/" + coupon.id, { method: "PUT", body });
      request
        .then(function () { S.toast(isNew ? "Cupom criado." : "Cupom atualizado.", "success"); closeModal(); renderCoupons(); })
        .catch(function (error) {
          showError(error.message);
          (error.details || []).forEach(function (detail) { showError(detail.message); });
        });
    });
  }

  /* -------------------------------- slots --------------------------------- */

  async function renderSlots() {
    const today = new Date();
    const pad = function (n) { return String(n).padStart(2, "0"); };
    const from = today.getFullYear() + "-" + pad(today.getMonth() + 1) + "-" + pad(today.getDate());
    const end = new Date(today.getTime() + 6 * 86400000);
    const to = end.getFullYear() + "-" + pad(end.getMonth() + 1) + "-" + pad(end.getDate());
    content.innerHTML =
      '<div class="admin-section-head">' +
        "<div><h2>Horários de entrega</h2><p>Bloqueie ou libere horários para feriados e manutenções.</p></div>" +
      "</div>" +
      '<div class="admin-panel">' +
        '<div class="admin-filters">' +
          '<label>De<input id="slots-from" type="date" value="' + from + '"></label>' +
          '<label>Até<input id="slots-to" type="date" value="' + to + '"></label>' +
          '<label>Filtro<select id="slots-filter"><option value="">Todos</option><option value="available">Disponíveis</option><option value="blocked">Bloqueados</option><option value="reserved">Reservados</option></select></label>' +
          '<button class="btn small primary" type="button" id="slots-load">Carregar</button>' +
          '<button class="btn small danger" type="button" id="slots-block">Bloquear selecionados</button>' +
          '<button class="btn small ghost" type="button" id="slots-unblock">Liberar selecionados</button>' +
        "</div>" +
      "</div>" +
      '<div class="admin-panel">' +
        '<div class="slot-admin-list" id="slots-list"><p style="grid-column:1/-1;color:var(--gray-500);font-size:.86rem;margin:0">Selecione um período e clique em Carregar.</p></div>' +
      "</div>";
    S.qs("#slots-load").addEventListener("click", loadSlots);
    S.qs("#slots-block").addEventListener("click", function () { patchSlots(true); });
    S.qs("#slots-unblock").addEventListener("click", function () { patchSlots(false); });
    loadSlots();
  }

  function slotFilterParam() {
    const value = S.qs("#slots-filter").value;
    if (value === "available") return "only_available=true";
    if (value === "blocked") return "is_blocked=true";
    return "";
  }

  async function loadSlots() {
    const params = new URLSearchParams();
    params.set("date_from", S.qs("#slots-from").value);
    params.set("date_to", S.qs("#slots-to").value);
    if (slotFilterParam() === "only_available=true") params.set("only_available", "true");
    if (slotFilterParam() === "is_blocked=true") params.set("is_blocked", "true");
    const payload = await api("/admin/delivery-slots?" + params.toString());
    const slots = payload.data || [];
    const filter = S.qs("#slots-filter").value;
    const visible = slots.filter(function (slot) {
      if (filter === "reserved") return slot.is_reserved;
      return true;
    });
    const container = S.qs("#slots-list");
    container.innerHTML = visible.length
      ? visible.map(function (slot) {
          const cls = slot.is_blocked ? "blocked" : (slot.is_reserved ? "reserved" : "");
          const disabled = slot.is_reserved ? " disabled" : "";
          const status = slot.is_blocked
            ? "bloqueado" + (slot.blocked_reason ? " · " + slot.blocked_reason : "")
            : slot.is_reserved
              ? "pedido #" + slot.order_number
              : "livre";
          return '<label class="slot-admin ' + cls + '">' +
            '<input type="checkbox" data-slot="' + slot.id + '" data-blocked="' + (slot.is_blocked ? "1" : "0") + '"' + disabled + ">" +
            "<span><strong>" + S.formatDateBR(slot.date) + " · " + S.escapeHtml(slot.start_time) + "–" + S.escapeHtml(slot.end_time) + "</strong>" +
            "<span>" + S.escapeHtml(status) + "</span></span></label>";
        }).join("")
      : '<p style="grid-column:1/-1;color:var(--gray-500);font-size:.86rem;margin:0">Nenhum horário nesse período.</p>';
  }

  function selectedSlotIds(blocked) {
    return S.qsa("#slots-list input[data-slot]").filter(function (input) {
      return input.checked && input.getAttribute("data-blocked") === (blocked ? "0" : "1");
    }).map(function (input) { return input.getAttribute("data-slot"); });
  }

  function patchSlots(block) {
    const ids = selectedSlotIds(block);
    if (!ids.length) {
      showError(block ? "Selecione horários livres para bloquear." : "Selecione horários bloqueados para liberar.");
      return;
    }
    if (block) {
      openModal(
        "Bloquear horários",
        '<form class="admin-form" id="block-form">' +
          field("Motivo do bloqueio", "blocked_reason", "", { required: true, placeholder: "Feriado municipal" }) +
          "<p class='hint'>" + ids.length + " horário(s) serão bloqueados.</p></form>",
        '<button class="btn ghost" type="button" data-close>Cancelar</button>' +
          '<button class="btn danger" type="submit" form="block-form">Bloquear</button>'
      );
      S.qs("[data-close]").addEventListener("click", closeModal);
      S.qs("#block-form").addEventListener("submit", function (event) {
        event.preventDefault();
        const reason = S.qs("#f-blocked_reason").value.trim();
        if (!reason) { showError("Informe o motivo do bloqueio."); return; }
        closeModal();
        api("/admin/delivery-slots", { method: "PATCH", body: { slot_ids: ids, is_blocked: true, blocked_reason: reason } })
          .then(function () { S.toast("Horários bloqueados.", "success"); loadSlots(); })
          .catch(function (error) { showError(error.message); });
      });
      return;
    }
    confirmDialog("Liberar " + ids.length + " horário(s) bloqueado(s)?", function () {
      api("/admin/delivery-slots", { method: "PATCH", body: { slot_ids: ids, is_blocked: false } })
        .then(function () { S.toast("Horários liberados.", "success"); loadSlots(); })
        .catch(function (error) { showError(error.message); });
    });
  }

  /* ---------------------------- configurações ----------------------------- */

  async function renderSettings() {
    const settings = (await api("/admin/settings")).data;
    const hours = (await api("/admin/business-hours")).data;
    content.innerHTML =
      '<div class="admin-section-head">' +
        "<div><h2>Configurações da loja</h2><p>Taxa fixa, prazo, PIX e horário de funcionamento.</p></div>" +
        '<div class="admin-actions"><button class="btn small primary" type="button" id="settings-save">Salvar configurações</button></div>' +
      "</div>" +
      '<div class="admin-grid-2">' +
        '<div class="admin-panel"><h3>Dados gerais</h3><form class="admin-form" id="settings-form">' +
          '<div class="form-grid">' +
            field("Nome da loja", "store_name", settings.store_name, { required: true }) +
            field("Cidade", "city", settings.city, { required: true }) +
            field("UF", "state", settings.state, { required: true, maxlength: 2 }) +
            field("Código IBGE", "ibge_code", settings.ibge_code, { required: true, maxlength: 7 }) +
          "</div>" +
          '<div class="form-grid">' +
            field("Taxa de entrega (centavos)", "delivery_fee_cents", settings.delivery_fee_cents, { type: "number", min: 0, required: true }) +
            field("Prazo estimado (minutos)", "delivery_estimated_minutes", settings.delivery_estimated_minutes, { type: "number", min: 1, required: true }) +
            field("Expiração do pedido (minutos)", "order_expiration_minutes", settings.order_expiration_minutes, { type: "number", min: 1, required: true }) +
            field("Pedido mínimo (centavos)", "min_order_cents", settings.min_order_cents, { type: "number", min: 0, required: true }) +
            field("Antecedência mínima (horas)", "min_advance_hours", settings.min_advance_hours, { type: "number", min: 0, required: true }) +
            field("Agendamento máximo (dias)", "max_advance_days", settings.max_advance_days, { type: "number", min: 1, required: true }) +
          "</div>" +
        "</form></div>" +
        '<div class="admin-panel"><h3>PIX e contato</h3><form class="admin-form" id="pix-form">' +
          field("Chave PIX", "pix_key", settings.pix_key, { required: true }) +
          field("Titular da chave", "pix_holder_name", settings.pix_holder_name, { required: true }) +
          field("WhatsApp (com DDD)", "whatsapp", settings.whatsapp, { required: true }) +
          '<div class="alert warning"><strong>Dados de demonstração.</strong><span>Substitua a chave PIX, o titular e o WhatsApp antes de publicar a loja.</span></div>' +
        "</form></div>" +
      "</div>" +
      '<div class="admin-panel"><h3>Horário de funcionamento</h3>' +
        '<div class="alert info" style="margin-bottom:12px"><strong>Ao salvar, os horários futuros são regenerados.</strong><span>Slots já reservados por pedidos e bloqueios manuais são preservados.</span></div>' +
        '<div class="table-wrap"><table class="hours-table"><thead><tr>' +
          "<th>Dia</th><th>Abre?</th><th>Abertura</th><th>Fechamento</th>" +
        "</tr></thead><tbody id='hours-body'></tbody></table></div>" +
        '<div class="admin-actions" style="margin-top:12px"><button class="btn small primary" type="button" id="hours-save">Salvar horários</button></div>' +
      "</div>";

    S.qs("#hours-body").innerHTML = hours.map(function (day) {
      return "<tr>" +
        "<td><strong>" + S.escapeHtml(day.label) + "</strong></td>" +
        '<td><input type="checkbox" data-day="' + day.weekday + '"' + (day.is_open ? " checked" : "") + "></td>" +
        '<td><input type="time" data-open="' + day.weekday + '" value="' + S.escapeHtml(day.open_time || "09:00") + '"' + (day.is_open ? "" : " disabled") + "></td>" +
        '<td><input type="time" data-close="' + day.weekday + '" value="' + S.escapeHtml(day.close_time || "18:00") + '"' + (day.is_open ? "" : " disabled") + "></td>" +
      "</tr>";
    }).join("");

    S.qsa("#hours-body input[type=checkbox]").forEach(function (checkbox) {
      checkbox.addEventListener("change", function () {
        const day = checkbox.getAttribute("data-day");
        S.qs("#hours-body input[data-open='" + day + "']").disabled = !checkbox.checked;
        S.qs("#hours-body input[data-close='" + day + "']").disabled = !checkbox.checked;
      });
    });

    S.qs("#settings-save").addEventListener("click", function () {
      const read = function (form) {
        const data = {};
        S.qsa(form + " input").forEach(function (input) {
          data[input.name] = input.value;
        });
        return data;
      };
      const general = read("#settings-form");
      const pix = read("#pix-form");
      const body = {
        store_name: general.store_name,
        city: general.city,
        state: general.state,
        ibge_code: general.ibge_code,
        delivery_fee_cents: parseInt(general.delivery_fee_cents, 10),
        delivery_estimated_minutes: parseInt(general.delivery_estimated_minutes, 10),
        order_expiration_minutes: parseInt(general.order_expiration_minutes, 10),
        min_order_cents: parseInt(general.min_order_cents, 10),
        min_advance_hours: parseInt(general.min_advance_hours, 10),
        max_advance_days: parseInt(general.max_advance_days, 10),
        whatsapp: pix.whatsapp,
        pix_key: pix.pix_key,
        pix_holder_name: pix.pix_holder_name,
      };
      api("/admin/settings", { method: "PUT", body })
        .then(function () { S.toast("Configurações salvas.", "success"); renderSettings(); })
        .catch(function (error) {
          showError(error.message);
          (error.details || []).forEach(function (detail) { showError(detail.message); });
        });
    });

    S.qs("#hours-save").addEventListener("click", function () {
      const hoursPayload = hours.map(function (day) {
        const checkbox = S.qs("#hours-body input[data-day='" + day.weekday + "']");
        return {
          weekday: day.weekday,
          is_open: checkbox.checked,
          open_time: checkbox.checked ? S.qs("#hours-body input[data-open='" + day.weekday + "']").value : null,
          close_time: checkbox.checked ? S.qs("#hours-body input[data-close='" + day.weekday + "']").value : null,
        };
      });
      api("/admin/business-hours", { method: "PUT", body: { hours: hoursPayload } })
        .then(function () { S.toast("Horários salvos e slots regenerados.", "success"); renderSettings(); })
        .catch(function (error) {
          showError(error.message);
          (error.details || []).forEach(function (detail) { showError(detail.message); });
        });
    });
  }

  const RENDERERS = {
    dashboard: renderDashboard,
    orders: renderOrders,
    products: renderProducts,
    categories: renderCategories,
    coupons: renderCoupons,
    slots: renderSlots,
    settings: renderSettings,
  };

  boot();
})();
