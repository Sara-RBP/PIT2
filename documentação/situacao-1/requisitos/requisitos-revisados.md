# Requisitos revisados — Sara Cupcakes

**Projeto:** Loja de cupcakes gourmet Sara Cupcakes  
**Disciplina:** Projeto Integrador Transdisciplinar em Engenharia de Software II  
**Aluno(a):** Sara Ribeiro de Lima Mendes Pinto  
**RGM:** 35556625  
**Versão:** 2.0 — revisão pós-PIT 1  
**Data:** 28/11/2026

---

## 1. Histórico de revisão

| Versão | Data | Descrição |
|---|---|---|
| 1.0 | PIT 1 | Especificação ágil original, com 15 histórias de usuário, cálculo de frete por cidade e produtos com estoque zero ocultos da vitrine. |
| 2.0 | 28/11/2026 | Revisão da Situação 1 do PIT 2: entrega por IBGE em cidade única, frete fixo, status em pt-BR, estoque zero visível, 12 tabelas, front-end mínimo e ajuste do plano de testes. |

### 1.1 Decisões de revisão

1. **Cidade única:** a loja entrega somente em Araucária/PR. O código IBGE `4101804` foi confirmado via ViaCEP e é a chave da validação de área de entrega.
2. **Frete fixo:** não há cálculo de distância nem tabela de zonas. A taxa e o prazo são configurados no admin e copiados para o pedido no momento da criação.
3. **Status em português:** os valores persistidos e trafegados na API usam pt-BR, com rótulos amigáveis na interface.
4. **Estoque zero visível:** todos os produtos ativos aparecem na vitrine; o esgotado é sinalizado e a compra é bloqueada no backend.
5. **Escopo mínimo de front-end:** HTML, CSS e JavaScript puros, sem build e sem bibliotecas de UI.
6. **Testes sem scans de segurança:** ferramentas de análise estática e relatórios automatizados de segurança foram removidos do plano de evidências; as boas práticas de segurança permanecem no código.

---

## 2. Visão geral

A Sara Cupcakes é uma loja de cupcakes gourmet que vende exclusivamente para entrega em Araucária/PR. O sistema é uma aplicação web com duas experiências:

- **Vitrine e checkout:** o cliente consulta o catálogo, monta o carrinho, informa o CEP, escolhe um horário de entrega, aplica cupom e finaliza o pedido com PIX manual.
- **Painel administrativo:** o administrador configura a loja, gerencia produtos e estoque, acompanha pedidos, confirma pagamentos PIX, cancela pedidos, gerencia cupons e bloqueia horários na agenda.

O pagamento é manual: o pedido nasce como `aguardando_pagamento`, o cliente recebe as instruções PIX e envia o comprovante pelo WhatsApp. O administrador confirma o recebimento no painel; só então o pedido passa para `pago` e o estoque é baixado como venda.

### 2.1 Objetivos

- Permitir que o cliente conclua um pedido de cupcakes em poucos passos, com entrega agendada.
- Garantir que só sejam aceitos pedidos para Araucária/PR, sem depender de dados de IBGE enviados pelo front-end.
- Manter o catálogo transparente, exibindo também produtos esgotados.
- Dar ao administrador controle operacional sobre produtos, estoque, pedidos, cupons, agenda e configurações.
- Preservar a integridade dos dados em cenários de concorrência (último item, mesmo slot, limite de cupom).
- Manter o front-end simples, acessível, responsivo e de baixo custo de manutenção.

### 2.2 Métricas de sucesso

| Métrica | Meta |
|---|---|
| Conclusão do checkout | Cliente conclui o pedido em até 5 minutos, sem sair da página única. |
| Erros de área de entrega | 100% dos CEPs fora de Araucária/PR bloqueados no backend. |
| Consistência de estoque | Nenhuma venda acima do disponível em testes de concorrência. |
| Ocupação de slots | Nenhum slot com mais de um pedido ativo. |
| Acessibilidade | Sem violações críticas no axe na jornada principal. |
| Performance | Lighthouse ≥ 90 em desempenho e acessibilidade na home e no checkout. |

---

## 3. Escopo

### 3.1 Dentro do escopo (MVP)

- Vitrine com todos os produtos ativos, inclusive esgotados.
- Busca por nome e filtro por categoria.
- Detalhe do produto com descrição, ingredientes, preço, disponibilidade e botão de adicionar ao carrinho.
- Carrinho local (localStorage) com alteração de quantidade e resumo.
- Checkout em página única: dados do cliente, CEP, endereço, slot de entrega, cupom, resumo e PIX.
- Validação de CEP via ViaCEP e de área de entrega por IBGE no backend.
- Frete fixo e prazo estimado configuráveis no admin.
- Agendamento em slots de 30 minutos, com 1 pedido por slot.
- Cupom de desconto percentual ou de valor fixo.
- Criação de pedido com status `aguardando_pagamento` e instruções PIX.
- Consulta de status por número do pedido + e-mail.
- Painel administrativo com login, dashboard, produtos, estoque, pedidos, cupons, agenda, horários e configurações.
- Confirmação manual de PIX, transições de status, cancelamento e expiração.
- Snapshot de CEP, IBGE, cidade, UF, taxa e prazo no pedido.
- Catálogo demonstrativo com 5 produtos e 1 item esgotado.
- Página de privacidade, página 404 e navegação básica.
- Testes unitários, de integração, E2E, acessibilidade e performance.

### 3.2 Fora do escopo (backlog futuro)

| Item do PIT 1 | Decisão | Justificativa |
|---|---|---|
| Favoritos (história 5) | Fora do MVP | Não há tabela de favoritos nas 12 tabelas e o front-end mínimo não prevê conta de cliente. Fica como evolução futura. |
| Embalagem de presente (história 7) | Fora do MVP | Aumenta a complexidade do carrinho e do cálculo sem impacto no fluxo principal de entrega. |
| Salvar endereço (história 11) | Fora do MVP | O checkout é de convidado; não há autenticação de cliente nem tabela de endereços. |
| Múltiplas cidades / zonas de entrega | Removido | A operação é de cidade única, com frete fixo. `delivery_zones` foi eliminada. |
| Cálculo de distância | Removido | Não há malha de atendimento; a validação é por IBGE. |
| Gateway de pagamento online | Fora do MVP | PIX manual com confirmação do admin e comprovante via WhatsApp. |
| Avaliações de produtos | Fora do MVP | Não faz parte das 12 tabelas nem do fluxo essencial. |
| Conta de cliente | Fora do MVP | Checkout de convidado; apenas o admin autentica. |
| Notificações automáticas por e-mail/WhatsApp | Fora do MVP | O contato é manual pelo WhatsApp informado no pedido. |
| Dark mode, carrossel, animações complexas | Fora do MVP | Decisão de simplicidade visual e técnica. |
| Scans automatizados de segurança | Removido do plano | Decisão da revisão; boas práticas permanecem no código. |

### 3.3 Mudança solicitada após a revisão do PIT 1 — estoque zero visível

#### Contexto

No PIT 1, a regra RN#1 da história 1 determinava: “Produtos com estoque zero não devem aparecer na vitrine principal”. Durante a revisão do PIT 1, a regra foi alterada por decisão do projeto.

#### Nova regra

- Todos os produtos ativos aparecem na vitrine, inclusive com estoque disponível zero.
- Produto esgotado recebe o selo **“Esgotado”**.
- O botão **“Adicionar ao carrinho”** fica desabilitado.
- O backend também bloqueia a compra com o código `PRODUTO_INDISPONIVEL`.
- Busca e filtros continuam encontrando o produto esgotado.
- Quando o admin repõe o estoque, o produto volta a ficar disponível automaticamente.
- O catálogo demonstrativo terá 1 item com estoque zero para comprovar a regra.

#### Justificativa

