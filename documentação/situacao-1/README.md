# Situação 1 — Planejamento revisado e banco de dados

Esta entrega consolida a revisão do projeto após o PIT 1: requisitos, regras de negócio, UML, projeto físico do banco de dados com 12 tabelas e dicionário de dados gerado a partir do PostgreSQL real.

## Entregáveis

| # | Entregável | Arquivo |
|---|---|---|
| 1 | Estrutura de pastas | [`../../README.md`](../../README.md) e este README |
| 2 | Requisitos revisados | [`requisitos/requisitos-revisados.md`](requisitos/requisitos-revisados.md) |
| 3 | UML completo | [`uml/`](uml/) (19 diagramas) e modelos de dados em [`banco/`](banco/) |
| 4 | SQL com 12 tabelas, IBGE e status em pt-BR | [`banco/schema.sql`](banco/schema.sql) |
| 5 | Dicionário de dados em PDF | [`banco/dicionario-dados.pdf`](banco/dicionario-dados.pdf) |
| 6 | Revisão de IHC e protótipo | [`evidencias/S1-IHC-01-revisao-ihc.pdf`](evidencias/S1-IHC-01-revisao-ihc.pdf) e [`ihc/prototipo/`](ihc/prototipo/) |
| 7 | Relatório da Situação 1 | [`relatorio/Relatorio-Situacao-1.pdf`](relatorio/Relatorio-Situacao-1.pdf) |

## Mudanças principais em relação ao PIT 1

1. **Entrega por cidade única:** removida a tabela `delivery_zones`; a configuração de entrega passa para `store_settings`. Validação pelo código IBGE retornado pelo ViaCEP, frete fixo e prazo configuráveis.
2. **Status em pt-BR:** valores de pedido, pagamento, cupom, cancelamento, estoque e papel do admin padronizados em português do Brasil.
3. **Estoque zero visível:** todos os produtos ativos aparecem na vitrine; esgotados recebem o selo “Esgotado”, o botão de compra é desabilitado e o backend bloqueia a compra com `PRODUTO_INDISPONIVEL`. Essa é uma mudança solicitada após a revisão do PIT 1, registrada com justificativa e impacto nos critérios de aceitação.
4. **12 tabelas:** `delivery_zones` foi removida; `store_settings` concentra cidade, UF, IBGE, taxa, prazo, PIX, WhatsApp, expiração e regras. `orders` ganhou o snapshot de entrega (`delivery_ibge_code`, `delivery_city`, `delivery_state`, `delivery_fee_cents`, `delivery_estimated_minutes`).
5. **Front-end mínimo:** HTML, CSS e JavaScript puros, sem build, sem framework e sem bibliotecas de UI.
6. **Testes sem scans de segurança:** o plano de evidências não inclui scans automatizados; permanecem boas práticas de segurança no código e testes funcionais, de concorrência, acessibilidade e performance.

## Banco de dados

- 12 tabelas: `categories`, `products`, `product_categories`, `coupons`, `business_hours`, `store_settings`, `delivery_slots`, `orders`, `order_items`, `order_status_history`, `inventory_movements`, `admin_users`.
- Valores de domínio em pt-BR; nomes de tabelas e colunas em inglês.
- Dinheiro em centavos (`integer`), evitando erros de arredondamento.
- `products.available_quantity` é coluna gerada (`stock_quantity - reserved_quantity`).
- `delivery_slots` tem capacidade 1 e índice único parcial para reserva de pedido.
- `orders` guarda o snapshot da entrega para que pedidos antigos não mudem quando o admin alterar a configuração.
- RLS habilitado em todas as tabelas; o acesso é feito exclusivamente pelo backend com a chave de serviço.

### Como aplicar

```bash
# Em um banco PostgreSQL vazio (Supabase ou local)
psql "$DATABASE_URL" -f documentação/situacao-1/banco/schema.sql
psql "$DATABASE_URL" -f documentação/situacao-1/banco/seed.sql
```

> **Atenção:** o `schema.sql` foi escrito para um banco novo. Se aplicado sobre o banco antigo do PIT 2, faça backup e uma migração planejada; não execute `DROP` em produção sem revisar.

### Seed demonstrativo

O seed cria:

- 4 categorias: Tradicional, Premium, Vegano e Sem Glúten;
- 5 produtos, sendo **Sem Glúten de Limão com estoque 0** para comprovar a regra de esgotado;
- configuração inicial de Araucária/PR, IBGE `4101804`, frete de R$ 8,00 e prazo de 60 minutos;
- horário padrão: domingo fechado; segunda a sábado, 09:00–18:00;
- cupom `BEMVINDO10` (10% de desconto);
- usuário administrador inicial de desenvolvimento;
- slots de 30 minutos para os próximos 30 dias.

## UML

O índice completo está na evidência [`evidencias/S1-UML-01-indice.md`](evidencias/S1-UML-01-indice.md). Os diagramas cobrem:

- casos de uso;
- classes de domínio;
- componentes e implantação;
- sequência: validação de CEP, preview, criação do pedido/PIX, confirmação de pagamento, cancelamento/expiração, agenda de slots, configurações e consulta de status;
- atividades: checkout, ciclo do pedido e movimentação de estoque;
- estados: pedido, pagamento e slot;
- modelo entidade-relacionamento.

## Rastreabilidade

A matriz em [`requisitos/matriz-rastreabilidade.md`](requisitos/matriz-rastreabilidade.md) liga as histórias do PIT 1 aos requisitos revisados, casos de uso, tabelas, endpoints e testes previstos.

## IHC

A revisão de IHC está em [`evidencias/S1-IHC-01-revisao-ihc.pdf`](evidencias/S1-IHC-01-revisao-ihc.pdf). Ela cobre personas, mapa conceitual, inventário de telas, fluxo do checkout, mensagens de erro, acessibilidade e avaliação heurística. O protótipo de média fidelidade tem nove telas em HTML/CSS/JavaScript puros e pode ser aberto em [`ihc/prototipo/index.html`](ihc/prototipo/index.html); as capturas das telas estão em [`ihc/prototipo/`](ihc/prototipo/). As evidências são `S1-IHC-01-revisao-ihc.pdf`, `S1-IHC-02-prototipo.pdf` e `S1-IHC-03-mapa-conceitual.png`.

## Placeholders

Nome do aluno, RGM, titular da chave PIX e WhatsApp estão destacados nos documentos. O nome da loja é **Sara Cupcakes**. A chave PIX de exemplo é `chave-pix-exemplo@exemplo.com` e o WhatsApp de exemplo é `5541999999999`.
