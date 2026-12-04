# Matriz de rastreabilidade — Sara Cupcakes

Esta matriz conecta as histórias do PIT 1 aos requisitos revisados, casos de uso, tabelas, endpoints, critérios de aceitação e evidências previstas. Ela deve ser atualizada na Situação 2 sempre que um teste ou evidência mudar.

**Legenda de prioridade:** M = Must, S = Should, C = Could, W = Won't (fora do MVP).

---

## 1. Histórias do PIT 1 → requisitos revisados

| História PIT 1 | Título | Status | Requisitos revisados | Casos de uso | Observação da revisão |
|---|---|---|---|---|---|
| 1 | Catálogo geral | Revisada | RF-02, RF-03, RF-30 | UC-01 | Estoque zero agora visível, com selo “Esgotado”. |
| 2 | Detalhes do produto | Revisada | RF-04, RF-30 | UC-03 | Botão desabilitado quando esgotado. |
| 3 | Filtro por categoria | Mantida | RF-03 | UC-02 | Filtros continuam encontrando esgotados. |
| 4 | Busca por nome | Mantida | RF-03 | UC-02 | Busca continua encontrando esgotados. |
| 5 | Lista de favoritos | Fora do MVP | — | — | Sem tabela/conta de cliente; backlog futuro. |
| 6 | Adicionar e alterar quantidade | Mantida | RF-05, RF-33 | UC-04 | Bloqueio de quantidade acima do disponível. |
| 7 | Caixa de presente | Fora do MVP | — | — | Complexidade adicional; backlog futuro. |
| 8 | Resumo e confirmação | Mantida | RF-05, RF-08 | UC-04, UC-08 | Checkout em página única. |
| 9 | Inserir endereço e calcular frete | Revisada | RF-01, RF-06, RF-08, RF-31 | UC-05, UC-08 | Cidade única, frete fixo, validação por IBGE. |
| 10 | Cupom de desconto | Mantida | RF-09, RF-33 | UC-07 | Tipos percentual e valor fixo; uso atômico. |
| 11 | Salvar endereço | Fora do MVP | — | — | Checkout de convidado; sem tabela de endereços. |
| 12 | Rastreio de status | Revisada | RF-11, RF-12, RF-30, RF-31 | UC-09 | Consulta por número + e-mail; status pt-BR. |
| 13 | Agendar entrega | Revisada | RF-07, RF-25, RF-27 | UC-06, UC-15, UC-17 | Slots de 30 min, 1 por slot, antecedência de 2h a 30 dias. |
| 14 | Adicionar produtos | Mantida | RF-17 | UC-11 | CRUD com upload de imagem. |
| 15 | Gerenciar estoque | Revisada | RF-18, RF-32, RF-33 | UC-12 | Movimentos de reserva, venda, liberação, reposição, ajuste e devolução. |

---

## 2. Requisitos funcionais → casos de uso → tabelas → endpoints