1. **Transparência:** o cliente entende que o sabor existe e pode voltar depois, em vez de achar que o produto foi removido.
2. **Continuidade de links:** páginas de produto e resultados de busca não desaparecem, evitando links quebrados e perda de referência.
3. **Redução de dúvidas:** o selo “Esgotado” comunica o motivo da indisponibilidade sem exigir contato com a loja.
4. **Demonstração acadêmica:** evidencia o controle de estoque de ponta a ponta, incluindo reposição e bloqueio no backend.
5. **Consistência com o admin:** o administrador vê o produto e o estoque no painel, independentemente de estar zerado.

#### Impacto nos critérios de aceitação

| Item afetado | Antes (PIT 1) | Depois (PIT 2) |
|---|---|---|
| História 1 — catálogo | Produtos com estoque zero ocultos. | Todos os ativos visíveis; esgotado com selo e botão desabilitado. |
| História 2 — detalhe | Botão “Adicionar ao carrinho” sempre ativo. | Botão desabilitado quando `disponivel = false`; selo “Esgotado”. |
| História 6 — carrinho | Não permitir quantidade acima do estoque. | Mantido; além disso, item esgotado não entra no carrinho. |
| História 15 — estoque | Baixa após pagamento. | Mantida; reposição torna o produto disponível automaticamente. |
| API de produtos | Retornava apenas itens com estoque. | Retorna todos os ativos com `disponivel: true/false`. |
| Testes | Não havia teste de esgotado. | Testes de vitrine, detalhe, bloqueio, reposição e reserva. |
| Evidência | — | `S2-E2E-03-produto-esgotado.png`. |

#### Critérios de aceitação revisados

- **CA-ESG-01:** dado um produto ativo com `available_quantity = 0`, quando a vitrine é carregada, então o produto aparece com o selo “Esgotado” e o botão de adicionar desabilitado.
- **CA-ESG-02:** dado um produto esgotado, quando o cliente tenta comprar por requisição direta, então a API responde `409` com `PRODUTO_INDISPONIVEL`.
- **CA-ESG-03:** dado um produto esgotado, quando o admin repõe o estoque, então o produto passa a aparecer disponível na próxima consulta, sem alteração de código.
- **CA-ESG-04:** dado um produto com estoque, quando uma reserva é criada, então `available_quantity` diminui e o produto continua visível.

---

## 4. Personas e atores

| Ator | Descrição | Necessidades |
|---|---|---|
| Cliente | Pessoa que compra cupcakes para entrega em Araucária/PR. | Ver sabores, saber preço e disponibilidade, agendar entrega, pagar por PIX e acompanhar o pedido. |
| Administrador | Responsável pela operação da loja. | Configurar entrega, gerenciar catálogo e estoque, confirmar PIX, acompanhar e cancelar pedidos, bloquear horários. |
| ViaCEP | Serviço externo de consulta de CEP. | Fornecer `ibge`, `localidade` e `uf` para validação. |
| Job de expiração | Processo agendado do backend. | Cancelar pedidos `aguardando_pagamento` vencidos e liberar reservas. |
| WhatsApp | Canal externo de contato. | Receber o comprovante PIX e dúvidas do cliente. |

---

## 5. Glossário

| Termo | Definição |
|---|---|
| IBGE | Código de 7 dígitos do município, retornado pelo ViaCEP. Araucária/PR = `4101804`. |
| Snapshot | Cópia dos dados de entrega no momento da criação do pedido, para preservar o histórico. |
| Slot | Janela de entrega de 30 minutos, com capacidade para 1 pedido. |
| Reserva | Separação temporária de estoque enquanto o pedido aguarda pagamento. |
| Venda | Baixa definitiva do estoque após a confirmação do pagamento. |
| Liberação de reserva | Devolução do estoque reservado quando o pedido é cancelado ou expira. |
| PIX manual | Pagamento por PIX cuja confirmação é feita pelo administrador, sem gateway automático. |
| Preview | Simulação do checkout que revalida CEP, estoque, cupom e slot antes da criação do pedido. |
| Produto ativo | Produto com `is_active = true`; aparece na vitrine mesmo com estoque zero. |
| Disponível | Produto ativo com `available_quantity > 0`. |
| Esgotado | Produto ativo com `available_quantity = 0`. |
| Pedido mínimo | Valor mínimo de subtotal para entrega; no MVP, `0` (não se aplica). |

---

## 6. Regras de negócio

| ID | Regra | Detalhamento |
|---|---|---|
| RN-01 | Entrega somente em Araucária/PR | O backend compara o `ibge` retornado pelo ViaCEP com `store_settings.ibge_code`. Se diferente, retorna `422` e `ENDERECO_NAO_ATENDIDO`. |
| RN-02 | CEP obrigatório e válido | O CEP deve ter 8 dígitos. O backend consulta o ViaCEP; o front-end não decide sozinho se o endereço é atendido. |
| RN-03 | Erros de CEP | CEP inválido → `CEP_INVALIDO`; CEP não encontrado → `CEP_NAO_ENCONTRADO`; ViaCEP indisponível → `SERVICO_CEP_INDISPONIVEL`. Não há preenchimento manual alternativo. |
| RN-04 | Frete e prazo fixos | A taxa (`delivery_fee_cents`) e o prazo (`delivery_estimated_minutes`) vêm de `store_settings` e são copiados para o pedido. |
| RN-05 | Snapshot de entrega | O pedido grava CEP, IBGE, cidade, UF, taxa e prazo no momento da criação. Alterações posteriores no admin não mudam pedidos antigos. |
| RN-06 | Slots de 30 minutos | Os horários são gerados a cada 30 minutos dentro do horário de funcionamento. O último slot começa 30 minutos antes do fechamento. |
| RN-07 | Um pedido por slot | Cada slot tem capacidade 1. O banco impede dois pedidos ativos no mesmo slot. |
| RN-08 | Antecedência | O cliente só pode agendar entre 2 horas e 30 dias à frente, conforme `min_advance_hours` e `max_advance_days`. |
| RN-09 | Disponibilidade de slot | Fora do horário, em dia fechado, slot bloqueado ou já reservado, a API retorna `SLOT_INDISPONIVEL`. |
| RN-10 | Regeneração de slots | Ao alterar o horário de funcionamento, o backend regenera os slots futuros não reservados. Slots com pedido são preservados. |
| RN-11 | Estoque zero visível | Todos os produtos ativos aparecem na vitrine. Esgotado recebe selo, botão desabilitado e bloqueio no backend. |
| RN-12 | Estoque disponível | `available_quantity = stock_quantity - reserved_quantity`. A coluna é gerada pelo banco. |
| RN-13 | Reserva no pedido | Ao criar o pedido, o backend reserva o estoque dos itens em transação. Se não houver saldo, retorna `PRODUTO_INDISPONIVEL` ou `ESTOQUE_INSUFICIENTE`. |
| RN-14 | Venda na confirmação | A baixa definitiva (`venda`) ocorre quando o admin confirma o PIX. A reserva é consumida. |
| RN-15 | Liberação em cancelamento | Pedido cancelado ou expirado libera a reserva de estoque, o slot e o uso do cupom. |
| RN-16 | Status do pedido | Valores: `aguardando_pagamento`, `pago`, `em_preparo`, `pronto_para_entrega`, `saiu_para_entrega`, `entregue`, `cancelado`. |
| RN-17 | Transições do pedido | `aguardando_pagamento` → `pago` ou `cancelado`; `pago` → `em_preparo` ou `cancelado`; `em_preparo` → `pronto_para_entrega` ou `cancelado`; `pronto_para_entrega` → `saiu_para_entrega` ou `cancelado`; `saiu_para_entrega` → `entregue`. `entregue` e `cancelado` são terminais. |
| RN-18 | Status do pagamento | Valores: `pendente`, `aprovado`, `cancelado`, `reembolsado`. `pendente` → `aprovado` ou `cancelado`; `aprovado` → `reembolsado`. |
| RN-19 | Expiração | Pedido `aguardando_pagamento` expira em `store_settings.order_expiration_minutes` (30 min). Ao expirar, vira `cancelado` com motivo `expirado`. |
| RN-20 | Cancelamento pelo admin | O admin pode cancelar enquanto o pedido não saiu para entrega. O motivo é `cancelado_pelo_admin`; se o pagamento estava aprovado, o pagamento vira `reembolsado`. |
| RN-21 | Cupom | Tipos `percentual` e `valor_fixo`. Validação no backend: ativo, dentro da vigência, subtotal mínimo, limite de usos e código existente. |
| RN-22 | Uso do cupom | O uso é reservado atomicamente na criação do pedido e liberado em cancelamento/expiração. O desconto não pode ultrapassar o subtotal. |
| RN-23 | Pedido mínimo | `min_order_cents` configurável; no MVP, `0` (não se aplica). Se configurado, o checkout bloqueia abaixo do valor. |
| RN-24 | Consulta de status | Exige número do pedido + e-mail do cliente. Ambos precisam coincidir; a resposta não expõe dados de outros pedidos. |
| RN-25 | Admin | Apenas usuários com papel `administrador` e `is_active = true` acessam o painel. |
| RN-26 | Configurações válidas | IBGE com 7 dígitos, taxa ≥ 0, prazo > 0, expiração > 0, antecedência mínima ≥ 0, máxima > mínima, horários coerentes. |
| RN-27 | Horário de funcionamento | Domingo fechado por padrão; segunda a sábado, 09:00–18:00. Dias fechados não geram slots. |
| RN-28 | Moeda | Valores em centavos no banco e na API; formatação `R$ 0,00` na interface. |
| RN-29 | Fuso horário | Operação em `America/Sao_Paulo`. |
| RN-30 | Produto inativo | Não aparece na vitrine nem pode ser comprado, mas permanece referenciado em pedidos antigos. |
| RN-31 | Preço do pedido | O pedido grava o preço unitário do momento da compra; alterações posteriores no produto não mudam pedidos antigos. |
| RN-32 | Mensagens | Erros e rótulos da interface em português do Brasil; nomes de tabelas e colunas em inglês. |

