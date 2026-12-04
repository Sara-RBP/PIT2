-- =============================================================================
-- Sara Cupcakes — Seed demonstrativo da Situação 1
-- =============================================================================
-- ATENÇÃO:
--   * Este arquivo é demonstrativo/acadêmico. Não execute em produção depois
--     do go-live sem revisar, pois ele restaura configurações e estoques.
--   * A senha inicial do admin é de desenvolvimento e deve ser alterada.
--   * O seed é idempotente para os registros principais.
-- =============================================================================

begin;

-- -----------------------------------------------------------------------------
-- Categorias
-- -----------------------------------------------------------------------------
insert into public.categories (id, name, slug, description) values
  ('22222222-2222-4222-8222-222222222201', 'Tradicional', 'tradicional', 'Cupcakes clássicos da casa.'),
  ('22222222-2222-4222-8222-222222222202', 'Premium', 'premium', 'Cupcakes com ingredientes especiais.'),
  ('22222222-2222-4222-8222-222222222203', 'Vegano', 'vegano', 'Cupcakes sem ingredientes de origem animal.'),
  ('22222222-2222-4222-8222-222222222204', 'Sem Glúten', 'sem-gluten', 'Cupcakes produzidos sem glúten.')
on conflict (id) do update set
  name = excluded.name,
  slug = excluded.slug,
  description = excluded.description,
  updated_at = now();

-- -----------------------------------------------------------------------------
-- Produtos — 5 itens, sendo 1 com estoque zero (Sem Glúten de Limão)
-- -----------------------------------------------------------------------------
insert into public.products (
  id, name, slug, description, ingredients, price_cents,
  stock_quantity, reserved_quantity, image_url, is_active
) values
  (
    '11111111-1111-4111-8111-111111111101',
    'Chocolate Belga',
    'chocolate-belga',
    'Massa fofinha de chocolate com ganache cremoso de chocolate belga.',
    'Farinha de trigo, açúcar, ovos, leite, manteiga, cacau em pó, chocolate belga, fermento e sal.',
    1000, 15, 0,
    '/assets/img/produtos/chocolate-belga.webp',
    true
  ),
  (
    '11111111-1111-4111-8111-111111111102',
    'Morango com Cream Cheese',
    'morango-com-cream-cheese',
    'Cupcake de baunilha com recheio de cream cheese e morangos frescos.',
    'Farinha de trigo, açúcar, ovos, leite, manteiga, baunilha, cream cheese, morango e fermento.',
    1150, 12, 0,
    '/assets/img/produtos/morango-com-cream-cheese.webp',
    true
  ),
  (
    '11111111-1111-4111-8111-111111111103',
    'Red Velvet',
    'red-velvet',
    'Cupcake vermelho clássico com cobertura de cream cheese.',
    'Farinha de trigo, açúcar, ovos, leite, manteiga, cacau, corante alimentício, cream cheese e fermento.',
    1200, 10, 0,
    '/assets/img/produtos/red-velvet.webp',
    true
  ),
  (
    '11111111-1111-4111-8111-111111111104',
    'Vegano de Coco',
    'vegano-de-coco',
    'Cupcake vegano de coco, sem leite, ovos ou manteiga.',
    'Farinha de trigo, açúcar, leite de coco, óleo de coco, coco ralado, fermento e sal.',
    1250, 8, 0,
    '/assets/img/produtos/vegano-de-coco.webp',
    true
  ),
  (
    '11111111-1111-4111-8111-111111111105',
    'Sem Glúten de Limão',
    'sem-gluten-de-limao',
    'Cupcake de limão sem glúten, com cobertura leve e cítrica.',
    'Farinha de arroz, açúcar, ovos, limão, manteiga, fermento sem glúten e sal.',
    1100, 0, 0,
    '/assets/img/produtos/sem-gluten-de-limao.webp',
    true
  )
on conflict (id) do update set
  name = excluded.name,
  slug = excluded.slug,
  description = excluded.description,
  ingredients = excluded.ingredients,
  price_cents = excluded.price_cents,
  stock_quantity = excluded.stock_quantity,
  reserved_quantity = excluded.reserved_quantity,
  image_url = excluded.image_url,
  is_active = excluded.is_active,
  updated_at = now();

-- -----------------------------------------------------------------------------
-- Associações produto-categoria
-- -----------------------------------------------------------------------------
insert into public.product_categories (product_id, category_id) values
  ('11111111-1111-4111-8111-111111111101', '22222222-2222-4222-8222-222222222201'),
  ('11111111-1111-4111-8111-111111111102', '22222222-2222-4222-8222-222222222201'),
  ('11111111-1111-4111-8111-111111111103', '22222222-2222-4222-8222-222222222201'),
  ('11111111-1111-4111-8111-111111111103', '22222222-2222-4222-8222-222222222202'),
  ('11111111-1111-4111-8111-111111111104', '22222222-2222-4222-8222-222222222203'),
  ('11111111-1111-4111-8111-111111111105', '22222222-2222-4222-8222-222222222204')