| Requisito | Caso de uso | Tabelas principais | Endpoints | Critérios |
|---|---|---|---|---|
| RF-01 | UC-01 | `store_settings`, `business_hours` | `GET /store/public` | CA-ENT-07, CA-ADM-01 |
| RF-02 | UC-01 | `products`, `product_categories`, `categories` | `GET /products` | CA-ESG-01 |
| RF-03 | UC-02 | `products`, `categories`, `product_categories` | `GET /products?q=&category=` | CA-ESG-01 |
| RF-04 | UC-03 | `products`, `categories` | `GET /products/{slug}` | CA-ESG-02 |
| RF-05 | UC-04 | `products` (consulta), localStorage | `carrinho.html` | CA-ESG-05, CA-CON-01 |
| RF-06 | UC-05 | `store_settings` | `GET /delivery/cep/{cep}` | CA-ENT-01 a CA-ENT-05 |
| RF-07 | UC-06 | `delivery_slots`, `business_hours`, `store_settings` | `GET /delivery/slots` | CA-ENT-05, CA-ADM-04, CA-CON-02 |
| RF-08 | UC-08 | `products`, `coupons`, `delivery_slots`, `store_settings` | `POST /checkout/preview` | CA-ENT-01, CA-ENT-06, CA-CON-01 a CA-CON-03 |
| RF-09 | UC-07 | `coupons` | `POST /checkout/preview` | CA-CON-03 |
| RF-10 | UC-08 | `orders`, `order_items`, `order_status_history`, `delivery_slots`, `inventory_movements`, `coupons` | `POST /orders` | CA-STA-01, CA-CON-01 a CA-CON-03 |
| RF-11 | UC-08 | `orders`, `order_items` | `pedido.html` | CA-STA-01, CA-STA-02 |
| RF-12 | UC-09 | `orders`, `order_items`, `order_status_history` | `POST /orders/lookup` | CA-STA-06 |
| RF-13 | — | — | `privacidade.html` | RNF-10 |
| RF-14 | — | — | `404.html` | RNF-15 |
| RF-15 | UC-10 | `admin_users` | `POST /admin/login`, `POST /admin/logout` | CA-ADM-03 |
| RF-16 | UC-18 | `orders`, `products`, `store_settings` | `GET /admin/dashboard` | CA-ADM-01 |
| RF-17 | UC-11 | `products`, `product_categories`, `categories` | `/admin/products` | CA-ESG-04 |
| RF-18 | UC-12 | `products`, `inventory_movements` | `PATCH /admin/products/{id}/stock` | CA-ESG-04, CA-ESG-05 |
| RF-19 | UC-13 | `orders` | `GET /admin/orders` | CA-STA-06 |
| RF-20 | UC-13 | `orders`, `order_items`, `order_status_history`, `inventory_movements` | `GET /admin/orders/{id}` | CA-STA-02 |
| RF-21 | UC-13 | `orders`, `order_items`, `inventory_movements`, `order_status_history` | `PATCH /admin/orders/{id}/confirm-payment` | CA-STA-02, CA-CON-01 |
| RF-22 | UC-13 | `orders`, `order_status_history` | `PATCH /admin/orders/{id}/status` | CA-STA-03, CA-STA-04 |
| RF-23 | UC-13 | `orders`, `order_items`, `inventory_movements`, `delivery_slots`, `coupons`, `order_status_history` | `PATCH /admin/orders/{id}/cancel` | CA-STA-05 |
| RF-24 | UC-14 | `coupons` | `/admin/coupons` | CA-CON-03 |
| RF-25 | UC-15 | `delivery_slots`, `orders` | `GET/PATCH /admin/delivery-slots` | CA-ADM-04, CA-CON-02 |
| RF-26 | UC-16 | `store_settings` | `GET/PUT /admin/settings` | CA-ADM-01, CA-ADM-02 |
| RF-27 | UC-17 | `business_hours`, `delivery_slots` | `GET/PUT /admin/business-hours` | CA-ADM-02, CA-ADM-04 |
| RF-28 | UC-18 | `store_settings` | `painel.html` | CA-ADM-01 |
| RF-29 | UC-10 a UC-18 | `admin_users` | Middleware de auth | CA-ADM-03 |
| RF-30 | Transversal | Todos os domínios | Todos | CA-STA-01 a CA-STA-06 |
| RF-31 | UC-13, UC-09 | `order_status_history` | Admin e lookup | CA-STA-02 a CA-STA-05 |
| RF-32 | UC-12, UC-13 | `inventory_movements` | Stock, confirm-payment, cancel | CA-ESG-05, CA-STA-02, CA-STA-05 |
| RF-33 | UC-08, UC-13 | `products`, `delivery_slots`, `coupons` | Preview, orders, admin | CA-CON-01 a CA-CON-03 |
| RF-34 | UC-19 | `orders`, `order_items`, `inventory_movements`, `delivery_slots`, `coupons` | Job interno | CA-STA-05 |
| RF-35 | — | Todas as tabelas de catálogo/config | `seed.sql` | CA-ESG-01 |
| RF-36 | UC-01, UC-03 | `products.image_url` | Front-end | RNF-04 |
| RF-37 | UC-01 | `store_settings` | `GET /store/public` | CA-ENT-07 |

