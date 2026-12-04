-- =============================================================================
-- Sara Cupcakes — Situação 1
-- Projeto físico do banco de dados — PostgreSQL 17 (Supabase)
-- 12 tabelas, valores de domínio em português do Brasil
-- =============================================================================
-- Execute em um banco vazio:
--   psql "$DATABASE_URL" -f situacao-1/banco/schema.sql
--   psql "$DATABASE_URL" -f situacao-1/banco/seed.sql
--
-- Observações:
--   * Nomes de tabelas e colunas em inglês; valores de status em pt-BR.
--   * Valores monetários em centavos (integer).
--   * RLS habilitado em todas as tabelas. O acesso é feito pelo backend Flask
--     com a chave de serviço (service_role), que ignora RLS. As políticas
--     públicas não são necessárias porque o front-end consome a API Flask.
--   * A tabela delivery_zones foi removida; a configuração de entrega vive em
--     store_settings e o snapshot da entrega vive em orders.
-- =============================================================================

begin;

-- -----------------------------------------------------------------------------
-- Função utilitária: atualiza updated_at
-- -----------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

comment on function public.set_updated_at() is
  'Atualiza automaticamente a coluna updated_at antes de cada UPDATE.';

-- =============================================================================
-- 1. categories
-- =============================================================================
create table public.categories (
  id          uuid primary key default gen_random_uuid(),
  name        varchar(80) not null,
  slug        varchar(80) not null,
  description text,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),

  constraint categories_name_key unique (name),
  constraint categories_slug_key unique (slug),
  constraint categories_slug_format check (slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
  constraint categories_name_not_blank check (btrim(name) <> '')
);

comment on table public.categories is
  'Categorias do catálogo. Exemplos: Tradicional, Premium, Vegano, Sem Glúten.';
comment on column public.categories.id is
  'Identificador único da categoria (UUID).';
comment on column public.categories.name is
  'Nome exibido na vitrine e no admin. Único.';
comment on column public.categories.slug is
  'Identificador amigável para URL. Único, minúsculo, com hífens.';
comment on column public.categories.description is
  'Descrição opcional da categoria.';
comment on column public.categories.created_at is
  'Data e hora de criação do registro.';
comment on column public.categories.updated_at is
  'Data e hora da última atualização do registro.';

