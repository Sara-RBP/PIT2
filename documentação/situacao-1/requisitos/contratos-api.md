# Contratos da API — Sara Cupcakes

**Base URL:** `https://api.saracupcakes.example/api/v1` (exemplo; o endereço real será definido no deploy)  
**Formato:** JSON UTF-8  
**Moeda:** valores inteiros em centavos (`delivery_fee_cents`, `subtotal_cents`, `discount_cents`, `total_cents`).  
**Datas:** `YYYY-MM-DD`; horários `HH:MM`; timestamps ISO 8601 com fuso `America/Sao_Paulo`.  
**Autenticação administrativa:** cookie de sessão `HttpOnly` + `SameSite=Lax`, ou token Bearer em desenvolvimento.  
**Idioma:** mensagens e valores de domínio em português do Brasil.

---

## 1. Convenções

### 1.1 Sucesso

```json
{ "data": { } }
```

Listas usam:

```json
{
  "data": [],
  "meta": { "page": 1, "per_page": 20, "total": 0 }
}
```

### 1.2 Erro

```json
{
  "error": {
    "code": "ENDERECO_NAO_ATENDIDO",
    "message": "No momento realizamos entregas apenas em Araucária/PR.",
    "details": []
  }
}
```

`details` é uma lista de objetos `{ "field": "...", "message": "..." }` quando houver validação de formulário.

### 1.3 Códigos HTTP

| Código | Uso |
|---|---|
| 200 | Consulta/atualização com sucesso. |
| 201 | Recurso criado. |
| 204 | Remoção/atualização sem corpo. |
| 400 | Dados malformados ou inválidos. |
| 401 | Não autenticado. |
| 403 | Sem permissão. |
| 404 | Recurso não encontrado. |
| 409 | Conflito (estoque, slot, cupom, transição). |
| 422 | Regra de negócio não atendida. |
| 429 | Muitas requisições (rate limit). |
| 503 | Serviço externo/interno indisponível. |

---

## 2. Endpoints públicos

### 2.1 `GET /store/public`

Retorna a configuração pública da loja.

**Resposta 200**

```json
{
  "data": {
    "store_name": "Sara Cupcakes",
    "city": "Araucária",
    "state": "PR",
    "ibge_code": "4101804",
    "delivery_fee_cents": 800,
    "delivery_estimated_minutes": 60,
    "min_order_cents": 0,
    "order_expiration_minutes": 30,
    "min_advance_hours": 2,
    "max_advance_days": 30,
    "pix": {
      "key": "chave-pix-exemplo@exemplo.com",
      "holder": "Sara Ribeiro de Lima Mendes Pinto"
    },
    "whatsapp": "5541999999999",
    "business_hours": [
      { "weekday": 0, "label": "Domingo", "is_open": false, "open_time": null, "close_time": null },
      { "weekday": 1, "label": "Segunda-feira", "is_open": true, "open_time": "09:00", "close_time": "18:00" },
      { "weekday": 2, "label": "Terça-feira", "is_open": true, "open_time": "09:00", "close_time": "18:00" },
      { "weekday": 3, "label": "Quarta-feira", "is_open": true, "open_time": "09:00", "close_time": "18:00" },
      { "weekday": 4, "label": "Quinta-feira", "is_open": true, "open_time": "09:00", "close_time": "18:00" },
      { "weekday": 5, "label": "Sexta-feira", "is_open": true, "open_time": "09:00", "close_time": "18:00" },
      { "weekday": 6, "label": "Sábado", "is_open": true, "open_time": "09:00", "close_time": "18:00" }
    ]
  }
}
```

**Erros:** `503 SERVICO_INDISPONIVEL`.

---

### 2.2 `GET /products`

Lista todos os produtos ativos, inclusive esgotados.

**Query params**

| Parâmetro | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `q` | string | Não | Busca por nome (case-insensitive, tolerante a acentos). |
| `category` | string | Não | Slug da categoria. |
| `page` | int | Não | Página (default 1). |
| `per_page` | int | Não | Itens por página (default 20, máx. 100). |

**Resposta 200**