---

## 3. Requisitos não funcionais → verificação

| RNF | Como verificar | Evidência prevista |
|---|---|---|
| RNF-01 | Inspeção do front-end; ausência de framework/build. | `S2-CODE-01-frontend-sem-build.txt` |
| RNF-02 | Teste responsivo em 320/768/1440 px. | `S2-E2E-07-responsivo.png` |
| RNF-03 | axe na home, produto, carrinho, checkout e status. | `S2-A11Y-01-axe.json` |
| RNF-04 | Lighthouse na home e no checkout. | `S2-PERF-01-lighthouse-home.png`, `S2-PERF-02-lighthouse-checkout.png` |
| RNF-05 | Revisão de código e testes de autorização. | `S2-SEC-CODE-REVIEW.md` (sem scans) |
| RNF-06 | Teste com ViaCEP indisponível (mock). | `S2-API-05-viacep-indisponivel.json` |
| RNF-07 | Testes de concorrência (último item, slot, cupom). | `S2-CONC-01-ultimo-item.txt`, `S2-CONC-02-slot.txt`, `S2-CONC-03-cupom.txt` |
| RNF-08 | Revisão da estrutura MVC e dos contratos. | `S2-CODE-02-estrutura.txt` |
| RNF-09 | Teste manual nos navegadores. | `S2-E2E-08-navegadores.md` |
| RNF-10 | Revisão da política de privacidade e dos dados coletados. | `S2-PRIV-01-politica.pdf` |
| RNF-11 | Inspeção dos logs. | `S2-OBS-01-logs.txt` |
| RNF-12 | Execução da suíte de testes. | `S2-TEST-01-pytest.txt`, `S2-TEST-02-playwright.txt` |
| RNF-13 | Deploy e checklist. | `S2-DEPLOY-01-checklist.md` |
| RNF-14 | Revisão textual e testes de formatação. | `S2-E2E-09-formatacao.png` |
| RNF-15 | Lighthouse SEO e inspeção de meta tags. | `S2-PERF-03-seo.png` |

---

## 4. Entidades → requisitos

| Tabela | Requisitos que a utilizam |
|---|---|
| `categories` | RF-02, RF-03, RF-04, RF-17 |
| `products` | RF-02 a RF-05, RF-08, RF-10, RF-17, RF-18, RF-21, RF-30, RF-33, RF-36 |
| `product_categories` | RF-02, RF-03, RF-04, RF-17 |
| `coupons` | RF-08, RF-09, RF-10, RF-23, RF-24, RF-33 |
| `business_hours` | RF-01, RF-07, RF-27 |
| `store_settings` | RF-01, RF-06, RF-07, RF-08, RF-16, RF-26, RF-28, RF-34, RF-37 |
| `delivery_slots` | RF-07, RF-08, RF-10, RF-23, RF-25, RF-27, RF-33, RF-34 |
| `orders` | RF-10, RF-11, RF-12, RF-16, RF-19 a RF-23, RF-30, RF-31, RF-34 |
| `order_items` | RF-10, RF-11, RF-12, RF-20, RF-21, RF-23, RF-30, RF-34 |
| `order_status_history` | RF-10, RF-20, RF-22, RF-23, RF-30, RF-31, RF-34 |
| `inventory_movements` | RF-18, RF-20, RF-21, RF-23, RF-32, RF-34 |
| `admin_users` | RF-15, RF-16, RF-17, RF-18, RF-24, RF-25, RF-26, RF-27, RF-29 |

---

## 5. Testes obrigatórios → evidências