-- =============================================================================
-- 2. products
-- =============================================================================
create table public.products (
  id                 uuid primary key default gen_random_uuid(),
  name               varchar(120) not null,
  slug               varchar(140) not null,
  description        text not null,
  ingredients        text not null,
  price_cents        integer not null,
  stock_quantity     integer not null default 0,
  reserved_quantity  integer not null default 0,
  available_quantity integer generated always as (stock_quantity - reserved_quantity) stored,
  image_url          text,
  is_active          boolean not null default true,
  created_at         timestamptz not null default now(),
  updated_at         timestamptz not null default now(),

  constraint products_slug_key unique (slug),
  constraint products_slug_format check (slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
  constraint products_price_positive check (price_cents > 0),
  constraint products_stock_nonnegative check (stock_quantity >= 0),
  constraint products_reserved_nonnegative check (reserved_quantity >= 0),
  constraint products_reserved_lte_stock check (reserved_quantity <= stock_quantity),
  constraint products_name_not_blank check (btrim(name) <> ''),
  constraint products_description_not_blank check (btrim(description) <> ''),
  constraint products_ingredients_not_blank check (btrim(ingredients) <> '')
);

comment on table public.products is
  'Produtos do catálogo. Produtos ativos aparecem na vitrine mesmo com estoque disponível zero.';
comment on column public.products.id is
  'Identificador único do produto (UUID).';
comment on column public.products.name is
  'Nome do produto exibido na vitrine.';
comment on column public.products.slug is
  'Identificador amigável para URL. Único, minúsculo, com hífens.';
comment on column public.products.description is
  'Descrição comercial do produto.';
comment on column public.products.ingredients is
  'Lista de ingredientes do produto.';
comment on column public.products.price_cents is
  'Preço unitário em centavos. Deve ser maior que zero.';
comment on column public.products.stock_quantity is
  'Quantidade física em estoque. Nunca negativa.';
comment on column public.products.reserved_quantity is
  'Quantidade reservada por pedidos aguardando pagamento. Nunca maior que stock_quantity.';
comment on column public.products.available_quantity is
  'Coluna gerada: stock_quantity - reserved_quantity. Base para disponivel na API.';
comment on column public.products.image_url is
  'Caminho ou URL da imagem WebP 800x800. Pode ser nulo; o front-end usa fallback CSS.';
comment on column public.products.is_active is
  'Controla a presença na vitrine. false oculta o produto, mas preserva pedidos antigos.';
comment on column public.products.created_at is
  'Data e hora de criação do registro.';
comment on column public.products.updated_at is
  'Data e hora da última atualização do registro.';

-- =============================================================================
-- 3. product_categories
-- =============================================================================
create table public.product_categories (
  product_id  uuid not null references public.products(id) on delete cascade,
  category_id uuid not null references public.categories(id) on delete restrict,
  created_at  timestamptz not null default now(),

  primary key (product_id, category_id)
);

comment on table public.product_categories is
  'Associação N:N entre produtos e categorias. Um produto pode ter várias categorias.';
comment on column public.product_categories.product_id is
  'Produto associado. FK para products.id.';
comment on column public.product_categories.category_id is
  'Categoria associada. FK para categories.id.';
comment on column public.product_categories.created_at is
  'Data e hora de criação da associação.';

-- =============================================================================
-- 4. coupons
-- =============================================================================
create table public.coupons (
  id              uuid primary key default gen_random_uuid(),
  code            varchar(40) not null,
  type            varchar(20) not null,
  value           numeric(10,2) not null,
  min_order_cents integer not null default 0,
  max_uses        integer,
  used_count      integer not null default 0,
  starts_at       timestamptz not null default now(),
  expires_at      timestamptz,
  is_active       boolean not null default true,
  created_at      timestamptz not null default now(),
  updated_at      timestamptz not null default now(),

  constraint coupons_code_key unique (code),
  constraint coupons_code_format check (code ~ '^[A-Z0-9_-]{3,40}$'),
  constraint coupons_type_check check (type in ('percentual', 'valor_fixo')),
  constraint coupons_value_positive check (value > 0),
  constraint coupons_percent_range check (type <> 'percentual' or value <= 100),
  constraint coupons_min_order_nonnegative check (min_order_cents >= 0),
  constraint coupons_max_uses_positive check (max_uses is null or max_uses > 0),
  constraint coupons_used_count_nonnegative check (used_count >= 0),
  constraint coupons_used_lte_max check (max_uses is null or used_count <= max_uses),
  constraint coupons_dates check (expires_at is null or expires_at > starts_at)
);

comment on table public.coupons is
  'Cupons de desconto percentual ou de valor fixo, com vigência e limite de usos.';
comment on column public.coupons.id is
  'Identificador único do cupom (UUID).';
comment on column public.coupons.code is
  'Código do cupom em maiúsculas, único. Exemplo: BEMVINDO10.';
comment on column public.coupons.type is
  'Tipo do desconto: percentual ou valor_fixo.';
comment on column public.coupons.value is
  'Valor do desconto. Se percentual, representa a porcentagem (0 a 100). Se valor_fixo, representa reais.';
comment on column public.coupons.min_order_cents is
  'Subtotal mínimo em centavos para o cupom ser válido. Zero significa sem mínimo.';
comment on column public.coupons.max_uses is
  'Limite total de usos. Nulo significa ilimitado.';
comment on column public.coupons.used_count is
  'Quantidade de usos já reservados/consumidos.';
comment on column public.coupons.starts_at is
  'Início da vigência do cupom.';
comment on column public.coupons.expires_at is
  'Fim da vigência do cupom. Nulo significa sem expiração.';
comment on column public.coupons.is_active is
  'Cupom ativo para uso. false impede novas utilizações.';
comment on column public.coupons.created_at is
  'Data e hora de criação do registro.';
comment on column public.coupons.updated_at is
  'Data e hora da última atualização do registro.';

-- =============================================================================
-- 5. business_hours
-- =============================================================================
create table public.business_hours (
  id         uuid primary key default gen_random_uuid(),
  weekday    smallint not null,
  is_open    boolean not null default false,
  open_time  time,
  close_time time,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),

  constraint business_hours_weekday_key unique (weekday),
  constraint business_hours_weekday_range check (weekday between 0 and 6),
  constraint business_hours_times_consistent check (
    (is_open = false and open_time is null and close_time is null)
    or
    (is_open = true and open_time is not null and close_time is not null and close_time > open_time)
  ),
  constraint business_hours_times_aligned check (
    open_time is null
    or (
      extract(minute from open_time) in (0, 30)
      and extract(second from open_time) = 0
      and extract(minute from close_time) in (0, 30)
      and extract(second from close_time) = 0
    )
  )
);

comment on table public.business_hours is
  'Horário de funcionamento por dia da semana. Domingo fechado por padrão; segunda a sábado 09:00-18:00.';
comment on column public.business_hours.id is
  'Identificador único do registro (UUID).';
comment on column public.business_hours.weekday is
  'Dia da semana no padrão PostgreSQL: 0 = domingo, 1 = segunda, ..., 6 = sábado. Único.';
comment on column public.business_hours.is_open is
  'Indica se a loja abre nesse dia.';
comment on column public.business_hours.open_time is
  'Horário de abertura. Obrigatório quando is_open = true; múltiplo de 30 minutos.';
