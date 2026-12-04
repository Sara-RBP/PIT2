# Situação 2 — Implementação (Sara Cupcakes)

Implementação da solução planejada na Situação 1: **back-end Flask em MVC**, **front-end em HTML/CSS/JavaScript puros**, banco **PostgreSQL** (12 tabelas), testes automatizados, manual e evidências.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `backend/` | API Flask em MVC (rotas → serviços → banco), autenticação do admin, integração ViaCEP, upload de imagens, rate limit e idempotência. |
| `frontend/` | Páginas públicas (vitrine, produto, carrinho, checkout, pedido) e painel admin. CSS responsivo e JS sem framework, sem build e sem bibliotecas de UI. |
| `tests/` | 55 testes pytest cobrindo API, regras de entrega, checkout, estoque, cupons, slots, painel admin, upload de imagens (Supabase Storage + fallback) e o modo back-end dedicado (`SERVE_FRONTEND=0`). |
| `manual/` | Manual do usuário e do administrador. |
| `evidencias/` | Capturas de tela e comprovações de execução. |

## Como executar

### 1. Pré-requisitos

- Python 3.11+ com as dependências de execução (`backend/requirements.txt`):
  ```bash
  pip install -r backend/requirements.txt
  ```
  Para rodar os testes, instale também `backend/requirements-dev.txt` (pytest e pgserver).
- PostgreSQL 16+ instalado e em execução **ou** um projeto Supabase com a connection string em mãos.

### 2. Preparar o banco

Com um PostgreSQL local:

```bash
createdb sara_cupcakes
psql -d sara_cupcakes -f ../documentação/situacao-1/banco/schema.sql
psql -d sara_cupcakes -f ../documentação/situacao-1/banco/seed.sql
```

No Supabase, cole o conteúdo de `schema.sql` e, em seguida, o de `seed.sql` no *SQL Editor*.

### 3. Subir a aplicação

```bash
cd situacao-2
export DATABASE_URL="postgresql://usuario:senha@host:5432/banco"
python3 backend/run.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O schema e o seed usados são os mesmos da Situação 1: `../documentação/situacao-1/banco/schema.sql` e `../documentação/situacao-1/banco/seed.sql`.

### 4. Credenciais de demonstração

| Perfil | Dados |
|---|---|
| Admin | `admin@saracupcakes.com.br` / `SaraAdmin@2026` (trocar em produção) |
| Cupom | `BEMVINDO10` (10% de desconto) |
| CEP válido | Qualquer CEP de Araucária/PR (ex.: `83702-000`), validado pelo ViaCEP contra o IBGE `4101804` |

## Páginas

| Rota | Tela |
|---|---|
| `/` | Vitrine (todos os produtos ativos, inclusive esgotados) |
| `/produto/<slug>` | Detalhe do produto |
| `/carrinho` | Carrinho |
| `/checkout` | Checkout com CEP, slots, cupom e PIX manual |
| `/pedido` | Confirmação e consulta de pedido |
| `/admin/login` | Login do painel |
| `/admin` | Painel (visão geral, pedidos, produtos, categorias, cupons, horários, configurações) |

## API

As rotas da API seguem os contratos de `../documentação/situacao-1/requisitos/contratos-api.md`, sob o prefixo `/api/v1`:

- **Público:** `GET /store/public`, `GET /categories`, `GET /products`, `GET /products/<slug>`, `GET /delivery/cep/<cep>`, `GET /delivery/slots`, `POST /checkout/preview`, `POST /orders`, `POST /orders/lookup`.
- **Admin** (sessão + `X-CSRF-Token`): login/session, dashboard, produtos e estoque, categorias, cupons, pedidos (pagamento, status, cancelamento), horários de entrega e configurações.

## Regras implementadas (não negociáveis)

- Entrega **somente em Araucária/PR**, validada pelo IBGE `4101804` retornado pelo ViaCEP — erro `FORA_DA_AREA_ENTREGA`.
- **Taxa e prazo fixos**, configurados no admin e copiados como snapshot no pedido. Sem cálculo de distância.
- Todos os produtos ativos ficam visíveis, inclusive com **estoque zero** (selo "Esgotado", botão desabilitado e bloqueio no back-end com `PRODUTO_INDISPONIVEL`).
- **Slots de 30 minutos**, 1 pedido por slot, antecedência mínima de 2 h, agendamento até 30 dias e último slot 30 min antes do fechamento — erros `SLOT_INDISPONIVEL`/`SLOT_FORA_DO_HORARIO`.
- Pedido fica **reservado por 30 minutos** (estoque, cupom e slot travados em transação) e expira automaticamente (`PEDIDO_EXPIRADO`).
- Dinheiro em **centavos**; status e valores de domínio em **pt-BR**; tabelas e colunas em **inglês**.
- Segredos apenas via variáveis de ambiente; chave PIX e WhatsApp usam placeholders acadêmicos no seed.

## Imagens do catálogo

- **Desenvolvimento:** os WebP ficam em `frontend/assets/img/produtos/` e o upload do admin grava no disco local.
- **Produção (arquitetura dividida):** com `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY` configuradas, o upload do admin envia a imagem para o **Supabase Storage** (bucket público `produtos`) via API REST e o `image_url` passa a ser a URL pública. O envio inicial das imagens do seed é manual, pelo painel do Supabase Storage; veja o guia completo em [`deploy.md`](deploy.md).

## Testes

```bash
cd situacao-2
pytest -q            # 55 testes: entrega, checkout, estoque, cupons, slots, admin e storage
pytest tests/test_delivery.py -q   # somente regras de CEP/slots
pytest tests/test_checkout.py -q   # somente checkout/reserva/idempotência
pytest tests/test_storage.py -q    # somente upload no Supabase Storage e fallback
```

Os testes usam um PostgreSQL temporário via `pgserver` e um ViaCEP falso (sem chamadas reais de rede).

## Manual e evidências

- Manual do usuário e do administrador: [`manual-usuario.pdf`](../documentação/situacao-2/manual-usuario.pdf)
- Capturas de tela e comprovações: [`evidencias/`](evidencias/README.md)
- **Guia de deploy (sem Docker, Render/Railway/Vercel):** [`deploy.md`](deploy.md)
- Artefatos de referência da Situação 1: requisitos, contratos de API, schema SQL e revisão de IHC.
