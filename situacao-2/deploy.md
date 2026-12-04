# Deploy — Sara Cupcakes (Situação 2)

Guia para publicar a aplicação na arquitetura dividida em três serviços,
**sem Docker**:

```
┌──────────────┐  /api/* (rewrite)  ┌───────────────┐   SQL (pooler)   ┌───────────────────┐
│    Vercel    │ ─────────────────► │    Railway    │ ───────────────► │ Supabase Postgres │
│  front-end   │  HTML/CSS/JS       │   Flask API   │                  └───────────────────┘
└──────────────┘                    │               │  upload WebP     ┌───────────────────┐
                                    └───────────────┘ ───────────────► │ Supabase Storage  │
                                                                       │ bucket "produtos" │
                                                                       └───────────────────┘
```

| Serviço | O que hospeda | Tecnologia |
|---|---|---|
| Vercel | Front-end estático (HTML/CSS/JS) | Static hosting + rewrite `/api/*` para o Railway |
| Railway | **Somente** a API Flask (`/api/v1/*`) — páginas desligadas com `SERVE_FRONTEND=0` para economizar tráfego | Nixpacks (sem Docker) |
| Supabase | Banco PostgreSQL (12 tabelas) + imagens no Storage | Postgres + bucket público `produtos` |

> **Antes de tudo:** suba o código mais recente para o GitHub:
>
> ```bash
> git push origin main
> ```
>
> Repositório configurado: `https://github.com/Sara-RBP/PIT2`.

---

## 1. Supabase — banco e bucket de imagens (execução manual)

> **Tudo aqui é feito manualmente por você no dashboard do Supabase**, na
> conta correta. Nenhum agente, CLI ou ferramenta externa acessa a sua conta:
> você copia os valores e cola onde precisar. Substitua `SEU-PROJETO` pelo
> nome do seu projeto em todos os trechos abaixo.

### 1.1 Preparar o banco pelo SQL Editor

1. Entre na conta correta e abra o projeto (crie um projeto novo se ainda não
   existir).
2. **Se o projeto já tiver tabelas** (ex.: um schema antigo), faça antes um
   backup e execute o reset: *SQL Editor → New query* → cole o bloco abaixo →
   **RUN**. (Em projeto novo, pule este passo.)

   ```sql
   begin;

   drop schema if exists public cascade;
   create schema public;

   grant usage on schema public to postgres, anon, authenticated, service_role;
   grant all on all tables in schema public to postgres, anon, authenticated, service_role;
   grant all on all functions in schema public to postgres, anon, authenticated, service_role;
   grant all on all sequences in schema public to postgres, anon, authenticated, service_role;

   alter default privileges in schema public
     grant all on tables to postgres, anon, authenticated, service_role;
   alter default privileges in schema public
     grant all on functions to postgres, anon, authenticated, service_role;
   alter default privileges in schema public
     grant all on sequences to postgres, anon, authenticated, service_role;

   commit;
   ```
3. *SQL Editor → New query* → cole **todo o conteúdo de
   [`../documentação/situacao-1/banco/schema.sql`](../documentação/situacao-1/banco/schema.sql)** (cria
   as 12 tabelas, views, triggers e funções) → **RUN**. Em seguida, em uma
   nova query, cole **todo o conteúdo de
   [`../documentação/situacao-1/banco/seed.sql`](../documentação/situacao-1/banco/seed.sql)** (dados
   demonstrativos) → **RUN**.
4. Confira no *Table Editor*: 12 tabelas, 4 categorias, 5 produtos (sendo 1
   esgotado), admin `admin@saracupcakes.com.br` / `SaraAdmin@2026`, cupom
   `BEMVINDO10` e slots em `delivery_slots`.

> Os dois arquivos (`schema.sql` + `seed.sql`) são a fonte de verdade do
> banco. O schema **não é reexecutável**: use apenas em projeto novo ou logo
> após o reset. O seed é idempotente.
>
> O schema habilita **RLS sem políticas** de propósito: o banco é acessado
> apenas pelo back-end com o papel `postgres`. Não exponha as tabelas pela
> API pública do Supabase (PostgREST).

### 1.2 Copiar os dados de conexão (manualmente)

Anote os três valores abaixo em *Project Settings*:

| Valor | Onde copiar |
|---|---|
| **URL do projeto** | *Project Settings → API → Project URL* (ex.: `https://SEU-PROJETO.supabase.co`) |
| **Service role key** | *Project Settings → API → service_role* (secreta — nunca publique) |
| **Connection string (pooler)** | *Project Settings → Database → Connection string → Session pooler* (formato `postgresql://postgres.SEU-PROJETO:[SENHA]@aws-0-[REGIAO].pooler.supabase.com:5432/postgres`) |

### 1.3 Bucket público de imagens

*Dashboard → Storage → New bucket*:

- Nome: **`produtos`**
- Público: **sim** (somente leitura)

### 1.4 Enviar as imagens do catálogo e atualizar as URLs

1. No painel do Supabase, abra *Storage* → bucket público `produtos` (crie-o
   antes, se ainda não existir, marcando **Public bucket**).
2. Envie os 5 arquivos WebP de `situacao-2/frontend/assets/img/produtos/`,
   mantendo os mesmos nomes:
   `chocolate-belga.webp`, `morango-com-cream-cheese.webp`, `red-velvet.webp`,
   `sem-gluten-de-limao.webp` e `vegano-de-coco.webp`.
3. No *SQL Editor*, atualize `products.image_url` com a URL pública de cada
   arquivo:

   ```sql
   update public.products
      set image_url = 'https://SEU-PROJETO.supabase.co/storage/v1/object/public/produtos/chocolate-belga.webp'
    where id = '<id-do-produto>';
   ```

   Repita para os 5 produtos (ou use um único `update ... from (values ...)`).

Depois disso, o catálogo aponta para
`https://SEU-PROJETO.supabase.co/storage/v1/object/public/produtos/…`.

---

## 2. Railway — back-end Flask