comment on column public.business_hours.close_time is
  'Horário de fechamento. Obrigatório quando is_open = true; múltiplo de 30 minutos e maior que open_time.';
comment on column public.business_hours.created_at is
  'Data e hora de criação do registro.';
comment on column public.business_hours.updated_at is
  'Data e hora da última atualização do registro.';

-- =============================================================================
-- 6. store_settings
-- =============================================================================
create table public.store_settings (
  id                         smallint primary key default 1,
  store_name                 varchar(120) not null default 'Sara Cupcakes',
  city                       varchar(100) not null,
  state                      char(2) not null,
  ibge_code                  char(7) not null,
  delivery_fee_cents         integer not null default 800,
  delivery_estimated_minutes integer not null default 60,
  pix_key                    varchar(140) not null,
  pix_holder_name            varchar(140) not null,
  whatsapp                   varchar(20) not null,
  order_expiration_minutes   integer not null default 30,
  min_advance_hours          integer not null default 2,
  max_advance_days           integer not null default 30,
  min_order_cents            integer not null default 0,
  slot_interval_minutes      integer not null default 30,
  time_zone                  varchar(40) not null default 'America/Sao_Paulo',
  updated_at                 timestamptz not null default now(),

  constraint store_settings_singleton check (id = 1),
  constraint store_settings_state_format check (state ~ '^[A-Z]{2}$'),
  constraint store_settings_ibge_format check (ibge_code ~ '^[0-9]{7}$'),
  constraint store_settings_fee_nonnegative check (delivery_fee_cents >= 0),
  constraint store_settings_eta_positive check (delivery_estimated_minutes > 0),
  constraint store_settings_expiration_positive check (order_expiration_minutes > 0),
  constraint store_settings_min_advance_nonnegative check (min_advance_hours >= 0),
  constraint store_settings_max_advance_positive check (max_advance_days > 0),
  constraint store_settings_advance_window check (max_advance_days * 24 > min_advance_hours),
  constraint store_settings_min_order_nonnegative check (min_order_cents >= 0),
  constraint store_settings_slot_interval check (slot_interval_minutes = 30),
  constraint store_settings_pix_key_not_blank check (btrim(pix_key) <> ''),
  constraint store_settings_pix_holder_not_blank check (btrim(pix_holder_name) <> ''),
  constraint store_settings_whatsapp_format check (whatsapp ~ '^[0-9]{10,15}$')
);

comment on table public.store_settings is
  'Configuração singleton da loja e da entrega. Uma única linha (id = 1). Substitui delivery_zones.';
comment on column public.store_settings.id is
  'Chave singleton. Sempre 1.';
comment on column public.store_settings.store_name is
  'Nome da loja exibido na interface.';
comment on column public.store_settings.city is
  'Cidade atendida. Valor inicial: Araucária.';
comment on column public.store_settings.state is
  'UF atendida com 2 letras maiúsculas. Valor inicial: PR.';
comment on column public.store_settings.ibge_code is
  'Código IBGE de 7 dígitos do município atendido. Araucária/PR = 4101804.';
comment on column public.store_settings.delivery_fee_cents is
  'Taxa de entrega fixa em centavos. Valor inicial: 800 (R$ 8,00).';
comment on column public.store_settings.delivery_estimated_minutes is
  'Prazo estimado de entrega em minutos. Valor inicial: 60.';
comment on column public.store_settings.pix_key is
  'Chave PIX exibida no checkout. Placeholder inicial: chave-pix-exemplo@exemplo.com.';
comment on column public.store_settings.pix_holder_name is
  'Nome do titular da chave PIX. Valor inicial: Sara Ribeiro de Lima Mendes Pinto.';
comment on column public.store_settings.whatsapp is
  'WhatsApp de contato, somente dígitos, com DDI e DDD. Placeholder inicial: 5541999999999.';
comment on column public.store_settings.order_expiration_minutes is
  'Minutos até o pedido aguardando pagamento expirar. Valor inicial: 30.';
comment on column public.store_settings.min_advance_hours is
  'Antecedência mínima em horas para agendamento. Valor inicial: 2.';
comment on column public.store_settings.max_advance_days is
  'Antecedência máxima em dias para agendamento. Valor inicial: 30.';
comment on column public.store_settings.min_order_cents is
  'Pedido mínimo em centavos para entrega. Zero significa não se aplica.';
comment on column public.store_settings.slot_interval_minutes is
  'Intervalo entre slots de entrega em minutos. Fixo em 30 no MVP.';
comment on column public.store_settings.time_zone is
  'Fuso horário da operação. Valor inicial: America/Sao_Paulo.';
comment on column public.store_settings.updated_at is
  'Data e hora da última atualização das configurações.';