on conflict do nothing;

-- -----------------------------------------------------------------------------
-- Configuração da loja e entrega
-- -----------------------------------------------------------------------------
insert into public.store_settings (
  id, store_name, city, state, ibge_code,
  delivery_fee_cents, delivery_estimated_minutes,
  pix_key, pix_holder_name, whatsapp,
  order_expiration_minutes, min_advance_hours, max_advance_days,
  min_order_cents, slot_interval_minutes, time_zone
) values (
  1, 'Sara Cupcakes', 'Araucária', 'PR', '4101804',
  800, 60,
  'chave-pix-exemplo@exemplo.com', 'Sara Ribeiro de Lima Mendes Pinto', '5541999999999',
  30, 2, 30,
  0, 30, 'America/Sao_Paulo'
)
on conflict (id) do update set
  store_name = excluded.store_name,
  city = excluded.city,
  state = excluded.state,
  ibge_code = excluded.ibge_code,
  delivery_fee_cents = excluded.delivery_fee_cents,
  delivery_estimated_minutes = excluded.delivery_estimated_minutes,
  pix_key = excluded.pix_key,
  pix_holder_name = excluded.pix_holder_name,
  whatsapp = excluded.whatsapp,
  order_expiration_minutes = excluded.order_expiration_minutes,
  min_advance_hours = excluded.min_advance_hours,
  max_advance_days = excluded.max_advance_days,
  min_order_cents = excluded.min_order_cents,
  slot_interval_minutes = excluded.slot_interval_minutes,
  time_zone = excluded.time_zone,
  updated_at = now();

-- -----------------------------------------------------------------------------
-- Horário de funcionamento: domingo fechado; segunda a sábado 09:00-18:00
-- weekday: 0 = domingo, 1 = segunda, ..., 6 = sábado
-- -----------------------------------------------------------------------------
insert into public.business_hours (weekday, is_open, open_time, close_time) values
  (0, false, null, null),
  (1, true, '09:00', '18:00'),
  (2, true, '09:00', '18:00'),
  (3, true, '09:00', '18:00'),
  (4, true, '09:00', '18:00'),
  (5, true, '09:00', '18:00'),
  (6, true, '09:00', '18:00')
on conflict (weekday) do update set
  is_open = excluded.is_open,
  open_time = excluded.open_time,
  close_time = excluded.close_time,
  updated_at = now();

-- -----------------------------------------------------------------------------
-- Cupom demonstrativo
-- -----------------------------------------------------------------------------
insert into public.coupons (
  id, code, type, value, min_order_cents, max_uses, used_count,
  starts_at, expires_at, is_active
) values (
  '44444444-4444-4444-8444-444444444401',
  'BEMVINDO10',
  'percentual',
  10.00,
  0,
  100,
  0,
  now(),
  now() + interval '90 days',
  true
)
on conflict (code) do nothing;

-- -----------------------------------------------------------------------------
-- Administrador inicial de desenvolvimento
-- E-mail: admin@saracupcakes.com.br
-- Senha: SaraAdmin@2026  (ALTERAR NO PRIMEIRO ACESSO)
-- Hash bcrypt com custo 12.
-- -----------------------------------------------------------------------------
insert into public.admin_users (id, name, email, password_hash, role, is_active) values (
  '33333333-3333-4333-8333-333333333301',
  'Administrador',
  'admin@saracupcakes.com.br',
  '$2b$12$hsQ0wHJBDCIYbnWz8jj.BunydDUVvgh9Ng3RXhxxy2EjJlr5ZvZee',
  'administrador',
  true
)
on conflict (email) do nothing;

-- -----------------------------------------------------------------------------
-- Slots dos próximos 30 dias
-- A função preserva slots reservados e recria os não reservados.
-- -----------------------------------------------------------------------------
select public.generate_delivery_slots(
  (now() at time zone 'America/Sao_Paulo')::date,
  30,
  true
) as slots_gerados;

commit;

-- =============================================================================
-- Consultas rápidas de conferência
-- =============================================================================
-- select count(*) as categorias from public.categories;                    -- 4
-- select count(*) as produtos from public.products;                        -- 5
-- select count(*) as esgotados from public.products where available_quantity = 0; -- 1
-- select count(*) as slots from public.delivery_slots;                     -- ~450 (varia com o período)
-- select count(*) as tabelas from information_schema.tables
--   where table_schema = 'public' and table_type = 'BASE TABLE';           -- 12