---

## 7. Requisitos funcionais

### 7.1 Cliente

| ID | Requisito | Prioridade | Regras | Endpoint/Interface |
|---|---|---|---|---|
| RF-01 | Exibir na home cidade, UF, taxa de entrega, prazo e horários de funcionamento. | Must | RN-04, RN-27 | `GET /api/v1/store/public` |
| RF-02 | Listar todos os produtos ativos, com `disponivel: true/false`, preço, imagem e categorias. | Must | RN-11, RN-12, RN-30 | `GET /api/v1/products` |
| RF-03 | Buscar produtos por nome e filtrar por categoria, incluindo esgotados. | Must | RN-11 | `GET /api/v1/products?q=&category=` |
| RF-04 | Exibir detalhe do produto com nome, descrição, ingredientes, preço, categorias, disponibilidade e selo “Esgotado”. | Must | RN-11, RN-30 | `GET /api/v1/products/{slug}` |
| RF-05 | Permitir adicionar, alterar quantidade e remover itens do carrinho, respeitando o estoque disponível. | Must | RN-12, RN-13 | `carrinho.html` + localStorage |
| RF-06 | Validar CEP via ViaCEP, comparar IBGE e retornar taxa/prazo ou erro. | Must | RN-01, RN-02, RN-03, RN-04 | `GET /api/v1/delivery/cep/{cep}` |
| RF-07 | Listar slots de 30 minutos disponíveis, respeitando horário, antecedência, bloqueios e reservas. | Must | RN-06 a RN-10 | `GET /api/v1/delivery/slots` |
| RF-08 | Revalidar CEP/IBGE, estoque, cupom e slot antes de criar o pedido. | Must | RN-01 a RN-13, RN-21 a RN-23 | `POST /api/v1/checkout/preview` |
| RF-09 | Aplicar cupom de desconto percentual ou de valor fixo. | Must | RN-21, RN-22 | `POST /api/v1/checkout/preview` |
| RF-10 | Criar pedido com status `aguardando_pagamento`, snapshot de entrega, itens e instruções PIX. | Must | RN-05, RN-13, RN-16, RN-19 | `POST /api/v1/orders` |
| RF-11 | Exibir página de pedido com número, resumo, status, PIX e link de WhatsApp. | Must | RN-18, RN-19 | `pedido.html` |
| RF-12 | Consultar status por número do pedido + e-mail, com histórico em pt-BR. | Must | RN-24 | `POST /api/v1/orders/lookup` |
| RF-13 | Exibir página de privacidade com dados coletados, finalidade, retenção e contato. | Should | RNF-10 | `privacidade.html` |
| RF-14 | Exibir página 404 amigável com links de retorno. | Should | — | `404.html` |

### 7.2 Administração

| ID | Requisito | Prioridade | Regras | Endpoint/Interface |
|---|---|---|---|---|
| RF-15 | Autenticar administrador com e-mail e senha, sessão segura e logout. | Must | RN-25 | `POST /api/v1/admin/login`, `POST /api/v1/admin/logout` |
| RF-16 | Exibir dashboard com pedidos do dia, pedidos pendentes, produtos esgotados e aviso de configuração de PIX/WhatsApp. | Must | RN-25 | `GET /api/v1/admin/dashboard` |
| RF-17 | CRUD de produtos com nome, descrição, ingredientes, preço, estoque, categorias, imagem e `is_active`. | Must | RN-11, RN-30, RN-31 | `/api/v1/admin/products` |
| RF-18 | Ajustar estoque com registro de movimento (`reposicao`, `ajuste`). | Must | RN-12, RN-13, RN-15 | `PATCH /api/v1/admin/products/{id}/stock` |
| RF-19 | Listar pedidos com filtros por status, data e cliente, com valores em pt-BR. | Must | RN-16, RN-32 | `GET /api/v1/admin/orders` |
| RF-20 | Visualizar detalhe do pedido, itens, cliente, entrega, pagamento e histórico. | Must | RN-05, RN-24 | `GET /api/v1/admin/orders/{id}` |
| RF-21 | Confirmar PIX manualmente, mudando pagamento para `aprovado` e pedido para `pago`. | Must | RN-14, RN-18 | `PATCH /api/v1/admin/orders/{id}/confirm-payment` |
| RF-22 | Avançar status do pedido: `em_preparo`, `pronto_para_entrega`, `saiu_para_entrega`, `entregue`. | Must | RN-17 | `PATCH /api/v1/admin/orders/{id}/status` |
| RF-23 | Cancelar pedido com motivo `cancelado_pelo_admin`, liberando estoque, slot e cupom. | Must | RN-15, RN-20 | `PATCH /api/v1/admin/orders/{id}/cancel` |
| RF-24 | CRUD de cupons com tipo, valor, mínimo, vigência, limite de usos e ativo/inativo. | Must | RN-21, RN-22 | `/api/v1/admin/coupons` |
| RF-25 | Visualizar agenda, bloquear e desbloquear slots manualmente. | Must | RN-06 a RN-10 | `GET/PATCH /api/v1/admin/delivery-slots` |
| RF-26 | Editar cidade, UF, IBGE, taxa, prazo, PIX, WhatsApp, expiração e regras. | Must | RN-01, RN-04, RN-26 | `GET/PUT /api/v1/admin/settings` |
| RF-27 | Editar horário de funcionamento por dia da semana e regenerar slots futuros. | Must | RN-10, RN-27 | `GET/PUT /api/v1/admin/business-hours` |
| RF-28 | Exibir aviso “Configure os dados reais de PIX e WhatsApp antes de publicar.” | Must | RN-32 | `painel.html` |
| RF-29 | Proteger todas as rotas administrativas por autenticação e autorização. | Must | RN-25 | Middleware de auth |

### 7.3 Transversais