-- =============================================================================
-- 7. admin_users
-- =============================================================================
create table public.admin_users (
  id            uuid primary key default gen_random_uuid(),
  name          varchar(120) not null,
  email         varchar(160) not null,
  password_hash text not null,
  role          varchar(20) not null default 'administrador',
  is_active     boolean not null default true,
  last_login_at timestamptz,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now(),

  constraint admin_users_email_key unique (email),
  constraint admin_users_email_lowercase check (email = lower(email)),
  constraint admin_users_email_format check (email ~* '^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$'),
  constraint admin_users_role_check check (role = 'administrador'),
  constraint admin_users_password_hash_length check (length(password_hash) >= 60),
  constraint admin_users_name_not_blank check (btrim(name) <> '')
);

comment on table public.admin_users is
  'Usuários administradores do painel. Único papel no MVP: administrador.';
comment on column public.admin_users.id is
  'Identificador único do administrador (UUID).';
comment on column public.admin_users.name is
  'Nome do administrador.';
comment on column public.admin_users.email is
  'E-mail de login, único e em minúsculas.';
comment on column public.admin_users.password_hash is
  'Hash bcrypt/argon2 da senha. Nunca armazenar senha em texto puro.';
comment on column public.admin_users.role is
  'Papel do usuário. Valor permitido: administrador.';
comment on column public.admin_users.is_active is
  'Permite bloquear o acesso sem apagar o usuário.';
comment on column public.admin_users.last_login_at is
  'Data e hora do último login bem-sucedido.';
comment on column public.admin_users.created_at is
  'Data e hora de criação do registro.';
comment on column public.admin_users.updated_at is
  'Data e hora da última atualização do registro.';

-- =============================================================================
-- 8. orders
-- =============================================================================
create table public.orders (
  id                         uuid primary key default gen_random_uuid(),
  order_number               bigint generated always as identity (start with 1001) unique,
  customer_name              varchar(120) not null,
  customer_email             varchar(160) not null,
  customer_phone             varchar(20) not null,
  delivery_cep               char(8) not null,
  delivery_street            varchar(160) not null,
  delivery_number            varchar(20) not null,
  delivery_complement        varchar(80),
  delivery_neighborhood      varchar(80) not null,
  delivery_city              varchar(100) not null,
  delivery_state             char(2) not null,
  delivery_ibge_code         char(7) not null,
  delivery_fee_cents         integer not null,
  delivery_estimated_minutes integer not null,
  delivery_date              date not null,
  delivery_start_time        time not null,
  delivery_end_time          time not null,
  subtotal_cents             integer not null,
  discount_cents             integer not null default 0,
  total_cents                integer not null,
  coupon_id                  uuid references public.coupons(id) on delete restrict,
  coupon_code                varchar(40),
  payment_method             varchar(20) not null default 'pix',
  payment_status             varchar(20) not null default 'pendente',
  status                     varchar(30) not null default 'aguardando_pagamento',
  cancel_reason              varchar(30),
  expires_at                 timestamptz not null,
  payment_confirmed_at       timestamptz,
  canceled_at                timestamptz,
  delivered_at               timestamptz,
  created_at                 timestamptz not null default now(),
  updated_at                 timestamptz not null default now(),

  constraint orders_customer_email_format check (customer_email ~* '^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$'),
  constraint orders_customer_phone_format check (customer_phone ~ '^[0-9]{10,15}$'),
  constraint orders_cep_format check (delivery_cep ~ '^[0-9]{8}$'),
  constraint orders_state_format check (delivery_state ~ '^[A-Z]{2}$'),
  constraint orders_ibge_format check (delivery_ibge_code ~ '^[0-9]{7}$'),
  constraint orders_delivery_fee_nonnegative check (delivery_fee_cents >= 0),
  constraint orders_delivery_eta_positive check (delivery_estimated_minutes > 0),
  constraint orders_delivery_times check (delivery_end_time > delivery_start_time),
  constraint orders_subtotal_nonnegative check (subtotal_cents >= 0),
  constraint orders_discount_nonnegative check (discount_cents >= 0),
  constraint orders_discount_lte_subtotal check (discount_cents <= subtotal_cents),
  constraint orders_total_nonnegative check (total_cents >= 0),
  constraint orders_total_formula check (total_cents = subtotal_cents - discount_cents + delivery_fee_cents),
  constraint orders_coupon_snapshot check ((coupon_id is null) = (coupon_code is null)),
  constraint orders_payment_method_check check (payment_method = 'pix'),
  constraint orders_payment_status_check check (payment_status in ('pendente', 'aprovado', 'cancelado', 'reembolsado')),
  constraint orders_status_check check (status in ('aguardando_pagamento', 'pago', 'em_preparo', 'pronto_para_entrega', 'saiu_para_entrega', 'entregue', 'cancelado')),
  constraint orders_cancel_reason_check check (cancel_reason is null or cancel_reason in ('expirado', 'cancelado_pelo_admin')),
  constraint orders_cancel_reason_consistent check (
    (status = 'cancelado' and cancel_reason is not null)
    or (status <> 'cancelado' and cancel_reason is null)
  ),
  constraint orders_canceled_at_consistent check (
    (status = 'cancelado' and canceled_at is not null)
    or (status <> 'cancelado' and canceled_at is null)
  ),
  constraint orders_delivered_at_consistent check (
    (status = 'entregue' and delivered_at is not null)
    or (status <> 'entregue' and delivered_at is null)
  ),
  constraint orders_payment_confirmed_at_consistent check (
    (payment_status in ('aprovado', 'reembolsado') and payment_confirmed_at is not null)
    or (payment_status in ('pendente', 'cancelado') and payment_confirmed_at is null)
  ),
  constraint orders_pending_payment_consistent check (
    status <> 'aguardando_pagamento' or payment_status = 'pendente'
  ),
  constraint orders_paid_flow_payment check (
    status not in ('pago', 'em_preparo', 'pronto_para_entrega', 'saiu_para_entrega', 'entregue')
    or payment_status = 'aprovado'
  ),
  constraint orders_expires_after_creation check (expires_at > created_at)
);