| Grupo | Teste | Critério | Evidência |
|---|---|---|---|
| Entrega/IBGE | CEP 83702-000 aceito | CA-ENT-01 | `S2-API-01-cep-araucaria.json` |
| Entrega/IBGE | CEP de outra cidade | CA-ENT-02 | `S2-E2E-04-cep-fora-de-area.png`, `S2-API-02-cep-fora.json` |
| Entrega/IBGE | CEP inválido | CA-ENT-03 | `S2-API-03-cep-invalido.json` |
| Entrega/IBGE | ViaCEP indisponível | CA-ENT-04 | `S2-API-05-viacep-indisponivel.json` |
| Entrega/IBGE | Admin muda cidade/IBGE; snapshot preservado | CA-ENT-05 | `S2-ADMIN-03-snapshot-pedido.png` |
| Entrega/IBGE | Taxa e prazo aplicados | CA-ENT-06 | `S2-API-06-preview.json` |
| Entrega/IBGE | `store/public` reflete admin | CA-ENT-07 | `S2-API-04-store-public.json` |
| Estoque zero | Vitrine com `disponivel: false` | CA-ESG-01 | `S2-E2E-03-produto-esgotado.png` |
| Estoque zero | Detalhe “Esgotado” | CA-ESG-02 | `S2-E2E-03-produto-esgotado.png` |
| Estoque zero | Compra bloqueada | CA-ESG-03 | `S2-API-07-produto-indisponivel.json` |
| Estoque zero | Reposição | CA-ESG-04 | `S2-ADMIN-04-reposicao-estoque.png` |
| Estoque zero | Reserva reduz disponível | CA-ESG-05 | `S2-API-08-reserva-estoque.json` |
| Status pt-BR | Pedido nasce `aguardando_pagamento` | CA-STA-01 | `S2-API-09-pedido-criado.json` |
| Status pt-BR | Confirma PIX → `pago`/`aprovado` | CA-STA-02 | `S2-ADMIN-05-confirma-pix.png` |
| Status pt-BR | Transições válidas/inválidas | CA-STA-03/04 | `S2-API-10-transicoes.json` |
| Status pt-BR | Expiração | CA-STA-05 | `S2-API-11-expiracao.json` |
| Status pt-BR | Consulta em pt-BR | CA-STA-06 | `S2-API-12-lookup.json` |
| Admin | Atualização de configurações | CA-ADM-01 | `S2-ADMIN-02-configuracoes-entrega.png` |
| Admin | Validações | CA-ADM-02 | `S2-ADMIN-06-validacoes.png` |
| Admin | Autorização | CA-ADM-03 | `S2-API-13-autorizacao.json` |
| Admin | Horários e slots | CA-ADM-04 | `S2-ADMIN-07-horarios-slots.png` |
| Concorrência | Último item | CA-CON-01 | `S2-CONC-01-ultimo-item.txt` |
| Concorrência | Mesmo slot | CA-CON-02 | `S2-CONC-02-slot.txt` |
| Concorrência | Limite de cupom | CA-CON-03 | `S2-CONC-03-cupom.txt` |
| Fluxo | Jornada E2E | CA-E2E-01 | `S2-E2E-01-jornada-completa.mp4` |
| Fluxo | PIX/WhatsApp | RF-10, RF-11 | `S2-E2E-06-pix-whatsapp.png` |
| Acessibilidade | axe | CA-ACE-01 | `S2-A11Y-01-axe.json` |
| Performance | Lighthouse | CA-PER-01 | `S2-PERF-01-lighthouse-home.png` |

---

## 6. Evidências da Situação 1