| ID | Requisito | Prioridade | Regras |
|---|---|---|---|
| RF-30 | Persistir e exibir status em pt-BR em pedidos, pagamentos, cupons, cancelamentos, estoque e papel do admin. | Must | RN-16 a RN-20, RN-32 |
| RF-31 | Registrar histórico de mudanças de status com data, ator e observação. | Must | RN-16 a RN-20 |
| RF-32 | Registrar movimentos de estoque com tipo, quantidade, saldo posterior e vínculo com pedido/admin. | Must | RN-12 a RN-15 |
| RF-33 | Garantir concorrência segura para último item, mesmo slot e limite de cupom. | Must | RN-07, RN-13, RN-22 |
| RF-34 | Expirar automaticamente pedidos `aguardando_pagamento` vencidos. | Must | RN-19 |
| RF-35 | Seed com 5 produtos, 4 categorias, 1 esgotado e configuração inicial de Araucária/PR. | Must | RN-01, RN-11, RN-27 |
| RF-36 | Exibir imagens dos produtos em WebP 800×800, com fallback CSS em caso de falha. | Should | RNF-01, RNF-04 |
| RF-37 | Exibir o nome da loja e os dados de contato configurados. | Must | RN-04 |

---

## 8. Requisitos não funcionais

| ID | Categoria | Requisito | Critério verificável |
|---|---|---|---|
| RNF-01 | Simplicidade | Front-end em HTML, CSS e JavaScript puros, sem framework, build, bundler ou biblioteca de UI. | Nenhuma dependência de front-end no `package.json`; arquivos servidos diretamente. |
| RNF-02 | Responsividade | Layout funcional de 320 px a 1920 px, com CSS Grid/Flexbox. | Teste manual em 320, 768 e 1440 px; sem rolagem horizontal. |
| RNF-03 | Acessibilidade | Labels associados, foco visível, contraste mínimo 4.5:1, alt text, navegação por teclado e mensagens de erro inline. | axe sem violações críticas/sérias na jornada principal; navegação por Tab completa. |
| RNF-04 | Performance | Imagens WebP 800×800, `loading="lazy"` fora da primeira dobra, CSS/JS enxutos. | Lighthouse ≥ 90 em performance e acessibilidade; LCP < 2,5 s; CLS < 0,1. |
| RNF-05 | Segurança | Senhas com hash bcrypt/argon2, consultas parametrizadas, validação server-side, HTTPS, segredos em variáveis de ambiente, cookies `HttpOnly`/`SameSite`, proteção CSRF no admin. | Revisão de código e testes de autorização; nenhum segredo versionado. |
| RNF-06 | Resiliência | Timeout e tratamento de falha do ViaCEP; mensagem clara para tentar novamente. | Teste com ViaCEP indisponível retorna `SERVICO_CEP_INDISPONIVEL` em até 5 s. |
| RNF-07 | Integridade | Operações de pedido, estoque, slot e cupom em transação ACID. | Testes de concorrência sem saldo negativo, slot duplicado ou cupom acima do limite. |
| RNF-08 | Manutenibilidade | Back-end em Flask com MVC, API REST versionada, tabelas/colunas em inglês e domínio em pt-BR. | Estrutura de pastas e código revisáveis; endpoints documentados. |
| RNF-09 | Compatibilidade | Chrome, Firefox, Edge e Safari atuais; layout mobile-first. | Teste manual nos navegadores; sem APIs experimentais. |
| RNF-10 | Privacidade/LGPD | Coletar apenas dados necessários; política de privacidade; acesso restrito ao admin; retenção definida. | Página `privacidade.html`; dados não expostos em consultas públicas. |
| RNF-11 | Observabilidade | Logs estruturados sem dados sensíveis; registrar erros de integração e transições. | Logs de requisição, erro e transição; sem senha, cartão ou chave PIX em log. |
| RNF-12 | Testabilidade | Testes automatizados com pytest, Playwright, axe e Lighthouse; banco de teste isolado. | Suíte executável em CI/local; evidências versionadas. |
| RNF-13 | Deploy | Front-end na Vercel, back-end no Railway, PostgreSQL no Supabase; configuração por variáveis de ambiente. | Deploy reproduzível com guia e checklist. |
| RNF-14 | Idioma/Formatação | Interface, mensagens e relatórios em pt-BR; valores em `R$`; datas em `dd/mm/aaaa`; fuso `America/Sao_Paulo`. | Revisão textual; testes de formatação. |
| RNF-15 | SEO básico | Títulos, meta description, HTML semântico, URLs amigáveis e página 404. | Inspeção e Lighthouse SEO ≥ 90. |

---

## 9. Casos de uso

### 9.1 Visão geral

| ID | Caso de uso | Atores | Requisitos |
|---|---|---|---|
| UC-01 | Visualizar vitrine | Cliente | RF-01, RF-02, RF-36 |
| UC-02 | Buscar e filtrar produtos | Cliente | RF-03 |
| UC-03 | Visualizar detalhe do produto | Cliente | RF-04 |
| UC-04 | Gerenciar carrinho | Cliente | RF-05 |
| UC-05 | Validar CEP e área de entrega | Cliente, ViaCEP | RF-06, RF-31 |
| UC-06 | Consultar slots de entrega | Cliente | RF-07 |
| UC-07 | Aplicar cupom | Cliente | RF-09 |
| UC-08 | Finalizar pedido com PIX | Cliente | RF-08, RF-10, RF-11 |
| UC-09 | Consultar status do pedido | Cliente | RF-12 |
| UC-10 | Autenticar no admin | Administrador | RF-15, RF-29 |
| UC-11 | Gerenciar produtos | Administrador | RF-17 |
| UC-12 | Ajustar estoque | Administrador | RF-18 |
| UC-13 | Gerenciar pedidos e confirmar PIX | Administrador | RF-19 a RF-23 |
| UC-14 | Gerenciar cupons | Administrador | RF-24 |
| UC-15 | Gerenciar agenda e slots | Administrador | RF-25 |
| UC-16 | Configurar loja e entrega | Administrador | RF-26 |
| UC-17 | Configurar horários | Administrador | RF-27 |
| UC-18 | Visualizar dashboard | Administrador | RF-16, RF-28 |
| UC-19 | Expirar pedidos | Job de expiração | RF-34 |
| UC-20 | Gerar slots | Sistema/Administrador | RF-07, RF-25, RF-27 |

### 9.2 UC-05 — Validar CEP e área de entrega

**Ator principal:** Cliente  
**Atores secundários:** ViaCEP, backend  
**Pré-condições:** o cliente informou um CEP com 8 dígitos no checkout.  
**Pós-condições:** o endereço é aceito com taxa/prazo, ou o cliente recebe um erro em pt-BR.

**Fluxo principal:**

1. O cliente digita o CEP e sai do campo.
2. O front-end envia `GET /api/v1/delivery/cep/{cep}`.
3. O backend normaliza o CEP para 8 dígitos.
4. O backend consulta o ViaCEP.
5. O ViaCEP retorna `ibge`, `localidade` e `uf`.
6. O backend compara o `ibge` com `store_settings.ibge_code`.
7. Se igual, o backend retorna cidade, UF, IBGE, taxa e prazo.
8. O front-end preenche cidade/UF, exibe a taxa e o prazo e libera o endereço.

**Fluxos alternativos:**

- **5a. CEP inválido:** retorna `400` com `CEP_INVALIDO`.
- **5b. CEP não encontrado:** retorna `404` com `CEP_NAO_ENCONTRADO`.
- **5c. ViaCEP indisponível/timeout:** retorna `503` com `SERVICO_CEP_INDISPONIVEL` e mensagem para tentar novamente.
- **6a. IBGE diferente:** retorna `422` com `ENDERECO_NAO_ATENDIDO` e a mensagem “No momento realizamos entregas apenas em Araucária/PR.”.
- **6b. IBGE igual, mas cidade/UF divergentes:** o backend confia no IBGE e retorna os dados do ViaCEP; divergência é registrada em log.

**Regras:** RN-01, RN-02, RN-03, RN-04.