```json
{
  "data": [
    {
      "id": "11111111-1111-4111-8111-111111111101",
      "name": "Chocolate Belga",
      "slug": "chocolate-belga",
      "description": "Massa fofinha de chocolate com ganache de chocolate belga.",
      "ingredients": "Farinha de trigo, açúcar, ovos, leite, manteiga, cacau, chocolate belga.",
      "price_cents": 1000,
      "price_formatted": "R$ 10,00",
      "image_url": "/assets/img/produtos/chocolate-belga.webp",
      "available_quantity": 15,
      "disponivel": true,
      "esgotado": false,
      "is_active": true,
      "categories": [
        { "id": "22222222-2222-4222-8222-222222222201", "name": "Tradicional", "slug": "tradicional" }
      ]
    },
    {
      "id": "11111111-1111-4111-8111-111111111105",
      "name": "Sem Glúten de Limão",
      "slug": "sem-gluten-de-limao",
      "description": "Cupcake de limão sem glúten, com cobertura leve.",
      "ingredients": "Farinha de arroz, açúcar, ovos, limão, manteiga, fermento sem glúten.",
      "price_cents": 1100,
      "price_formatted": "R$ 11,00",
      "image_url": "/assets/img/produtos/sem-gluten-de-limao.webp",
      "available_quantity": 0,
      "disponivel": false,
      "esgotado": true,
      "is_active": true,
      "categories": [
        { "id": "22222222-2222-4222-8222-222222222204", "name": "Sem Glúten", "slug": "sem-gluten" }
      ]
    }
  ],
  "meta": { "page": 1, "per_page": 20, "total": 5 }
}
```

**Erros:** `400 DADOS_INVALIDOS`, `503 SERVICO_INDISPONIVEL`.

---

### 2.3 `GET /products/{slug}`

**Resposta 200**

```json
{
  "data": {
    "id": "11111111-1111-4111-8111-111111111105",
    "name": "Sem Glúten de Limão",
    "slug": "sem-gluten-de-limao",
    "description": "Cupcake de limão sem glúten, com cobertura leve.",
    "ingredients": "Farinha de arroz, açúcar, ovos, limão, manteiga, fermento sem glúten.",
    "price_cents": 1100,
    "price_formatted": "R$ 11,00",
    "image_url": "/assets/img/produtos/sem-gluten-de-limao.webp",
    "available_quantity": 0,
    "disponivel": false,
    "esgotado": true,
    "is_active": true,
    "categories": [
      { "id": "22222222-2222-4222-8222-222222222204", "name": "Sem Glúten", "slug": "sem-gluten" }
    ]
  }
}
```

**Erros:** `404 PRODUTO_NAO_ENCONTRADO`, `503 SERVICO_INDISPONIVEL`.

> Produto inativo não é retornado publicamente (`404`).

---

### 2.4 `GET /delivery/cep/{cep}`

**Parâmetro:** CEP com ou sem hífen. O backend normaliza para 8 dígitos.

**Resposta 200**

```json
{
  "data": {
    "cep": "83702000",
    "ibge_code": "4101804",
    "city": "Araucária",
    "state": "PR",
    "attended": true,
    "delivery_fee_cents": 800,
    "delivery_fee_formatted": "R$ 8,00",
    "delivery_estimated_minutes": 60
  }
}
```

**Erros**

| Código | HTTP | Quando |
|---|---|---|
| `CEP_INVALIDO` | 400 | Menos de 8 dígitos, letras ou formato inválido. |
| `CEP_NAO_ENCONTRADO` | 404 | ViaCEP retorna `erro: true`. |
| `ENDERECO_NAO_ATENDIDO` | 422 | IBGE diferente de `store_settings.ibge_code`. |
| `SERVICO_CEP_INDISPONIVEL` | 503 | Timeout/erro de rede/ViaCEP 5xx. |

**Exemplo de erro de área**

```json
{
  "error": {
    "code": "ENDERECO_NAO_ATENDIDO",
    "message": "No momento realizamos entregas apenas em Araucária/PR.",
    "details": [
      { "field": "cep", "message": "O CEP informado pertence a outro município." }
    ]
  }
}
```

> O backend não aceita `ibge`, `city` ou `uf` enviados pelo front-end. A validação é sempre refeita no preview e na criação do pedido.

---

### 2.5 `GET /delivery/slots`

**Query params**