| ID | Arquivo | Conteúdo |
|---|---|---|
| `S1-DB-01` | `evidencias/S1-DB-01-tabelas.txt` | Lista das 12 tabelas e contagem. |
| `S1-DB-02` | `evidencias/S1-DB-02-constraints.txt` | PKs, FKs, unique e checks. |
| `S1-DB-03` | `evidencias/S1-DB-03-seed.txt` | Contagens do seed e produto esgotado. |
| `S1-DB-04` | `evidencias/S1-DB-04-slots.txt` | Slots gerados, capacidade e último slot. |
| `S1-DB-05` | `evidencias/S1-DB-05-dicionario.pdf` | Dicionário de dados com 12 tabelas. |
| `S1-DB-06` | `evidencias/S1-DB-06-validacao.txt` | Saída das consultas de verificação. |
| `S1-UML-01` | `evidencias/S1-UML-01-indice.md` | Índice dos diagramas exportados. |
| `S1-REQ-01` | `evidencias/S1-REQ-01-requisitos.pdf` | Requisitos revisados em PDF (opcional). |

---

## 7. Cobertura de critérios por requisito

| Requisito | Critérios associados | Coberto na Situação 1? | Coberto na Situação 2? |
|---|---|---|---|
| RF-01 | CA-ENT-07, CA-ADM-01 | Sim (contrato) | Sim |
| RF-02 | CA-ESG-01 | Sim (regra) | Sim |
| RF-03 | CA-ESG-01 | Sim (regra) | Sim |
| RF-04 | CA-ESG-02 | Sim (regra) | Sim |
| RF-05 | CA-ESG-05, CA-CON-01 | Sim (regra) | Sim |
| RF-06 | CA-ENT-01 a CA-ENT-05 | Sim (contrato) | Sim |
| RF-07 | CA-ADM-04, CA-CON-02 | Sim (regra) | Sim |
| RF-08 | CA-ENT-06, CA-CON-01 a 03 | Sim (contrato) | Sim |
| RF-09 | CA-CON-03 | Sim (regra) | Sim |
| RF-10 | CA-STA-01, CA-CON-01 a 03 | Sim (regra) | Sim |
| RF-11 | CA-STA-01, CA-STA-02 | Sim (regra) | Sim |
| RF-12 | CA-STA-06 | Sim (contrato) | Sim |
| RF-13 | RNF-10 | Sim (escopo) | Sim |
| RF-14 | RNF-15 | Sim (escopo) | Sim |
| RF-15 | CA-ADM-03 | Sim (regra) | Sim |
| RF-16 | CA-ADM-01 | Sim (contrato) | Sim |
| RF-17 | CA-ESG-04 | Sim (regra) | Sim |
| RF-18 | CA-ESG-04, CA-ESG-05 | Sim (regra) | Sim |
| RF-19 | CA-STA-06 | Sim (contrato) | Sim |
| RF-20 | CA-STA-02 | Sim (contrato) | Sim |
| RF-21 | CA-STA-02, CA-CON-01 | Sim (regra) | Sim |
| RF-22 | CA-STA-03, CA-STA-04 | Sim (regra) | Sim |
| RF-23 | CA-STA-05 | Sim (regra) | Sim |
| RF-24 | CA-CON-03 | Sim (regra) | Sim |
| RF-25 | CA-ADM-04, CA-CON-02 | Sim (regra) | Sim |
| RF-26 | CA-ADM-01, CA-ADM-02 | Sim (contrato) | Sim |
| RF-27 | CA-ADM-02, CA-ADM-04 | Sim (contrato) | Sim |
| RF-28 | CA-ADM-01 | Sim (regra) | Sim |
| RF-29 | CA-ADM-03 | Sim (regra) | Sim |
| RF-30 | CA-STA-01 a 06 | Sim (domínio) | Sim |
| RF-31 | CA-STA-02 a 05 | Sim (tabela) | Sim |
| RF-32 | CA-ESG-05, CA-STA-02, CA-STA-05 | Sim (tabela) | Sim |
| RF-33 | CA-CON-01 a 03 | Sim (índices/constraints) | Sim |
| RF-34 | CA-STA-05 | Sim (regra) | Sim |
| RF-35 | CA-ESG-01 | Sim (seed) | Sim |
| RF-36 | RNF-04 | Sim (requisito) | Sim |
| RF-37 | CA-ENT-07 | Sim (contrato) | Sim |