### 9.3 UC-08 — Finalizar pedido com PIX

**Atores:** Cliente, backend, banco de dados, WhatsApp (externo).  
**Pré-condições:** carrinho válido, CEP aceito, slot escolhido e dados do cliente preenchidos.  
**Pós-condições:** pedido criado com status `aguardando_pagamento`, estoque reservado, slot reservado, cupom contabilizado e instruções PIX exibidas.

**Fluxo principal:**

1. O cliente revisa o resumo na página única de checkout.
2. O front-end chama `POST /api/v1/checkout/preview`.
3. O backend revalida CEP/IBGE, itens, estoque, cupom e slot.
4. O backend retorna subtotal, desconto, taxa, total, prazo e instruções PIX.
5. O cliente confirma o pedido.
6. O backend abre uma transação e reserva estoque, slot e cupom.
7. O backend cria o pedido com snapshot de entrega e status `aguardando_pagamento`.
8. O backend cria os itens e o histórico inicial.
9. O backend retorna número do pedido, status, PIX e link de WhatsApp.
10. O front-end redireciona para `pedido.html?numero=...`.

**Fluxos alternativos:**

- **3a. CEP fora da área:** retorna `ENDERECO_NAO_ATENDIDO`; nada é reservado.
- **3b. Produto esgotado:** retorna `PRODUTO_INDISPONIVEL`; nada é reservado.
- **3c. Estoque insuficiente:** retorna `ESTOQUE_INSUFICIENTE`; nada é reservado.
- **3d. Slot ocupado/bloqueado:** retorna `SLOT_INDISPONIVEL`; nada é reservado.
- **3e. Cupom inválido/expirado/limite atingido:** retorna `CUPOM_INVALIDO`; nada é reservado.
- **6a. Conflito de concorrência:** a transação é revertida e o backend retorna o código correspondente; o cliente pode tentar outro slot/quantidade.

**Regras:** RN-01 a RN-05, RN-07, RN-12 a RN-22, RN-28, RN-29.

### 9.4 UC-13 — Confirmar PIX manualmente

**Ator:** Administrador.  
**Pré-condições:** pedido `aguardando_pagamento`, pagamento `pendente`, comprovante recebido pelo WhatsApp.  
**Pós-condições:** pedido `pago`, pagamento `aprovado`, venda registrada no estoque, histórico atualizado.

**Fluxo principal:**

1. O admin localiza o pedido no painel.
2. O admin confere o comprovante recebido.
3. O admin clica em “Confirmar pagamento”.
4. O backend valida a transição `aguardando_pagamento` → `pago` e `pendente` → `aprovado`.
5. O backend registra a venda no estoque e consome a reserva.
6. O backend grava o histórico com ator `administrador`.
7. O painel exibe “Pagamento confirmado”.

**Fluxos alternativos:**

- **4a. Pedido expirado/cancelado:** retorna `TRANSICAO_INVALIDA` e orienta a criar novo pedido.
- **4b. Pagamento já aprovado:** retorna `TRANSICAO_INVALIDA` (idempotência controlada).
- **4c. Falha de estoque:** a transação é revertida; o admin é orientado a ajustar o estoque.

### 9.5 UC-16 — Configurar loja e entrega

**Ator:** Administrador.  
**Pré-condições:** admin autenticado.  
**Pós-condições:** configurações salvas e refletidas em `GET /api/v1/store/public`.

**Fluxo principal:**

1. O admin acessa `admin/configuracoes.html`.
2. O sistema carrega cidade, UF, IBGE, taxa, prazo, PIX, WhatsApp, expiração, antecedência e pedido mínimo.
3. O admin altera os campos.
4. O backend valida: IBGE com 7 dígitos, taxa ≥ 0, prazo > 0, expiração > 0, mínima ≥ 0, máxima > mínima, horários coerentes.
5. O backend salva em `store_settings`.
6. Se o horário de funcionamento mudou, o backend regenera slots futuros não reservados.
7. O sistema exibe confirmação e o novo resumo.

**Fluxos alternativos:**

- **4a. IBGE inválido:** retorna `CONFIGURACAO_INVALIDA` com detalhe do campo.
- **4b. Taxa negativa:** retorna `CONFIGURACAO_INVALIDA`.
- **4c. Horário inválido:** retorna `CONFIGURACAO_INVALIDA`.
- **4d. Falha ao regenerar slots:** a configuração é salva, mas o admin recebe aviso para revisar a agenda.

---

## 10. Domínios e valores em português do Brasil

### 10.1 Status do pedido

| Valor na API/banco | Texto na tela | Descrição | Próximos permitidos |
|---|---|---|---|
| `aguardando_pagamento` | Aguardando pagamento | Pedido criado, PIX ainda não confirmado. | `pago`, `cancelado` |
| `pago` | Pagamento confirmado | PIX confirmado pelo admin. | `em_preparo`, `cancelado` |
| `em_preparo` | Em preparo | Cozinha preparando o pedido. | `pronto_para_entrega`, `cancelado` |
| `pronto_para_entrega` | Pronto para entrega | Pedido embalado e aguardando saída. | `saiu_para_entrega`, `cancelado` |
| `saiu_para_entrega` | Saiu para entrega | Pedido em rota. | `entregue` |
| `entregue` | Entregue | Pedido concluído. | — |
| `cancelado` | Cancelado | Pedido cancelado por expiração ou pelo admin. | — |

### 10.2 Status do pagamento

| Valor | Texto | Descrição | Próximos permitidos |
|---|---|---|---|
| `pendente` | Pendente | Aguardando confirmação do PIX. | `aprovado`, `cancelado` |
| `aprovado` | Aprovado | PIX confirmado. | `reembolsado` |
| `cancelado` | Cancelado | Pagamento não realizado ou pedido cancelado antes do pagamento. | — |
| `reembolsado` | Reembolsado | Pedido pago e posteriormente cancelado. | — |

### 10.3 Outros domínios

| Campo | Valores | Observação |
|---|---|---|
| Tipo de cupom | `percentual`, `valor_fixo` | Percentual de 0 a 100; valor fixo em reais. |
| Motivo de cancelamento | `expirado`, `cancelado_pelo_admin` | Obrigatório quando o pedido está `cancelado`. |
| Movimento de estoque | `reserva`, `venda`, `liberacao_reserva`, `reposicao`, `ajuste`, `devolucao` | `reserva`, `venda`, `liberacao_reserva` e `devolucao` vinculam-se a um pedido. |
| Papel do admin | `administrador` | Único papel no MVP. |
| Ator do histórico | `cliente`, `sistema`, `administrador` | Registra quem mudou o status. |
| Estado derivado do slot | Disponível, Reservado, Bloqueado, Passado | Não persistido; calculado pela API. |

### 10.4 Rótulos de interface

- `aguardando_pagamento` → **Aguardando pagamento**
- `pago` → **Pagamento confirmado**
- `em_preparo` → **Em preparo**
- `pronto_para_entrega` → **Pronto para entrega**
- `saiu_para_entrega` → **Saiu para entrega**
- `entregue` → **Entregue**
- `cancelado` → **Cancelado**
- `pendente` → **Pendente**
- `aprovado` → **Aprovado**
- `cancelado` (pagamento) → **Cancelado**
- `reembolsado` → **Reembolsado**

---

## 11. Catálogo de erros

Formato padrão:

```json
{
  "error": {
    "code": "ENDERECO_NAO_ATENDIDO",
    "message": "No momento realizamos entregas apenas em Araucária/PR.",
    "details": []
  }
}
```