| Parâmetro | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `date` | date | Não | Data desejada (`YYYY-MM-DD`). Default: hoje. |
| `days` | int | Não | Quantidade de dias (1–30). Default: 7. |

**Resposta 200**

```json
{
  "data": [
    {
      "date": "2026-12-01",
      "weekday": 2,
      "label": "Terça-feira, 01/12/2026",
      "slots": [
        { "start_time": "10:00", "end_time": "10:30", "available": true, "reason": null },
        { "start_time": "10:30", "end_time": "11:00", "available": false, "reason": "reservado" },
        { "start_time": "11:00", "end_time": "11:30", "available": false, "reason": "bloqueado" }
      ]
    }
  ],
  "meta": {
    "min_advance_hours": 2,
    "max_advance_days": 30,
    "slot_interval_minutes": 30
  }
}
```

**Regras:**

- Apenas dias com `business_hours.is_open = true`.
- O último slot começa 30 minutos antes do fechamento.
- Slots no passado, fora da antecedência mínima, bloqueados ou reservados retornam `available: false`.
- O motivo é `passado`, `antecedencia`, `reservado`, `bloqueado` ou `fechado`.
- O endpoint não expõe `order_id` nem dados do pedido.

---

### 2.6 `POST /checkout/preview`

Revalida tudo antes de criar o pedido. Não reserva nada.

**Request**

```json
{
  "cep": "83702-000",
  "customer": {
    "name": "Maria da Silva",
    "email": "maria@example.com",
    "phone": "41999999999"
  },
  "items": [
    { "product_id": "11111111-1111-4111-8111-111111111101", "quantity": 2 },
    { "product_id": "11111111-1111-4111-8111-111111111103", "quantity": 1 }
  ],
  "coupon_code": "BEMVINDO10",
  "delivery_date": "2026-12-01",
  "delivery_start_time": "10:00"
}
```

**Resposta 200**

```json
{
  "data": {
    "subtotal_cents": 3200,
    "discount_cents": 320,
    "delivery_fee_cents": 800,
    "total_cents": 3680,
    "delivery_estimated_minutes": 60,
    "delivery": {
      "cep": "83702000",
      "ibge_code": "4101804",
      "city": "Araucária",
      "state": "PR",
      "fee_cents": 800,
      "estimated_minutes": 60
    },
    "coupon": {
      "code": "BEMVINDO10",
      "type": "percentual",
      "value": 10,
      "discount_cents": 320
    },
    "slot": {
      "date": "2026-12-01",
      "start_time": "10:00",
      "end_time": "10:30"
    },
    "items": [
      {
        "product_id": "11111111-1111-4111-8111-111111111101",
        "name": "Chocolate Belga",
        "quantity": 2,
        "unit_price_cents": 1000,
        "line_total_cents": 2000,
        "available": true
      },
      {
        "product_id": "11111111-1111-4111-8111-111111111103",
        "name": "Red Velvet",
        "quantity": 1,
        "unit_price_cents": 1200,
        "line_total_cents": 1200,
        "available": true
      }
    ],
    "pix": {
      "key": "chave-pix-exemplo@exemplo.com",
      "holder": "Sara Ribeiro de Lima Mendes Pinto",
      "whatsapp": "5541999999999"
    },
    "warnings": []
  }
}
```

**Erros:** `CEP_INVALIDO`, `CEP_NAO_ENCONTRADO`, `ENDERECO_NAO_ATENDIDO`, `SERVICO_CEP_INDISPONIVEL`, `PRODUTO_INDISPONIVEL`, `ESTOQUE_INSUFICIENTE`, `CUPOM_INVALIDO`, `CUPOM_ESGOTADO`, `PEDIDO_MINIMO_NAO_ATINGIDO`, `SLOT_INDISPONIVEL`, `DADOS_INVALIDOS`.

> O preview não confia em preços, taxa, IBGE ou disponibilidade enviados pelo front-end; ele consulta o banco e o ViaCEP.

---

### 2.7 `POST /orders`

Cria o pedido, reserva estoque/slot/cupom e retorna as instruções PIX.

**Request:** mesmo corpo do preview, mais `payment_method: "pix"` (opcional; único valor aceito).

**Resposta 201**

