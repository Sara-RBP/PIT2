# Requisitos Revisados

**Sara Cupcakes** · Projeto Integrador Transdisciplinar II · Situação 1

## 1. Visão do produto

Loja virtual de cupcakes gourmet com **entrega agendada somente em Araucária/PR** (IBGE `4101804`, validado pelo ViaCEP), **taxa e prazo fixos**, pagamento por **PIX manual** e painel administrativo. Banco PostgreSQL com **12 tabelas**, valores de domínio em português e dinheiro em centavos.

## 2. Escopo revisado

| Bloco | Dentro do MVP | Fora do MVP |
|---|---|---|
| Vitrine | Home, busca, filtro por categoria, detalhe do produto, esgotados visíveis, carrinho local | Favoritos, avaliações, conta de cliente |
| Checkout | CEP/ViaCEP + IBGE, slots de 30 min, cupom, resumo, pedido PIX, snapshot | Múltiplas cidades, cálculo de distância, gateway online, presente |
| Pós-venda | Página do pedido, consulta por número + e-mail, histórico em pt-BR | Notificações automáticas, mapa de rastreio |
| Administração | Login, dashboard, produtos, estoque, pedidos, PIX, cancelamento, cupons, agenda, horários, configurações | Relatórios avançados, múltiplos papéis |

## 3. Regras de negócio principais

| RN | Regra |
|---|---|
| RN-01/02/03 | Entrega só em Araucária/PR por IBGE; CEP com 8 dígitos; erros `CEP_INVALIDO`, `CEP_NAO_ENCONTRADO`, `SERVICO_CEP_INDISPONIVEL` |
| RN-04/05 | Taxa e prazo fixos de `store_settings`; snapshot de entrega copiado no pedido |
| RN-06 a 10 | Slots de 30 min, 1 pedido por slot, antecedência de 2 h a 30 dias, último slot 30 min antes do fechamento; regeneração preserva slots reservados |
| RN-11/12 | Estoque zero visível (selo "Esgotado" + botão desabilitado + bloqueio `PRODUTO_INDISPONIVEL`); `available = stock - reserved` (coluna gerada) |
| RN-13 a 15 | Reserva em transação na criação; baixa definitiva na confirmação do PIX; liberação em cancelamento/expiração |
| RN-16/17/18 | Status do pedido em pt-BR com transições definidas; pagamento `pendente → aprovado/cancelado → reembolsado` |
| RN-19/20 | Pedido expira em 30 min (`expirado`); admin cancela com `cancelado_pelo_admin` (reembolso se pago) |
| RN-21/22 | Cupom `percentual`/`valor_fixo`, validado no backend; uso atômico com liberação em cancelamento |
| RN-24/25 | Consulta por número + e-mail; painel restrito a `administrador` ativo |
| RN-26 a 29 | Configurações válidas; horário Seg–Sáb 09:00–18:00, domingo fechado; valores em centavos; fuso `America/Sao_Paulo` |
| RN-30/31/32 | Produto inativo sai da vitrine mas permanece nos pedidos; preço congelado no pedido; interface em pt-BR, tabelas em inglês |

## 4. Requisitos funcionais (por ator)

**Cliente:** home com dados da loja (RF-01); catálogo com esgotados (RF-02); busca e filtro (RF-03); detalhe com selo "Esgotado" (RF-04); carrinho com quantidades (RF-05); CEP/IBGE com taxa e prazo (RF-06); slots de 30 min (RF-07); preview que revalida CEP, estoque, cupom e slot (RF-08); cupom (RF-09); criação do pedido com PIX (RF-10); página do pedido com PIX/WhatsApp (RF-11); consulta por número + e-mail (RF-12); privacidade (RF-13); 404 amigável (RF-14).

**Administrador:** login e sessão segura (RF-15); dashboard com indicadores e aviso de configuração (RF-16); CRUD de produtos com imagem e `is_active` (RF-17); estoque com movimentação (`reposicao`, `ajuste`) (RF-18); pedidos com filtros (RF-19); detalhe completo com histórico (RF-20); confirmação do PIX (RF-21); avanço de status (RF-22); cancelamento (RF-23); CRUD de cupons (RF-24); agenda com bloqueio de slots (RF-25); configurações da loja (RF-26); horário de funcionamento com regeneração de slots (RF-27); aviso de PIX/WhatsApp de demonstração (RF-28); proteção das rotas admin (RF-29); status em pt-BR em toda a interface (RF-30).

## 5. Requisitos não funcionais

| RNF | Requisito |
|---|---|
| RNF-01 | Desempenho: vitrine e consultas rápidas, imagens leves (WebP) |
| RNF-02 | Disponibilidade: erros padronizados em JSON, sem dados sensíveis |
| RNF-03 | Acessibilidade: labels, foco visível, contraste 4.5:1, teclado, erros inline |
| RNF-04 | Compatibilidade: desktop e celular responsivo, navegadores atuais |
| RNF-05 | Segurança: bcrypt, sessão HttpOnly/SameSite, CSRF, rate limit, RLS sem políticas públicas |
| RNF-06 | Manutenibilidade: MVC, código comentado em pt-BR, testes automatizados |
| RNF-07 | Dados: backup do banco; migrations reproduzíveis por `schema.sql`/`seed.sql` |
| RNF-08 | Usabilidade: mensagens claras, feedback imediato, recuperação de erros |
| RNF-09 | Concorrência: reserva de estoque/slot/cupom em transação ACID |
| RNF-10 | Privacidade: dados fictícios em demonstração; nenhum segredo no repositório |

## 6. Principais erros tratados

`CEP_INVALIDO` · `CEP_NAO_ENCONTRADO` · `SERVICO_CEP_INDISPONIVEL` · `ENDERECO_NAO_ATENDIDO` · `SLOT_INDISPONIVEL` · `PRODUTO_INDISPONIVEL` · `ESTOQUE_INSUFICIENTE` · `CUPOM_INVALIDO` · `CUPOM_ESGOTADO` · `PEDIDO_NAO_ENCONTRADO` · `PEDIDO_EXPIRADO` · `TRANSICAO_INVALIDA` · `CREDENCIAIS_INVALIDAS` · `NAO_AUTORIZADO` · `ACESSO_NEGADO` · `CONFIGURACAO_INVALIDA` · `LIMITE_REQUISICOES` · `ARQUIVO_INVALIDO` · `UPLOAD_IMAGEM_FALHOU`.

## 7. Mudança solicitada após a revisão do PIT 1

Produtos com estoque zero deixaram de ser ocultos: **todos os ativos aparecem na vitrine**, esgotados com selo e botão desabilitado, com bloqueio no backend — critérios `CA-ESG-01` a `CA-ESG-04` no documento completo.