comment on table public.orders is
  'Pedidos da loja. Guarda o snapshot de entrega, valores, status em pt-BR e instruções de pagamento PIX manual.';
comment on column public.orders.id is
  'Identificador único do pedido (UUID).';
comment on column public.orders.order_number is
  'Número sequencial visível ao cliente. Começa em 1001. Único.';
comment on column public.orders.customer_name is
  'Nome do cliente no momento do pedido.';
comment on column public.orders.customer_email is
  'E-mail do cliente. Usado, junto com order_number, na consulta de status.';
comment on column public.orders.customer_phone is
  'Telefone do cliente, somente dígitos, com DDD.';
comment on column public.orders.delivery_cep is
  'CEP de entrega com 8 dígitos, sem hífen. Snapshot do momento do pedido.';
comment on column public.orders.delivery_street is
  'Logradouro de entrega.';
comment on column public.orders.delivery_number is
  'Número do endereço de entrega.';
comment on column public.orders.delivery_complement is
  'Complemento do endereço de entrega.';
comment on column public.orders.delivery_neighborhood is
  'Bairro de entrega.';
comment on column public.orders.delivery_city is
  'Cidade de entrega. Snapshot; valor inicial Araucária.';
comment on column public.orders.delivery_state is
  'UF de entrega. Snapshot; valor inicial PR.';
comment on column public.orders.delivery_ibge_code is
  'Código IBGE de 7 dígitos validado no momento do pedido. Snapshot.';
comment on column public.orders.delivery_fee_cents is
  'Taxa de entrega em centavos aplicada no pedido. Snapshot.';
comment on column public.orders.delivery_estimated_minutes is
  'Prazo estimado de entrega em minutos. Snapshot.';
comment on column public.orders.delivery_date is
  'Data agendada da entrega.';
comment on column public.orders.delivery_start_time is
  'Início do slot de entrega.';
comment on column public.orders.delivery_end_time is
  'Fim do slot de entrega.';
comment on column public.orders.subtotal_cents is
  'Soma dos itens em centavos, antes de desconto e taxa.';
comment on column public.orders.discount_cents is
  'Desconto aplicado em centavos. Nunca maior que o subtotal.';
comment on column public.orders.total_cents is
  'Total em centavos: subtotal - desconto + taxa de entrega.';
comment on column public.orders.coupon_id is
  'Cupom aplicado, se houver. FK para coupons.id.';
comment on column public.orders.coupon_code is
  'Código do cupom no momento do pedido. Snapshot.';
comment on column public.orders.payment_method is
  'Forma de pagamento. Único valor no MVP: pix.';
comment on column public.orders.payment_status is
  'Status do pagamento: pendente, aprovado, cancelado ou reembolsado.';
comment on column public.orders.status is
  'Status do pedido: aguardando_pagamento, pago, em_preparo, pronto_para_entrega, saiu_para_entrega, entregue ou cancelado.';
comment on column public.orders.cancel_reason is
  'Motivo do cancelamento: expirado ou cancelado_pelo_admin. Obrigatório quando status = cancelado.';
comment on column public.orders.expires_at is
  'Data e hora de expiração do pedido aguardando pagamento.';
comment on column public.orders.payment_confirmed_at is
  'Data e hora da confirmação do PIX. Obrigatória para pagamento aprovado/reembolsado.';
comment on column public.orders.canceled_at is
  'Data e hora do cancelamento. Obrigatória quando status = cancelado.';
comment on column public.orders.delivered_at is
  'Data e hora da entrega. Obrigatória quando status = entregue.';
comment on column public.orders.created_at is
  'Data e hora de criação do pedido.';
comment on column public.orders.updated_at is
  'Data e hora da última atualização do pedido.';