```json
{
  "data": {
    "id": "55555555-5555-4555-8555-555555555501",
    "order_number": 1001,
    "status": "aguardando_pagamento",
    "status_label": "Aguardando pagamento",
    "payment_status": "pendente",
    "payment_status_label": "Pendente",
    "subtotal_cents": 3200,
    "discount_cents": 320,
    "delivery_fee_cents": 800,
    "total_cents": 3680,
    "total_formatted": "R$ 36,80",
    "expires_at": "2026-12-01T10:45:00-03:00",
    "delivery": {
      "cep": "83702000",
      "ibge_code": "4101804",
      "city": "Araucária",
      "state": "PR",
      "fee_cents": 800,
      "estimated_minutes": 60,
      "date": "2026-12-01",
      "start_time": "10:00",
      "end_time": "10:30"
    },
    "items": [
      { "name": "Chocolate Belga", "quantity": 2, "unit_price_cents": 1000, "line_total_cents": 2000 },
      { "name": "Red Velvet", "quantity": 1, "unit_price_cents": 1200, "line_total_cents": 1200 }
    ],
    "pix": {
      "key": "chave-pix-exemplo@exemplo.com",
      "holder": "Sara Ribeiro de Lima Mendes Pinto",
      "amount_cents": 3680,
      "amount_formatted": "R$ 36,80",
      "whatsapp": "5541999999999",
      "instructions": "Faça o PIX para a chave acima e envie o comprovante pelo WhatsApp. Seu pedido expira em 30 minutos."
    }
  }
}
```

**Erros:** todos os erros do preview, mais `PEDIDO_MINIMO_NAO_ATINGIDO`, `PRODUTO_INDISPONIVEL`, `ESTOQUE_INSUFICIENTE`, `SLOT_INDISPONIVEL`, `CUPOM_ESGOTADO`. Em caso de conflito, nada é reservado.

**Idempotência:** o front-end pode enviar `Idempotency-Key`; o backend deve evitar pedidos duplicados em reenvios. (Implementação prevista para a Situação 2.)

---

### 2.8 `POST /orders/lookup`

**Request**

```json
{ "order_number": 1001, "email": "maria@example.com" }
```

**Resposta 200**

```json
{
  "data": {
    "order_number": 1001,
    "status": "em_preparo",
    "status_label": "Em preparo",
    "payment_status": "aprovado",
    "payment_status_label": "Aprovado",
    "created_at": "2026-12-01T10:15:00-03:00",
    "delivery": {
      "date": "2026-12-01",
      "start_time": "10:00",
      "end_time": "10:30",
      "city": "Araucária",
      "state": "PR"
    },
    "total_cents": 3680,
    "total_formatted": "R$ 36,80",
    "items": [
      { "name": "Chocolate Belga", "quantity": 2 },
      { "name": "Red Velvet", "quantity": 1 }
    ],
    "history": [
      { "from_status": null, "to_status": "aguardando_pagamento", "to_status_label": "Aguardando pagamento", "created_at": "2026-12-01T10:15:00-03:00" },
      { "from_status": "aguardando_pagamento", "to_status": "pago", "to_status_label": "Pagamento confirmado", "created_at": "2026-12-01T10:25:00-03:00" },
      { "from_status": "pago", "to_status": "em_preparo", "to_status_label": "Em preparo", "created_at": "2026-12-01T10:30:00-03:00" }
    ]
  }
}
```

**Erros:** `PEDIDO_NAO_ENCONTRADO` (404) para número/e-mail que não coincidem; `DADOS_INVALIDOS` (400).

> A resposta não inclui endereço completo, telefone, e-mail nem chave PIX. A consulta é somente leitura.

---

## 3. Endpoints administrativos

### 3.1 `POST /admin/login`

**Request**

```json
{ "email": "admin@saracupcakes.com.br", "password": "********" }
```

**Resposta 200**

```json
{
  "data": {
    "user": { "id": "33333333-3333-4333-8333-333333333301", "name": "Administrador", "email": "admin@saracupcakes.com.br", "role": "administrador" }
  }
}
```

**Erros:** `CREDENCIAIS_INVALIDAS` (401), `DADOS_INVALIDOS` (400), `ACESSO_NEGADO` (403 se `is_active = false`).

**Rate limit:** 5 tentativas por minuto por IP/e-mail.

---

### 3.2 `POST /admin/logout`

Resposta `204`. Invalida a sessão.