| Código | HTTP | Mensagem padrão | Quando ocorre |
|---|---|---|---|
| `CEP_INVALIDO` | 400 | Informe um CEP válido com 8 dígitos. | CEP malformado. |
| `CEP_NAO_ENCONTRADO` | 404 | CEP não encontrado. Confira os números e tente novamente. | ViaCEP sem resultado. |
| `SERVICO_CEP_INDISPONIVEL` | 503 | Não foi possível consultar o CEP agora. Tente novamente em instantes. | Timeout/erro do ViaCEP. |
| `ENDERECO_NAO_ATENDIDO` | 422 | No momento realizamos entregas apenas em Araucária/PR. | IBGE diferente de `4101804`. |
| `SLOT_INDISPONIVEL` | 409 | O horário escolhido não está mais disponível. Escolha outro. | Slot ocupado, bloqueado, fora do horário ou antecedência inválida. |
| `PRODUTO_INDISPONIVEL` | 409 | Este produto está esgotado no momento. | Produto ativo com estoque 0 ou inativo. |
| `ESTOQUE_INSUFICIENTE` | 409 | A quantidade solicitada não está disponível. | Quantidade maior que o saldo. |
| `CUPOM_INVALIDO` | 422 | Cupom inválido ou expirado. | Código inexistente, inativo, fora da vigência ou abaixo do mínimo. |
| `CUPOM_ESGOTADO` | 409 | Este cupom atingiu o limite de usos. | `used_count >= max_uses`. |
| `PEDIDO_MINIMO_NAO_ATINGIDO` | 422 | O valor mínimo para entrega não foi atingido. | Subtotal abaixo de `min_order_cents`. |
| `PEDIDO_NAO_ENCONTRADO` | 404 | Pedido não encontrado. Confira o número e o e-mail. | Consulta sem correspondência. |
| `PEDIDO_EXPIRADO` | 409 | Este pedido expirou. Faça um novo pedido. | Ação em pedido expirado. |
| `TRANSICAO_INVALIDA` | 409 | Esta mudança de status não é permitida. | Transição fora da máquina de estados. |
| `CREDENCIAIS_INVALIDAS` | 401 | E-mail ou senha incorretos. | Login inválido. |
| `NAO_AUTORIZADO` | 401 | Faça login para continuar. | Sessão ausente/expirada. |
| `ACESSO_NEGADO` | 403 | Você não tem permissão para esta ação. | Papel diferente de `administrador`. |
| `DADOS_INVALIDOS` | 400 | Verifique os dados informados. | Validação de formulário. |
| `CONFIGURACAO_INVALIDA` | 422 | Revise as configurações da loja. | IBGE, taxa, prazo ou horário inválidos. |
| `SERVICO_INDISPONIVEL` | 503 | Serviço temporariamente indisponível. Tente novamente. | Falha interna inesperada. |

---

## 12. Contratos de API

### 12.1 Endpoints públicos

| Método | Rota | Descrição | Auth |
|---|---|---|---|
| GET | `/api/v1/store/public` | Cidade, UF, taxa, prazo e horários. | Não |
| GET | `/api/v1/products` | Produtos ativos com `disponivel`. | Não |
| GET | `/api/v1/products/{slug}` | Detalhe do produto e selo de esgotado. | Não |
| GET | `/api/v1/delivery/cep/{cep}` | Consulta ViaCEP, valida IBGE e retorna taxa/prazo. | Não |
| GET | `/api/v1/delivery/slots` | Slots de 30 min, 1 por slot. | Não |
| POST | `/api/v1/checkout/preview` | Revalida CEP/IBGE, estoque, cupom e slot. | Não |
| POST | `/api/v1/orders` | Cria pedido `aguardando_pagamento` com PIX. | Não |
| POST | `/api/v1/orders/lookup` | Consulta status por número + e-mail. | Não |

### 12.2 Endpoints administrativos

| Método | Rota | Descrição | Auth |
|---|---|---|---|
| POST | `/api/v1/admin/login` | Login do admin. | Não |
| POST | `/api/v1/admin/logout` | Logout. | Admin |
| GET | `/api/v1/admin/dashboard` | Indicadores e aviso de configuração. | Admin |
| GET/PUT | `/api/v1/admin/settings` | Configurações da loja e entrega. | Admin |
| GET/PUT | `/api/v1/admin/business-hours` | Horário por dia da semana. | Admin |
| CRUD | `/api/v1/admin/products` | Produtos e upload de imagem. | Admin |
| PATCH | `/api/v1/admin/products/{id}/stock` | Ajuste de estoque. | Admin |
| GET | `/api/v1/admin/orders` | Pedidos com status em pt-BR. | Admin |
| GET | `/api/v1/admin/orders/{id}` | Detalhe do pedido. | Admin |
| PATCH | `/api/v1/admin/orders/{id}/confirm-payment` | Confirma PIX manualmente. | Admin |
| PATCH | `/api/v1/admin/orders/{id}/status` | Avança status. | Admin |
| PATCH | `/api/v1/admin/orders/{id}/cancel` | Cancela e libera reservas. | Admin |
| CRUD | `/api/v1/admin/coupons` | Cupons. | Admin |
| GET/PATCH | `/api/v1/admin/delivery-slots` | Agenda e bloqueio. | Admin |
| DELETE | `/api/v1/admin/delivery-zones` | **Removido** — não existe mais zona. | — |

### 12.3 Exemplos

**GET `/api/v1/store/public`**

```json
{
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
  "business_hours": [
    { "weekday": 0, "label": "Domingo", "is_open": false, "open_time": null, "close_time": null },
    { "weekday": 1, "label": "Segunda-feira", "is_open": true, "open_time": "09:00", "close_time": "18:00" }
  ]
}
```

**GET `/api/v1/delivery/cep/83702-000`**

```json
{
  "cep": "83702000",
  "ibge_code": "4101804",
  "city": "Araucária",
  "state": "PR",
  "delivery_fee_cents": 800,
  "delivery_estimated_minutes": 60,
  "attended": true
}
```

**POST `/api/v1/checkout/preview`**

```json
{
  "cep": "83702-000",
  "items": [
    { "product_id": "11111111-1111-4111-8111-111111111101", "quantity": 2 }
  ],
  "coupon_code": "BEMVINDO10",
  "delivery_date": "2026-12-01",
  "delivery_start_time": "10:00"
}
```

Resposta:

```json
{
  "subtotal_cents": 2000,
  "discount_cents": 200,
  "delivery_fee_cents": 800,
  "total_cents": 2600,
  "delivery_estimated_minutes": 60,
  "coupon": { "code": "BEMVINDO10", "type": "percentual", "value": 10 },
  "slot": { "date": "2026-12-01", "start_time": "10:00", "end_time": "10:30" },
  "pix": {
    "key": "chave-pix-exemplo@exemplo.com",
    "holder": "Sara Ribeiro de Lima Mendes Pinto",
    "whatsapp": "5541999999999"
  }
}
```

> Contratos completos, com todos os campos, validações e códigos de erro, estão em [`contratos-api.md`](contratos-api.md).

---

## 13. Modelo de dados

### 13.1 Tabelas finais (12)

| # | Tabela | Finalidade |
|---|---|---|
| 1 | `categories` | Categorias do catálogo (Tradicional, Premium, Vegano, Sem Glúten). |
| 2 | `products` | Produtos, preço, estoque, reserva, disponibilidade e imagem. |
| 3 | `product_categories` | Associação N:N entre produtos e categorias. |
| 4 | `coupons` | Cupons percentuais ou de valor fixo, vigência e limite de usos. |
| 5 | `business_hours` | Horário de funcionamento por dia da semana. |
| 6 | `store_settings` | Configuração singleton da loja: cidade, UF, IBGE, taxa, prazo, PIX, WhatsApp e regras. |
| 7 | `delivery_slots` | Slots de 30 minutos, capacidade 1, bloqueio e pedido reservado. |
| 8 | `orders` | Pedido, cliente, endereço, snapshot de entrega, valores, status e PIX. |
| 9 | `order_items` | Itens do pedido com snapshot de nome e preço. |
| 10 | `order_status_history` | Histórico de transições de status. |
| 11 | `inventory_movements` | Movimentos de estoque (reserva, venda, liberação, reposição, ajuste, devolução). |
| 12 | `admin_users` | Usuários administradores. |