-- =============================================================================
-- 9. order_items
-- =============================================================================
create table public.order_items (
  id               uuid primary key default gen_random_uuid(),
  order_id         uuid not null references public.orders(id) on delete cascade,
  product_id       uuid references public.products(id) on delete set null,
  product_name     varchar(120) not null,
  unit_price_cents integer not null,
  quantity         integer not null,
  line_total_cents integer generated always as (unit_price_cents * quantity) stored,
  created_at       timestamptz not null default now(),

  constraint order_items_order_product_key unique (order_id, product_id),
  constraint order_items_unit_price_positive check (unit_price_cents > 0),
  constraint order_items_quantity_positive check (quantity > 0),
  constraint order_items_product_name_not_blank check (btrim(product_name) <> '')
);

comment on table public.order_items is
  'Itens do pedido com snapshot de nome e preço unitário. O produto pode ser desativado sem perder o histórico.';
comment on column public.order_items.id is
  'Identificador único do item (UUID).';
comment on column public.order_items.order_id is
  'Pedido ao qual o item pertence. FK para orders.id.';
comment on column public.order_items.product_id is
  'Produto comprado. FK para products.id; pode ficar nulo se o produto for removido.';
comment on column public.order_items.product_name is
  'Nome do produto no momento da compra. Snapshot.';
comment on column public.order_items.unit_price_cents is
  'Preço unitário em centavos no momento da compra. Snapshot.';
comment on column public.order_items.quantity is
  'Quantidade comprada. Maior que zero.';
comment on column public.order_items.line_total_cents is
  'Coluna gerada: unit_price_cents * quantity.';
comment on column public.order_items.created_at is
  'Data e hora de criação do item.';

-- =============================================================================
-- 10. order_status_history
-- =============================================================================
create table public.order_status_history (
  id              uuid primary key default gen_random_uuid(),
  order_id        uuid not null references public.orders(id) on delete cascade,
  from_status     varchar(30),
  to_status       varchar(30) not null,
  changed_by_type varchar(20) not null default 'sistema',
  admin_user_id   uuid references public.admin_users(id) on delete set null,
  note            text,
  created_at      timestamptz not null default now(),

  constraint order_status_history_from_status_check check (
    from_status is null
    or from_status in ('aguardando_pagamento', 'pago', 'em_preparo', 'pronto_para_entrega', 'saiu_para_entrega', 'entregue', 'cancelado')
  ),
  constraint order_status_history_to_status_check check (
    to_status in ('aguardando_pagamento', 'pago', 'em_preparo', 'pronto_para_entrega', 'saiu_para_entrega', 'entregue', 'cancelado')
  ),
  constraint order_status_history_actor_check check (changed_by_type in ('cliente', 'sistema', 'administrador'))
);

comment on table public.order_status_history is
  'Histórico append-only das transições de status do pedido, com ator e observação.';
comment on column public.order_status_history.id is
  'Identificador único do registro de histórico (UUID).';
comment on column public.order_status_history.order_id is
  'Pedido relacionado. FK para orders.id.';
comment on column public.order_status_history.from_status is
  'Status anterior. Nulo no registro de criação do pedido.';
comment on column public.order_status_history.to_status is
  'Novo status.';
comment on column public.order_status_history.changed_by_type is
  'Ator da mudança: cliente, sistema ou administrador.';
comment on column public.order_status_history.admin_user_id is
  'Administrador que fez a mudança, quando aplicável. FK para admin_users.id.';
comment on column public.order_status_history.note is
  'Observação livre sobre a transição.';
comment on column public.order_status_history.created_at is
  'Data e hora da transição.';

-- =============================================================================
-- 11. inventory_movements
-- =============================================================================
create table public.inventory_movements (
  id            uuid primary key default gen_random_uuid(),
  product_id    uuid not null references public.products(id) on delete restrict,
  order_id      uuid references public.orders(id) on delete set null,
  movement_type varchar(30) not null,
  quantity      integer not null,
  stock_after   integer not null,
  admin_user_id uuid references public.admin_users(id) on delete set null,
  note          text,
  created_at    timestamptz not null default now(),

  constraint inventory_movements_type_check check (
    movement_type in ('reserva', 'venda', 'liberacao_reserva', 'reposicao', 'ajuste', 'devolucao')
  ),
  constraint inventory_movements_quantity_positive check (quantity > 0),
  constraint inventory_movements_stock_after_nonnegative check (stock_after >= 0),
  constraint inventory_movements_order_link check (
    (movement_type in ('reserva', 'venda', 'liberacao_reserva', 'devolucao') and order_id is not null)
    or
    (movement_type in ('reposicao', 'ajuste') and order_id is null)
  )
);

comment on table public.inventory_movements is
  'Movimentos de estoque: reserva, venda, liberacao_reserva, reposicao, ajuste e devolucao.';
comment on column public.inventory_movements.id is
  'Identificador único do movimento (UUID).';