---

### 3.3 `GET /admin/dashboard`

**Resposta 200**

```json
{
  "data": {
    "orders_today": 12,
    "orders_pending_payment": 3,
    "orders_in_progress": 4,
    "orders_delivered_today": 5,
    "products_sold_out": 1,
    "revenue_today_cents": 42800,
    "revenue_today_formatted": "R$ 428,00",
    "config_warning": "Configure os dados reais de PIX e WhatsApp antes de publicar.",
    "next_slots": [
      { "date": "2026-12-01", "start_time": "14:00", "end_time": "14:30", "available": true }
    ]
  }
}
```

---

### 3.4 `GET /admin/settings`

**Resposta 200**

```json
{
  "data": {
    "store_name": "Sara Cupcakes",
    "city": "Araucária",
    "state": "PR",
    "ibge_code": "4101804",
    "delivery_fee_cents": 800,
    "delivery_estimated_minutes": 60,
    "pix_key": "chave-pix-exemplo@exemplo.com",
    "pix_holder_name": "Sara Ribeiro de Lima Mendes Pinto",
    "whatsapp": "5541999999999",
    "order_expiration_minutes": 30,
    "min_advance_hours": 2,
    "max_advance_days": 30,
    "min_order_cents": 0,
    "slot_interval_minutes": 30,
    "updated_at": "2026-11-28T09:00:00-03:00"
  }
}
```

### 3.5 `PUT /admin/settings`

**Request**

```json
{
  "city": "Araucária",
  "state": "PR",
  "ibge_code": "4101804",
  "delivery_fee_cents": 800,
  "delivery_estimated_minutes": 60,
  "pix_key": "chave-pix-exemplo@exemplo.com",
  "pix_holder_name": "Sara Ribeiro de Lima Mendes Pinto",
  "whatsapp": "5541999999999",
  "order_expiration_minutes": 30,
  "min_advance_hours": 2,
  "max_advance_days": 30,
  "min_order_cents": 0
}
```

**Validações:**

- `ibge_code` com 7 dígitos.
- `state` com 2 letras maiúsculas.
- `delivery_fee_cents >= 0`.
- `delivery_estimated_minutes > 0`.
- `order_expiration_minutes > 0`.
- `min_advance_hours >= 0`.
- `max_advance_days > 0` e `max_advance_days * 24 > min_advance_hours`.
- `min_order_cents >= 0`.
- `whatsapp` com 10–15 dígitos.
- `pix_key` e `pix_holder_name` não vazios.

**Erros:** `CONFIGURACAO_INVALIDA` (422), `DADOS_INVALIDOS` (400).

---

### 3.6 `GET /admin/business-hours`

**Resposta 200**

```json
{
  "data": [
    { "weekday": 0, "label": "Domingo", "is_open": false, "open_time": null, "close_time": null },
    { "weekday": 1, "label": "Segunda-feira", "is_open": true, "open_time": "09:00", "close_time": "18:00" }
  ]
}
```

### 3.7 `PUT /admin/business-hours`

**Request**

```json
{
  "hours": [
    { "weekday": 0, "is_open": false, "open_time": null, "close_time": null },
    { "weekday": 1, "is_open": true, "open_time": "09:00", "close_time": "18:00" }
  ]
}
```

**Validações:**

- Exatamente 7 dias (0 a 6).
- Dia aberto exige `open_time` e `close_time`.
- `close_time > open_time`.
- Dia fechado exige horários nulos.
- A regeneração de slots futuros não reservados é disparada após salvar.

**Erros:** `CONFIGURACAO_INVALIDA` (422).

---

### 3.8 `GET /admin/products`

Lista produtos com estoque, reservas, disponibilidade e categorias.

**Query params:** `q`, `category`, `is_active`, `page`, `per_page`.

**Resposta 200**

```json
{
  "data": [
    {
      "id": "11111111-1111-4111-8111-111111111105",
      "name": "Sem Glúten de Limão",
      "slug": "sem-gluten-de-limao",
      "price_cents": 1100,
      "stock_quantity": 0,
      "reserved_quantity": 0,
      "available_quantity": 0,
      "is_active": true,
      "disponivel": false,
      "categories": [{ "id": "22222222-2222-4222-8222-222222222204", "name": "Sem Glúten" }]
    }
  ],
  "meta": { "page": 1, "per_page": 20, "total": 5 }
}
```