### 13.2 Remoções e alterações

- **Removida:** `delivery_zones`.
- **`orders`:** remove `delivery_zone_id`; adiciona `delivery_ibge_code`, `delivery_city`, `delivery_state`, `delivery_fee_cents`, `delivery_estimated_minutes`.
- **`products`:** estoque zero permanece visível; `available_quantity` é coluna gerada; `is_active` controla a vitrine.
- **`delivery_slots`:** capacidade 1 e índice único parcial para o pedido reservado.
- **`business_hours`:** editável no admin; padrão seg–sáb 09:00–18:00.
- **Demais tabelas:** mantidas, com status em pt-BR.

### 13.3 Snapshot do pedido

O pedido guarda:

- `delivery_cep`, `delivery_ibge_code`, `delivery_city`, `delivery_state`;
- `delivery_fee_cents`, `delivery_estimated_minutes`;
- `delivery_date`, `delivery_start_time`, `delivery_end_time`;
- `coupon_code` e `discount_cents`;
- `product_name` e `unit_price_cents` em `order_items`.

Assim, alterações futuras em configurações, produtos ou cupons não alteram o histórico.

---

## 14. Critérios de aceitação

### 14.1 Entrega e IBGE

**CA-ENT-01 — CEP de Araucária é aceito**

```gherkin
Dado que a loja está configurada para Araucária/PR com IBGE 4101804
Quando o cliente informa o CEP 83702-000
Então o backend consulta o ViaCEP
E retorna cidade "Araucária", UF "PR", IBGE "4101804"
E aplica a taxa fixa e o prazo configurados
E aceita o endereço
```

**CA-ENT-02 — CEP de outra cidade é recusado**

```gherkin
Dado que a loja entrega apenas em Araucária/PR
Quando o cliente informa um CEP de outra cidade
Então o backend retorna HTTP 422
E o código ENDERECO_NAO_ATENDIDO
E a mensagem "No momento realizamos entregas apenas em Araucária/PR."
```

**CA-ENT-03 — CEP inválido**

```gherkin
Quando o cliente informa um CEP com menos de 8 dígitos ou com letras
Então o backend retorna CEP_INVALIDO
E não consulta o ViaCEP
```

**CA-ENT-04 — ViaCEP indisponível**

```gherkin
Dado que o ViaCEP está fora do ar ou demora mais que o timeout
Quando o cliente consulta um CEP
Então o backend retorna SERVICO_CEP_INDISPONIVEL
E a mensagem orienta a tentar novamente
E não há preenchimento manual alternativo
```

**CA-ENT-05 — Mudança de cidade/IBGE no admin**

```gherkin
Dado que o admin altera a cidade e o IBGE em store_settings
Quando um novo CEP da nova cidade é consultado
Então ele passa a ser aceito
E pedidos antigos mantêm o snapshot de cidade, UF, IBGE, taxa e prazo
```

**CA-ENT-06 — Taxa e prazo**

```gherkin
Dado que a taxa é R$ 8,00 e o prazo é 60 minutos
Quando o pedido é criado
Então o pedido grava delivery_fee_cents = 800
E delivery_estimated_minutes = 60
E o total inclui a taxa uma única vez
```

**CA-ENT-07 — Configuração pública**

```gherkin
Quando o front-end chama GET /api/v1/store/public
Então a resposta reflete cidade, UF, IBGE, taxa, prazo e horários salvos pelo admin
```

### 14.2 Estoque zero

**CA-ESG-01 — Vitrine**

```gherkin
Dado um produto ativo com available_quantity = 0
Quando a vitrine é carregada
Então o produto aparece na lista
E recebe o selo "Esgotado"
E o botão "Adicionar ao carrinho" está desabilitado
```

**CA-ESG-02 — Detalhe**

```gherkin
Dado um produto esgotado
Quando o cliente abre o detalhe
Então a página exibe "Esgotado"
E o botão de compra está desabilitado
```

**CA-ESG-03 — Bloqueio no backend**

```gherkin
Dado um produto esgotado
Quando o cliente tenta criar um pedido por requisição direta
Então o backend retorna PRODUTO_INDISPONIVEL
E nenhum estoque é reservado
```

**CA-ESG-04 — Reposição**

```gherkin
Dado um produto esgotado
Quando o admin repõe o estoque
Então o produto passa a ter available_quantity > 0
E a próxima consulta o retorna como disponivel: true
```

**CA-ESG-05 — Reserva**

```gherkin
Dado um produto com 2 unidades disponíveis
Quando uma reserva de 1 unidade é criada
Então available_quantity passa a 1
E o produto continua visível
```

### 14.3 Status em pt-BR

**CA-STA-01 — Nascimento do pedido**

```gherkin
Quando um pedido é criado
Então o status é "aguardando_pagamento"
E o pagamento é "pendente"
E o histórico registra a criação
```

**CA-STA-02 — Confirmação de PIX**

```gherkin
Dado um pedido "aguardando_pagamento" com pagamento "pendente"
Quando o admin confirma o PIX
Então o pedido passa para "pago"
E o pagamento passa para "aprovado"
E uma venda é registrada no estoque
```

**CA-STA-03 — Transições válidas**

```gherkin
Dado um pedido "pago"
Quando o admin altera para "em_preparo"
Então a transição é aceita
E o histórico registra a mudança
```

**CA-STA-04 — Transições inválidas**

```gherkin
Dado um pedido "entregue"
Quando o admin tenta alterar para "em_preparo"
Então o backend retorna TRANSICAO_INVALIDA
E o status permanece "entregue"
```

**CA-STA-05 — Expiração**

```gherkin
Dado um pedido "aguardando_pagamento" com expires_at no passado
Quando o job de expiração executa
Então o pedido passa para "cancelado" com motivo "expirado"
E o pagamento passa para "cancelado"
E o estoque, o slot e o cupom são liberados
```

**CA-STA-06 — Consulta de status**

```gherkin
Quando o cliente informa número do pedido e e-mail corretos
Então a API retorna o status em pt-BR
E o histórico de status
E não retorna dados de outros pedidos
```

### 14.4 Administração

**CA-ADM-01 — Atualização de configurações**

```gherkin
Dado o admin autenticado
Quando ele salva cidade, UF, IBGE, taxa, prazo, PIX e WhatsApp
Então os valores são persistidos
E GET /api/v1/store/public reflete a mudança
```

**CA-ADM-02 — Validações**

```gherkin
Quando o admin informa IBGE com menos de 7 dígitos
Então o backend retorna CONFIGURACAO_INVALIDA
Quando informa taxa negativa
Então o backend retorna CONFIGURACAO_INVALIDA
Quando informa horário de fechamento anterior à abertura
Então o backend retorna CONFIGURACAO_INVALIDA
```

**CA-ADM-03 — Autorização**

```gherkin
Quando uma requisição administrativa é feita sem sessão válida
Então o backend retorna NAO_AUTORIZADO
Quando é feita por usuário sem papel administrador
Então o backend retorna ACESSO_NEGADO
```

**CA-ADM-04 — Horários e slots**

```gherkin
Dado que o admin altera o horário de segunda para 10:00–17:00
Quando salva a configuração
Então os slots futuros não reservados de segunda são regenerados
E os slots com pedido são preservados
```

### 14.5 Concorrência e fluxo

**CA-CON-01 — Último item**

```gherkin
Dado um produto com 1 unidade disponível
Quando dois clientes tentam comprar ao mesmo tempo
Então apenas um pedido é criado
E o outro recebe PRODUTO_INDISPONIVEL ou ESTOQUE_INSUFICIENTE
E o estoque nunca fica negativo
```

**CA-CON-02 — Mesmo slot**

```gherkin
Dado um slot livre
Quando dois clientes tentam reservar o mesmo slot ao mesmo tempo
Então apenas um pedido é criado
E o outro recebe SLOT_INDISPONIVEL
```

**CA-CON-03 — Limite de cupom**

