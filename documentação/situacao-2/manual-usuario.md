# Manual do Usuário e do Administrador

**Sistema:** Sara Cupcakes — Loja virtual com entrega agendada em Araucária/PR
**Projeto:** PIT 2 — Situação 2
**Autor:** Sara Ribeiro de Lima Mendes Pinto — RGM 35556625
**Data:** novembro de 2026

---

## 1. Visão geral

O sistema permite que clientes de **Araucária/PR** escolham cupcakes no catálogo, montem o carrinho, agendem um horário de entrega e paguem por **PIX manual**. A loja acompanha tudo pelo painel administrativo: pedidos, pagamentos, estoque, cupons e horários de entrega.

Regras principais:

- A entrega é feita **somente em Araucária/PR**. O CEP é validado automaticamente pelo ViaCEP (código IBGE `4101804`).
- A **taxa de entrega e o prazo são fixos**, definidos pela loja. Não há cálculo de distância.
- Os horários de entrega são **slots de 30 minutos**, com 1 pedido por slot, antecedência mínima de 2 horas e agendamento de até 30 dias.
- Todos os produtos ativos aparecem no catálogo, inclusive os **esgotados** (não podem ser comprados).
- O pedido fica **reservado por 30 minutos** aguardando o pagamento; depois disso expira e libera estoque, cupom e horário.

---

## 2. Loja (público)

### 2.1 Vitrine

A tela inicial (`/`) mostra a marca, o resumo das regras de entrega e o catálogo completo. É possível **buscar** por nome, **filtrar** por categoria e marcar **"Só disponíveis"** para ocultar os esgotados.

Um selo indica se a loja está **aberta agora** (com o horário de fechamento) ou **fechada** (com o próximo dia e horário de abertura).

Produtos esgotados aparecem com o selo **"Esgotado"**, imagem esmaecida e botão desabilitado. Produtos com poucas unidades mostram o aviso em amarelo.

Para adicionar um produto, clique em **"Adicionar"**. O produto também pode ser aberto para ver ingredientes e descrição completa.

### 2.2 Carrinho

No carrinho (`/carrinho`) você pode:

- Ajustar a quantidade com os botões **−** e **+**;
- **Remover** um produto;
- Ver o subtotal e a **taxa fixa de entrega**.

Se um produto ficar esgotado ou tiver menos unidades do que o selecionado, o sistema avisa e ajusta as quantidades automaticamente. Para continuar, clique em **"Ir para o checkout"**.

### 2.3 Checkout

O checkout (`/checkout`) tem cinco etapas:

1. **Seus dados** — nome, e-mail e WhatsApp com DDD.
2. **Entrega** — informe o CEP e clique em **"Consultar"**. Se o CEP for de Araucária/PR, a rua e o bairro são preenchidos automaticamente (podem ser editados). CEPs de outras cidades são recusados.
3. **Horário de entrega** — escolha o dia e o horário. Horários já reservados, bloqueados ou fora das regras aparecem desabilitados.
4. **Cupom** — informe um código, se tiver (ex.: `BEMVINDO10`). O desconto é calculado na revisão.
5. **Pagamento** — o pagamento é por **PIX manual**: o pedido é criado e a chave PIX aparece na confirmação.

Clique em **"Revisar pedido"** para conferir totais, desconto, endereço e horário. Depois, clique em **"Confirmar pedido"**.

### 2.4 Confirmação e acompanhamento

Na tela de confirmação (`/pedido?numero=…`) aparecem:

- O número do pedido (ex.: `#1001`);
- A **chave PIX** com botão para copiar;
- O link para enviar o **comprovante no WhatsApp** da loja;
- O botão **Imprimir**, que gera uma versão limpa do comprovante (sem menus e botões);
- O prazo de expiração (30 minutos por padrão).

Para consultar depois, use **"Meu pedido"** (`/pedido`), informe o número do pedido e o e-mail usado na compra. A tela mostra o status, os itens e o histórico.

### 2.5 Mensagens de erro comuns (cliente)

| Situação | Mensagem |
|---|---|
| CEP de outra cidade | "Não entregamos neste endereço. Nossa área é Araucária/PR." |
| Produto sem estoque | "Produto indisponível no momento." |
| Horário já ocupado | "Horário indisponível. Escolha outro." |
| Horário fora da antecedência | "Escolha um horário com ao menos 2 horas de antecedência." |
| Cupom inválido ou esgotado | "Cupom inválido." / "Cupom esgotado." |
| Pedido expirado | "O pedido expirou." |

---

## 3. Painel administrativo

### 3.1 Acesso

Acesse `/admin/login` e entre com o e-mail e a senha do administrador.