comment on column public.inventory_movements.product_id is
  'Produto movimentado. FK para products.id.';
comment on column public.inventory_movements.order_id is
  'Pedido relacionado, quando o movimento é de reserva, venda, liberação ou devolução.';
comment on column public.inventory_movements.movement_type is
  'Tipo: reserva, venda, liberacao_reserva, reposicao, ajuste ou devolucao.';
comment on column public.inventory_movements.quantity is
  'Quantidade movimentada. Sempre positiva; o tipo indica a direção.';
comment on column public.inventory_movements.stock_after is
  'Saldo de stock_quantity após o movimento.';
comment on column public.inventory_movements.admin_user_id is
  'Administrador responsável, quando aplicável. FK para admin_users.id.';
comment on column public.inventory_movements.note is
  'Observação livre sobre o movimento.';
comment on column public.inventory_movements.created_at is
  'Data e hora do movimento.';

-- =============================================================================
-- 12. delivery_slots
-- =============================================================================
create table public.delivery_slots (
  id             uuid primary key default gen_random_uuid(),
  slot_date      date not null,
  start_time     time not null,
  end_time       time not null,
  capacity       smallint not null default 1,
  is_blocked     boolean not null default false,
  blocked_reason varchar(160),
  order_id       uuid references public.orders(id) on delete set null,
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now(),

  constraint delivery_slots_date_time_key unique (slot_date, start_time),
  constraint delivery_slots_capacity_check check (capacity = 1),
  constraint delivery_slots_times_check check (end_time > start_time),
  constraint delivery_slots_block_reason check (is_blocked = true or blocked_reason is null),
  constraint delivery_slots_blocked_not_reserved check (not (is_blocked and order_id is not null))
);

comment on table public.delivery_slots is
  'Slots de entrega de 30 minutos. Capacidade 1; um slot reservado aponta para o pedido.';
comment on column public.delivery_slots.id is
  'Identificador único do slot (UUID).';
comment on column public.delivery_slots.slot_date is
  'Data do slot.';
comment on column public.delivery_slots.start_time is
  'Hora de início do slot.';
comment on column public.delivery_slots.end_time is
  'Hora de fim do slot. Deve ser maior que start_time.';
comment on column public.delivery_slots.capacity is
  'Capacidade do slot. Fixa em 1 no MVP.';
comment on column public.delivery_slots.is_blocked is
  'Bloqueio manual feito pelo admin.';
comment on column public.delivery_slots.blocked_reason is
  'Motivo do bloqueio manual, quando informado.';
comment on column public.delivery_slots.order_id is
  'Pedido que reservou o slot. FK para orders.id; único quando não nulo.';
comment on column public.delivery_slots.created_at is
  'Data e hora de criação do slot.';
comment on column public.delivery_slots.updated_at is
  'Data e hora da última atualização do slot.';

-- =============================================================================
-- Índices
-- =============================================================================
create index idx_products_active on public.products (is_active) where is_active = true;
create index idx_products_name_lower on public.products (lower(name));
create index idx_product_categories_category on public.product_categories (category_id);
create index idx_coupons_active_dates on public.coupons (is_active, starts_at, expires_at);
create index idx_orders_status on public.orders (status);
create index idx_orders_created_at on public.orders (created_at desc);
create index idx_orders_customer_lookup on public.orders (order_number, lower(customer_email));
create index idx_orders_pending_expiration on public.orders (expires_at) where status = 'aguardando_pagamento';
create index idx_orders_coupon on public.orders (coupon_id) where coupon_id is not null;
create index idx_orders_delivery_date on public.orders (delivery_date, delivery_start_time);
create index idx_order_items_order on public.order_items (order_id);
create index idx_order_items_product on public.order_items (product_id) where product_id is not null;
create index idx_order_status_history_order on public.order_status_history (order_id, created_at);
create index idx_inventory_movements_product on public.inventory_movements (product_id, created_at desc);
create index idx_inventory_movements_order on public.inventory_movements (order_id) where order_id is not null;
create unique index uq_inventory_movements_order_product_type
  on public.inventory_movements (order_id, product_id, movement_type)
  where order_id is not null;
create index idx_delivery_slots_date on public.delivery_slots (slot_date, start_time);
create unique index uq_delivery_slots_order on public.delivery_slots (order_id) where order_id is not null;
create index idx_delivery_slots_available
  on public.delivery_slots (slot_date, start_time)
  where order_id is null and is_blocked = false;

-- =============================================================================
-- Triggers de updated_at
-- =============================================================================
create trigger trg_categories_updated_at
  before update on public.categories
  for each row execute function public.set_updated_at();

create trigger trg_products_updated_at
  before update on public.products
  for each row execute function public.set_updated_at();

create trigger trg_coupons_updated_at
  before update on public.coupons
  for each row execute function public.set_updated_at();

create trigger trg_business_hours_updated_at
  before update on public.business_hours
  for each row execute function public.set_updated_at();