```gherkin
Dado um cupom com limite de 1 uso
Quando dois clientes tentam usá-lo ao mesmo tempo
Então apenas um pedido é criado com o cupom
E o outro recebe CUPOM_ESGOTADO
```

**CA-E2E-01 — Jornada completa**

```gherkin
Dado um cliente na home
Quando ele escolhe um produto, adiciona ao carrinho, informa CEP de Araucária,
escolhe um slot, aplica um cupom e finaliza com PIX
Então o pedido é criado com status "aguardando_pagamento"
E o admin confirma o PIX
E o status passa por "pago", "em_preparo", "pronto_para_entrega", "saiu_para_entrega" e "entregue"
E o cliente acompanha tudo pela consulta de status
```

### 14.6 Acessibilidade e performance

**CA-ACE-01 — axe**

```gherkin
Quando a jornada principal é analisada com axe
Então não há violações críticas ou sérias
E todos os campos têm label
E o foco é visível
E as imagens têm alt text
```

**CA-PER-01 — Lighthouse**

```gherkin
Quando a home e o checkout são analisados com Lighthouse
Então performance ≥ 90
E acessibilidade ≥ 90
E boas práticas ≥ 90
E SEO ≥ 90
```

---

## 15. Rastreabilidade

A matriz completa está em [`matriz-rastreabilidade.md`](matriz-rastreabilidade.md). Ela relaciona:

- histórias do PIT 1;
- requisitos revisados;
- casos de uso;
- tabelas;
- endpoints;
- critérios de aceitação;
- evidências previstas.

---

## 16. Premissas, restrições e riscos

### 16.1 Premissas

- A loja opera em cidade única: Araucária/PR.
- O ViaCEP está disponível na maior parte do tempo; falhas são tratadas com mensagem e nova tentativa.
- O pagamento é PIX manual; o admin confirma após receber o comprovante.
- O cliente não cria conta; o checkout é de convidado.
- O admin é o único papel autenticado.
- O catálogo demonstrativo tem 5 produtos e 1 esgotado.
- O front-end é estático e consome a API REST.

### 16.2 Restrições

- Sem framework, build ou bibliotecas de UI no front-end.
- Sem cálculo de distância ou tabela de zonas.
- Sem preenchimento manual de endereço quando o ViaCEP falha.
- Sem gateway de pagamento.
- Sem scans de segurança automatizados no plano de evidências.
- Nomes de tabelas e colunas em inglês; valores de domínio em pt-BR.
- Valores monetários em centavos.
- Fuso `America/Sao_Paulo`.

### 16.3 Riscos

| Risco | Impacto | Mitigação |
|---|---|---|
| ViaCEP indisponível | Cliente não conclui o checkout. | Timeout curto, mensagem clara e nova tentativa; logs. |
| Concorrência no último item | Venda acima do estoque. | Reserva atômica com `UPDATE ... WHERE available >= qty`; transação. |
| Concorrência no mesmo slot | Dois pedidos no mesmo horário. | Índice único parcial e transação. |
| Limite de cupom | Uso acima do permitido. | `UPDATE` condicional atômico. |
| Mudança de configuração | Pedidos antigos mudarem. | Snapshot no pedido. |
| Erro de IBGE | Cliente fora da área receber pedido. | Validação no backend no preview e na criação. |
| Imagem ausente | Layout quebrado. | Fallback CSS e `alt`. |
| Expiração não executada | Estoque e slots presos. | Job agendado + consulta de pedidos vencidos; logs. |

---

## 17. Plano de testes revisado

### 17.1 Removido do plano

- Scans automatizados de segurança.
- Relatórios automatizados de segurança.
- A linha “Segurança” da matriz de testes.

As boas práticas de segurança continuam no código (hash de senha, consultas parametrizadas, validação, autorização, HTTPS e segredos em ambiente), mas não haverá testes automatizados com essas ferramentas.

### 17.2 Testes obrigatórios

#### Entrega/IBGE

- CEP `83702-000` → Araucária/PR, IBGE `4101804`, aceito.
- CEP de outra cidade → `ENDERECO_NAO_ATENDIDO`.
- CEP inválido → `CEP_INVALIDO`.
- ViaCEP indisponível → `SERVICO_CEP_INDISPONIVEL`.
- Admin altera cidade/IBGE → novo CEP passa a ser validado; pedidos antigos mantêm o snapshot.
- Taxa fixa e prazo aplicados corretamente.
- `GET /store/public` reflete a configuração do admin.

#### Estoque zero

- Produto esgotado aparece na vitrine com `disponivel: false`.
- Detalhe mostra “Esgotado”.
- Compra é bloqueada com `PRODUTO_INDISPONIVEL`.
- Admin repõe estoque → produto fica disponível.
- Reserva reduz o disponível; produto continua visível.

#### Status pt-BR

- Pedido nasce `aguardando_pagamento`.
- Admin confirma PIX → `pago` e `aprovado`.
- Transições válidas e inválidas.
- Expiração → `cancelado` com motivo `expirado`.
- Consulta de status retorna valores em pt-BR.

#### Admin

- Atualização de horários, cidade, taxa, prazo, PIX e WhatsApp.
- Validação de IBGE, taxa negativa e horário inválido.
- Permissão apenas para admin.

#### Concorrência e fluxo

- Último item, mesmo slot e limite de cupom.
- Jornada E2E completa.
- Acessibilidade com axe.
- Performance com Lighthouse.

### 17.3 Evidências

**Entram:**

- `S2-E2E-03-produto-esgotado.png`
- `S2-E2E-04-cep-fora-de-area.png`
- `S2-E2E-06-pix-whatsapp.png`
- `S2-ADMIN-02-configuracoes-entrega.png`
- `S2-API-04-store-public.json`
- `S1-DB-05-dicionario.pdf` com 12 tabelas.

---

## 18. Critérios de conclusão da Situação 1

A Situação 1 é considerada concluída quando:

1. A estrutura de pastas está criada e documentada.
2. Os requisitos revisados incluem entrega por IBGE, status pt-BR, estoque zero visível e front-end mínimo.
3. O UML completo está disponível em fontes PlantUML e imagens exportadas.
4. O `schema.sql` cria exatamente 12 tabelas, sem `delivery_zones`, com IBGE, snapshot e status em pt-BR.
5. O `seed.sql` cria 4 categorias, 5 produtos (1 esgotado), configuração de Araucária/PR, horários, cupom, admin e slots.
6. O dicionário de dados é gerado a partir do PostgreSQL real e contém as 12 tabelas, com descrição, tipo, nulabilidade, default, PK/FK/UK, constraints e exemplo.
7. O dicionário está disponível em Markdown e PDF.
8. O relatório da Situação 1 está disponível em DOCX e PDF, com placeholders destacados.
9. As consultas de verificação comprovam as 12 tabelas, o seed e as regras principais.
10. Não há termos proibidos, senhas reais ou dados sensíveis nos documentos.

---

## 19. Referências

- SOUZA, Artur Marques. *Projeto Integrador Transdisciplinar em Engenharia de Software II*: material teórico. 2022.
- SOMMERVILLE, Ian. *Engenharia de Software*. 10. ed. São Paulo: Pearson, 2019.
- ELMASRI, Ramez; NAVATHE, Shamkant B. *Sistemas de Banco de Dados*. 7. ed. São Paulo: Pearson, 2019.
- FIELDING, Roy T. *Architectural Styles and the Design of Network-based Software Architectures*. 2000. Tese (Doutorado) — University of California, Irvine.
- VIA CEP. *ViaCEP — Consulta de CEP*. Disponível em: <https://viacep.com.br/>. Acesso em: 28 nov. 2026.
- W3C. *Web Content Accessibility Guidelines (WCAG) 2.1*. 2018. Disponível em: <https://www.w3.org/TR/WCAG21/>. Acesso em: 28 nov. 2026.
- BRASIL. *Lei Geral de Proteção de Dados Pessoais (LGPD)* — Lei nº 13.709/2018.