1. Acesse [railway.com](https://railway.com) e entre com o GitHub.
2. **New Project → Deploy from GitHub repo** → repositório `PIT2`.
   - O repositório tem dois arquivos de configuração na raiz que o Railway
     usa automaticamente: `railway.toml` (fixa o builder **Nixpacks**, sem
     Docker) e `nixpacks.toml` (instala o Python via apt + venv e sobe o
     gunicorn).
   - **Não** defina *Root Directory*: o build precisa de `situacao-2/`
     inteira (back-end + frontend).
   - **Não** preencha *Build Command* customizado no painel: deixe vazio para
     o `nixpacks.toml` valer.
3. Configure manualmente as variáveis do serviço da aplicação (aba
   *Variables*), copiando os valores anotados no passo 1.2:

   | Nome | Valor |
   |---|---|
   | `DATABASE_URL` | connection string do pooler do Supabase (passo 1.2) |
   | `SECRET_KEY` | gere com `python3 -c "import secrets; print(secrets.token_hex(32))"` |
   | `SESSION_COOKIE_SECURE` | `1` |
   | `RATELIMIT_ENABLED` | `1` |
   | `SERVE_FRONTEND` | `0` — o Railway responde **apenas `/api/v1/*`** (sem servir páginas/estáticos, que ficam na Vercel) |
   | `SUPABASE_URL` | a URL do seu projeto (ex.: `https://SEU-PROJETO.supabase.co`) |
   | `SUPABASE_SERVICE_ROLE_KEY` | a service role key copiada no passo 1.2 |
   | `SUPABASE_STORAGE_BUCKET` | `produtos` |

   > Com `SERVE_FRONTEND=0`, o domínio do Railway devolve 404 fora de
   > `/api/*` — quem entrega o site é a Vercel. Nesse modo, as imagens do
   > catálogo **devem** vir do Supabase Storage (bucket `produtos`), o que
   > já acontece quando `SUPABASE_URL` e a service key estão configuradas.

4. Em **Settings → Networking → Generate Domain**, gere o domínio público
   (ex.: `https://SEU-APP.up.railway.app`). **Anote**: ele entra no
   rewrite da Vercel.
5. Confira o health check:
   ```bash
   curl https://SEU-APP.up.railway.app/api/v1/health
   # {"data":{"status":"ok","service":"Sara Cupcakes API"}}
   ```

### 2.1 Solução de problemas do build no Railway

| Sintoma no log | Causa provável | Correção |
|---|---|---|
| `pip: not found` (exit 127) | O Nixpacks não provisionou o Python — normalmente porque um *Build Command* customizado ou um *Root Directory* no painel sobrescreveu o `nixpacks.toml` | Em **Settings → Service**: deixe *Root Directory* **vazio** e *Build Command* **vazio**; confirme que `nixpacks.toml` e `railway.toml` estão na branch implantada; depois **Deploy latest commit** |
| `failed to solve: process ...` | Build via Docker/BuildKit em vez de Nixpacks | Confirme que o `railway.toml` da raiz está no repositório (`[build] builder = "NIXPACKS"`) e refaça o deploy |
| `python3.12-cffi-... failed` / `No module named 'imp'` no build | Snapshot antigo do nixpkgs compilando `cffi` do fonte no Python 3.12 | O `nixpacks.toml` atual já usa Python do **apt** (venv) e não depende mais do nixpkgs; faça `git pull`/`push` e **Deploy latest commit** |
| Serviço sobe mas responde 503 | `DATABASE_URL` vazio ou errado | Confira a connection string do pooler do Supabase e reinicie o deploy |

> Com o Storage configurado, o upload de imagens do painel deixa de gravar no
> disco do Railway — a imagem vai direto para o bucket e a loja (Vercel)
> carrega pela URL pública do Supabase.

---

## 3. Vercel — front-end

1. Acesse [vercel.com](https://vercel.com) → **Add New Project → Import**
   o repositório `PIT2`.
2. Configuração do projeto:
   - *Framework Preset*: **Other**
   - *Root Directory*: **`situacao-2/frontend`**
   - *Build Command / Output*: deixe em branco (site 100% estático)
3. O `vercel.json` desta pasta já faz o proxy da API. Antes do deploy,
   **substitua o domínio** no arquivo
   [`frontend/vercel.json`](frontend/vercel.json):

   ```json
   {
     "rewrites": [
       { "source": "/api/(.*)", "destination": "https://SEU-APP.up.railway.app/api/$1" }
     ]
   }
   ```

   (troque `SEU-APP` pelo domínio real do Railway, commit e faça o deploy).
4. Deploy. A loja fica no domínio da Vercel (ex.: `https://pit2.vercel.app`).

---

## 4. Verificação final

| # | Verificação | Esperado |
|---|---|---|
| 1 | Abrir a vitrine | 5 produtos com imagens vindas do Supabase Storage |
| 2 | Checkout com CEP `83702-000` | endereço preenchido, slots e totais corretos |
| 3 | Checkout com CEP `80010-010` | recusado ("entregas apenas em Araucária/PR") |
| 4 | Criar pedido e confirmar PIX no painel | status avança até "entregue" |
| 5 | Enviar imagem nova no admin | aparece na loja (vinda do Storage) |
| 6 | `curl https://dominio-vercel/api/v1/health` | proxy Vercel→Railway funcionando |

## 5. Checklist de segurança

- [ ] `SECRET_KEY` forte como variável de ambiente (nunca no código).
- [ ] `SESSION_COOKIE_SECURE=1`.
- [ ] Service role key **apenas** na variável do Railway; bucket público só
      para leitura.
- [ ] Chave PIX real, titular e WhatsApp configurados no painel (o seed usa
      placeholders).
- [ ] Senha do admin sob controle (`SaraAdmin@2026` é credencial de demo).

## 6. Limitações conhecidas (documentadas no projeto)

- **Rate limit e idempotência são em memória** (sem tabela auxiliar nas 12
  tabelas): válidos para uma instância — por isso o deploy usa 1 worker com
  threads.
- **Expiração de pedidos** é aplicada sob demanda (consulta ao painel ou
  confirmação de pagamento), sem job de fundo.
- Sem as variáveis do Supabase, o upload volta a gravar em disco local —
  comportamento de desenvolvimento, útil para rodar localmente.

---

## Alternativas de arquitetura (opcional)

- **Tudo num serviço só (Railway):** o Flask serve o frontend e grava uploads
  em disco (efêmero). É o caminho mais rápido para demonstração — basta o
  `nixpacks.toml` da raiz do repositório e um PostgreSQL qualquer (ex.: o
  próprio Supabase, apontado pela variável `DATABASE_URL`).
- **Vercel para tudo (Flask como function):** funciona, mas é stateless
  (uploads não persistem) e exige PostgreSQL externo. Não recomendado para
  este projeto.

> **Atenção:** o blueprint do Render (`render.yaml`) foi **removido** do
> repositório — ele criava um banco PostgreSQL próprio no Render
> (`sara-cupcakes-db`), o que conflitava com a arquitetura escolhida (banco no
> Supabase). Se ele ainda aparecer no painel do Render, apague o projeto
> (Database `sara-cupcakes-db` + Web Service `sara-cupcakes`) ou simplesmente
> não o use.