> **Credencial de demonstração:** `admin@saracupcakes.com.br` / `SaraAdmin@2026`.
> Troque a senha e configure o PIX real antes de publicar a loja.

### 3.2 Visão geral

Mostra os indicadores do dia: pedidos criados, aguardando pagamento, em andamento, entregues, receita confirmada e produtos esgotados. Também lista os próximos horários livres.

### 3.3 Pedidos

- **Filtrar** por status, texto (nome, e-mail ou número) e período.
- **Ver** abre o detalhe completo: cliente, endereço, itens, valores, histórico e movimentações de estoque.
- **Imprimir** (no detalhe do pedido) gera uma versão limpa para separar a produção e conferir a entrega.
- **Confirmar pagamento** (pedidos "aguardando pagamento"): baixa o estoque, libera a reserva e muda o pedido para "pago".
- **Cancelar**: libera estoque, cupom e horário; pedidos pagos são marcados como reembolsados.
- **Avançar status** na sequência: `pago → em_preparo → pronto_para_entrega → saiu_para_entrega → entregue`.

### 3.4 Produtos

A lista pode ser **filtrada por nome** e **ordenada** por nome, preço ou estoque, sem recarregar a página.

- **Novo produto**: nome, descrição, ingredientes, preço em centavos, estoque inicial, imagem e categorias. A imagem escolhida é **pré-visualizada** antes do envio.
- **Editar**: altera os dados e a imagem (WebP/PNG/JPG até 4 MB). A imagem é convertida para WebP e enviada ao armazenamento configurado: disco local em desenvolvimento ou **Supabase Storage** (bucket `produtos`) na arquitetura hospedada.
- **Estoque**: registra **reposição** ou **ajuste** (entrada/saída) com observação. Todo movimento fica registrado no histórico.
- **Desativar**: o produto deixa de aparecer na vitrine (exclusão lógica).

### 3.5 Categorias

Crie, edite e exclua categorias. Categorias com produtos vinculados não podem ser excluídas.

### 3.6 Cupons

Crie cupons **percentuais** ou de **valor fixo**, com pedido mínimo, limite de usos, validade e ativação. Cupons excluídos param de valer imediatamente.

### 3.7 Horários de entrega

Liste os slots de um período e **bloqueie** (ex.: feriado municipal, informando o motivo) ou **libere** horários. Slots já reservados por pedidos não podem ser bloqueados.

### 3.8 Configurações

- **Dados gerais**: cidade, UF, código IBGE, taxa fixa de entrega (centavos), prazo estimado, tempo de expiração do pedido, pedido mínimo, antecedência mínima e janela máxima de agendamento.
- **PIX e contato**: chave PIX, titular e WhatsApp da loja.
- **Horário de funcionamento**: dia a dia, com abertura e fechamento (múltiplos de 30 minutos). Ao salvar, os slots futuros são regenerados; horários reservados por pedidos e bloqueios manuais são preservados.

---

## 4. Solução de problemas

| Problema | Causa provável | Solução |
|---|---|---|
| "Erro ao carregar" na vitrine | Back-end ou banco indisponível | Verifique se o servidor está no ar e se o `DATABASE_URL` está correto. |
| CEP válido recusado | CEP fora de Araucária/PR ou ViaCEP indisponível | Confirme o CEP; tente novamente em instantes. |
| Horário não aparece no checkout | Fora da antecedência mínima, já reservado ou fora do horário de funcionamento | Escolha outro dia/horário ou ajuste as configurações no painel. |
| Pedido sumiu de "aguardando pagamento" | Pedido expirou após 30 minutos | Peça para o cliente refazer o pedido. |
| Login do admin recusado | Senha incorreta ou usuário inativo | Confira a credencial; use a taxa de tentativas limitada (60 s de espera após 5 erros). |

---

## 5. Segurança

- Senhas armazenadas com hash **bcrypt** (nunca em texto puro).
- Sessão do admin com cookie `HttpOnly`, `SameSite=Lax` e proteção **CSRF** (`X-CSRF-Token`).
- Limite de tentativas de login e limite de requisições por endereço.
- Validação de entrada em todas as rotas; erros padronizados em JSON.
- Nenhum segredo real fica no código: use variáveis de ambiente (`DATABASE_URL`, `SECRET_KEY`, `SUPABASE_SERVICE_ROLE_KEY`). A service role key fica somente no back-end; o bucket de imagens é público apenas para leitura.
- Banco acessado exclusivamente pelo back-end (RLS sem políticas públicas).

---

*Projeto acadêmico — PIT 2. Entrega restrita a Araucária/PR.*