create trigger trg_store_settings_updated_at
  before update on public.store_settings
  for each row execute function public.set_updated_at();

create trigger trg_admin_users_updated_at
  before update on public.admin_users
  for each row execute function public.set_updated_at();

create trigger trg_orders_updated_at
  before update on public.orders
  for each row execute function public.set_updated_at();

create trigger trg_delivery_slots_updated_at
  before update on public.delivery_slots
  for each row execute function public.set_updated_at();

-- =============================================================================
-- Função de geração de slots
-- =============================================================================
-- Gera slots de 30 minutos para os próximos p_days dias, respeitando
-- business_hours. O último slot começa 30 minutos antes do fechamento.
-- Se p_replace = true, remove os slots futuros NÃO reservados antes de gerar.
-- Slots com order_id são sempre preservados.
create or replace function public.generate_delivery_slots(
  p_from date default null,
  p_days integer default 30,
  p_replace boolean default true
)
returns integer
language plpgsql
as $$
declare
  v_time_zone text;
  v_from date;
  v_inserted integer;
begin
  if p_days is null or p_days < 1 or p_days > 60 then
    raise exception 'p_days deve estar entre 1 e 60';
  end if;

  select coalesce(time_zone, 'America/Sao_Paulo')
    into v_time_zone
    from public.store_settings
   where id = 1;

  v_time_zone := coalesce(v_time_zone, 'America/Sao_Paulo');
  v_from := coalesce(p_from, (now() at time zone v_time_zone)::date);

  if p_replace then
    delete from public.delivery_slots
     where slot_date >= v_from
       and slot_date < v_from + p_days
       and order_id is null;
  end if;

  insert into public.delivery_slots (slot_date, start_time, end_time)
  select g.day::date as slot_date,
         (bh.open_time + make_interval(mins => s.n * ss.slot_interval_minutes))::time as start_time,
         (bh.open_time + make_interval(mins => (s.n + 1) * ss.slot_interval_minutes))::time as end_time
    from generate_series(
           v_from::timestamp,
           (v_from + (p_days - 1))::timestamp,
           interval '1 day'
         ) as g(day)
    cross join public.store_settings ss
    join public.business_hours bh
      on bh.weekday = extract(dow from g.day)::smallint
     and bh.is_open = true
    cross join lateral generate_series(
           0,
           ((extract(epoch from (bh.close_time - bh.open_time)) / 60)::int / ss.slot_interval_minutes) - 1
         ) as s(n)
   where ss.id = 1
     and (bh.open_time + make_interval(mins => (s.n + 1) * ss.slot_interval_minutes))::time <= bh.close_time
  on conflict (slot_date, start_time) do nothing;

  get diagnostics v_inserted = row_count;
  return v_inserted;
end;
$$;

comment on function public.generate_delivery_slots(date, integer, boolean) is
  'Gera slots de 30 minutos conforme business_hours e store_settings. Preserva slots reservados.';

-- =============================================================================
-- View pública de slots
-- =============================================================================
create or replace view public.vw_delivery_slots_public as
select
  ds.id,
  ds.slot_date,
  ds.start_time,
  ds.end_time,
  case
    when ds.is_blocked then 'bloqueado'
    when ds.order_id is not null then 'reservado'
    when (ds.slot_date + ds.start_time) < (now() at time zone ss.time_zone) then 'passado'
    when (ds.slot_date + ds.start_time) < (now() at time zone ss.time_zone) + make_interval(hours => ss.min_advance_hours) then 'antecedencia'
    else null
  end as unavailable_reason,
  (
    not ds.is_blocked
    and ds.order_id is null
    and (ds.slot_date + ds.start_time) >= (now() at time zone ss.time_zone) + make_interval(hours => ss.min_advance_hours)
  ) as is_available
from public.delivery_slots ds
cross join public.store_settings ss
where ss.id = 1;

comment on view public.vw_delivery_slots_public is
  'Slots com disponibilidade calculada para a API pública, sem expor order_id.';

-- =============================================================================
-- Row Level Security
-- =============================================================================
alter table public.categories enable row level security;
alter table public.products enable row level security;
alter table public.product_categories enable row level security;
alter table public.coupons enable row level security;
alter table public.business_hours enable row level security;
alter table public.store_settings enable row level security;
alter table public.admin_users enable row level security;
alter table public.orders enable row level security;
alter table public.order_items enable row level security;
alter table public.order_status_history enable row level security;
alter table public.inventory_movements enable row level security;
alter table public.delivery_slots enable row level security;

-- Sem políticas para anon/authenticated: o acesso é feito exclusivamente pelo
-- backend Flask com a chave de serviço. Isso evita exposição direta via PostgREST.
-- Se o projeto optar por consumir o Supabase diretamente no futuro, crie políticas
-- específicas e mínimo privilégio por tabela.

commit;