### 3.9 `POST /admin/products`

**Content-Type:** `multipart/form-data` (com imagem) ou `application/json` (sem imagem).

**Campos:**

| Campo | Tipo | Obrigatório |
|---|---|---|
| `name` | string | Sim |
| `slug` | string | Não (gerado do nome) |
| `description` | string | Sim |
| `ingredients` | string | Sim |
| `price_cents` | int > 0 | Sim |
| `stock_quantity` | int >= 0 | Sim |
| `is_active` | bool | Não (default true) |
| `category_ids` | UUID[] | Sim (ao menos 1) |
| `image` | file | Não |

**Resposta 201:** produto criado.

**Erros:** `DADOS_INVALIDOS`, `CONFIGURACAO_INVALIDA` (preço ≤ 0), `SERVICO_INDISPONIVEL` (upload).

### 3.10 `PUT /admin/products/{id}`

Mesmos campos, todos opcionais. A imagem pode ser substituída.

### 3.11 `DELETE /admin/products/{id}`

Desativa o produto (`is_active = false`) em vez de apagar fisicamente, preservando pedidos. Resposta `204`.

### 3.12 `PATCH /admin/products/{id}/stock`

**Request**

```json
{ "movement_type": "reposicao", "quantity": 10, "note": "Reposição do fornecedor" }
```

**Validações:**

- `movement_type` em `reposicao` ou `ajuste`.
- `quantity > 0`.
- Para `ajuste`, o campo `direction` (`entrada`/`saida`) é obrigatório.
- O saldo final não pode ser negativo.

**Resposta 200**

```json
{
  "data": {
    "product_id": "11111111-1111-4111-8111-111111111105",
    "stock_quantity": 10,
    "reserved_quantity": 0,
    "available_quantity": 10,
    "movement": { "type": "reposicao", "quantity": 10, "stock_after": 10 }
  }
}
```

**Erros:** `DADOS_INVALIDOS`, `ESTOQUE_INSUFICIENTE` (ajuste de saída maior que o saldo).

---

### 3.13 `GET /admin/orders`

**Query params:** `status`, `date_from`, `date_to`, `q` (número, nome ou e-mail), `page`, `per_page`.

**Resposta 200**

```json
{
  "data": [
    {
      "id": "55555555-5555-4555-8555-555555555501",
      "order_number": 1001,
      "customer_name": "Maria da Silva",
      "customer_email": "maria@example.com",
      "status": "aguardando_pagamento",
      "status_label": "Aguardando pagamento",
      "payment_status": "pendente",
      "payment_status_label": "Pendente",
      "total_cents": 3680,
      "total_formatted": "R$ 36,80",
      "delivery_date": "2026-12-01",
      "delivery_start_time": "10:00",
      "created_at": "2026-12-01T10:15:00-03:00",
      "expires_at": "2026-12-01T10:45:00-03:00"
    }
  ],
  "meta": { "page": 1, "per_page": 20, "total": 1 }
}
```

### 3.14 `GET /admin/orders/{id}`

Retorna o pedido completo, com cliente, endereço, snapshot de entrega, itens, pagamento, cupom, histórico e movimentos de estoque.

### 3.15 `PATCH /admin/orders/{id}/confirm-payment`

**Request**

```json
{ "note": "Comprovante recebido pelo WhatsApp em 01/12/2026." }
```

**Resposta 200**

```json
{
  "data": {
    "id": "55555555-5555-4555-8555-555555555501",
    "status": "pago",
    "status_label": "Pagamento confirmado",
    "payment_status": "aprovado",
    "payment_status_label": "Aprovado",
    "payment_confirmed_at": "2026-12-01T10:25:00-03:00"
  }
}
```

**Erros:** `TRANSICAO_INVALIDA` (409), `PEDIDO_EXPIRADO` (409), `PEDIDO_NAO_ENCONTRADO` (404).

### 3.16 `PATCH /admin/orders/{id}/status`

**Request**

```json
{ "status": "em_preparo", "note": "Pedido iniciado na cozinha." }
```

**Valores aceitos:** `em_preparo`, `pronto_para_entrega`, `saiu_para_entrega`, `entregue`.

**Validação:** apenas a próxima transição válida da máquina de estados.

**Erros:** `TRANSICAO_INVALIDA` (409), `DADOS_INVALIDOS` (400).

### 3.17 `PATCH /admin/orders/{id}/cancel`

**Request**

```json
{ "reason": "cancelado_pelo_admin", "note": "Cliente solicitou cancelamento." }
```

**Efeitos:**

- Status do pedido → `cancelado`.
- Pagamento → `cancelado` (se pendente) ou `reembolsado` (se aprovado).
- Libera reserva de estoque, slot e uso do cupom.
- Registra histórico e movimentos.

**Erros:** `TRANSICAO_INVALIDA` (409) se o pedido já saiu para entrega/entregue; `PEDIDO_NAO_ENCONTRADO` (404).

### 3.18 `GET /admin/coupons`

**Resposta 200**

```json
{
  "data": [
    {
      "id": "44444444-4444-4444-8444-444444444401",
      "code": "BEMVINDO10",
      "type": "percentual",
      "value": 10,
      "min_order_cents": 0,
      "max_uses": 100,
      "used_count": 0,
      "starts_at": "2026-11-28T00:00:00-03:00",
      "expires_at": "2027-02-26T23:59:59-03:00",
      "is_active": true
    }
  ]
}
```

### 3.19 `POST /admin/coupons`

**Request**

```json
{
  "code": "BEMVINDO10",
  "type": "percentual",
  "value": 10,
  "min_order_cents": 0,
  "max_uses": 100,
  "starts_at": "2026-11-28T00:00:00-03:00",
  "expires_at": "2027-02-26T23:59:59-03:00",
  "is_active": true
}
```

**Validações:**

- `code` único, maiúsculo, 3–40 caracteres (`A-Z`, `0-9`, `_`, `-`).
- `type` em `percentual` ou `valor_fixo`.
- `value > 0`; se percentual, `<= 100`.
- `min_order_cents >= 0`.
- `max_uses` nulo (ilimitado) ou > 0.
- `expires_at` nulo ou > `starts_at`.

### 3.20 `PUT /admin/coupons/{id}` e `DELETE /admin/coupons/{id}`

Atualização e desativação (soft delete via `is_active = false`).

### 3.21 `GET /admin/delivery-slots`

**Query params:** `date_from`, `date_to`, `is_blocked`, `only_available`.

**Resposta 200**

```json
{
  "data": [
    {
      "id": "66666666-6666-4666-8666-666666666601",
      "date": "2026-12-01",
      "start_time": "10:00",
      "end_time": "10:30",
      "capacity": 1,
      "is_blocked": false,
      "blocked_reason": null,
      "is_reserved": true,
      "order_number": 1001,
      "available": false
    }
  ],
  "meta": { "total": 540 }
}
```

### 3.22 `PATCH /admin/delivery-slots`

**Request**

```json
{
  "slot_ids": ["66666666-6666-4666-8666-666666666601"],
  "is_blocked": true,
  "blocked_reason": "Feriado municipal"
}
```

**Regras:**

- Não é possível bloquear slot com pedido ativo.
- Desbloquear limpa `blocked_reason`.
- A alteração é registrada em log.

**Erros:** `DADOS_INVALIDOS`, `SLOT_INDISPONIVEL` (slot reservado).

---

## 4. Segurança e privacidade

- Rotas administrativas exigem sessão válida e papel `administrador`.
- Senhas nunca são retornadas pela API.
- A consulta pública de status exige número + e-mail e retorna apenas dados do pedido correspondente.
- A API não retorna `password_hash`, chaves internas ou dados de outros clientes.
- Rate limit em login, consulta de CEP e criação de pedidos.
- Validação server-side de todos os campos; o front-end é apenas conveniência.
- CORS restrito ao domínio do front-end.
- Cookies `HttpOnly`, `Secure` em produção e `SameSite=Lax`.
- Logs sem PII desnecessária, sem senha e sem chave PIX completa.

---

## 5. Versionamento

- Prefixo `/api/v1`.
- Mudanças incompatíveis exigem `/api/v2`.
- Campos novos são aditivos; clientes devem ignorar campos desconhecidos.
- Valores de domínio em pt-BR são contrato público e não devem ser traduzidos na API.
