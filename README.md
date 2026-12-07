# Sara Cupcakes — Projeto Integrador Transdisciplinar em Engenharia de Software II

Loja de cupcakes gourmet com entrega em Araucária/PR, pagamento via PIX manual e painel administrativo.

> **Aluno(a):** Sara Ribeiro de Lima Mendes Pinto  
> **RGM:** 35556625  
> **Instituição:** Universidade Cruzeiro do Sul  
> **Disciplina:** Projeto Integrador Transdisciplinar em Engenharia de Software II

## Situação atual

- **Situação 1 — entregue:** planejamento revisado, UML (19 diagramas), banco (12 tabelas), dicionário de dados e IHC em [`documentação/situacao-1/`](documentação/situacao-1/).
- **Situação 2 — entregue:** back-end Flask (MVC), front-end puro (HTML/CSS/JS), 55 testes automatizados e manual em [`situacao-2/`](situacao-2/). Deploy: front-end na Vercel, back-end (somente API, `SERVE_FRONTEND=0`) no Railway e banco + imagens no Supabase — configuração em `railway.toml` e `nixpacks.toml`.
- **Situação 3 — em finalização:** laudo de qualidade preenchido e consolidação das cinco avaliações em [`documentação/situacao-3/`](documentação/situacao-3/), com evidências antes/depois das melhorias em [`documentação/MELHORIAS/`](documentação/MELHORIAS/); vídeo de validação e relatório final pendentes.

| Item | Onde encontrar |
|---|---|
| UML completo | [`documentação/situacao-1/uml/`](documentação/situacao-1/uml/) (19 diagramas) + [`UML completo em PDF`](documentação/situacao-1/UML-Completo.pdf) (21 diagramas) + [`modelo-DER`](documentação/situacao-1/banco/modelo-DER.png) e [`modelo-logico`](documentação/situacao-1/banco/modelo-logico.png) |
| Requisitos e escopo revisados | [`documentação/situacao-1/Escopo revisado.pdf`](documentação/situacao-1/Escopo%20revisado.pdf) (e `.docx`/`.md`) |
| SQL com 12 tabelas | [`documentação/situacao-1/banco/schema.sql`](documentação/situacao-1/banco/schema.sql) |
| Seed do catálogo demonstrativo | [`documentação/situacao-1/banco/seed.sql`](documentação/situacao-1/banco/seed.sql) |
| Dicionário de dados | [`documentação/situacao-1/banco/dicionario-dados.pdf`](documentação/situacao-1/banco/dicionario-dados.pdf) |
| Mapa conceitual | [`documentação/situacao-1/ihc/mapa-conceitual.png`](documentação/situacao-1/ihc/mapa-conceitual.png) |
| Protótipo navegável | [`documentação/situacao-1/ihc/prototipo/index.html`](documentação/situacao-1/ihc/prototipo/index.html) e [`capturas`](documentação/situacao-1/ihc/prototipo/) |
| Implementação (Situação 2) | [`situacao-2/backend/`](situacao-2/backend/), [`situacao-2/frontend/`](situacao-2/frontend/) e [`situacao-2/tests/`](situacao-2/tests/) |
| Manual do usuário/admin | [`documentação/situacao-2/manual-usuario.pdf`](documentação/situacao-2/manual-usuario.pdf) |
| Evidências dos testes (Situação 2) | [`documentação/evidencias/`](documentação/evidencias/) e [`situacao-2/evidencias/`](situacao-2/evidencias/README.md) |
| Evidências das melhorias (Situação 3) | [`documentação/MELHORIAS/`](documentação/MELHORIAS/) (antes/depois das cinco melhorias) |
| Laudo de qualidade (Situação 3) | [`documentação/situacao-3/laudo-qualidade-modelo.docx`](documentação/situacao-3/laudo-qualidade-modelo.docx) |

## Visão do produto

- **Cliente:** consulta a vitrine, monta o carrinho, informa o CEP, escolhe um horário de entrega, aplica cupom e finaliza o pedido com PIX manual.
- **Administrador:** autentica-se no painel, gerencia produtos, estoque, pedidos, cupons, agenda de entregas, horários e configurações da loja.
- **Entrega:** somente em Araucária/PR, validada pelo código IBGE `4101804` retornado pelo ViaCEP. Frete fixo e prazo configuráveis no admin.
- **Estoque:** todos os produtos ativos aparecem na vitrine, inclusive os esgotados; a compra é bloqueada no backend.
- **Status:** valores persistidos em português do Brasil (`aguardando_pagamento`, `pago`, `em_preparo`, `pronto_para_entrega`, `saiu_para_entrega`, `entregue`, `cancelado`).

## Estrutura do repositório

```text
.
├── documentação/
│   ├── evidencias/             # Capturas, protótipo e log dos testes
│   ├── MELHORIAS/              # Evidências antes/depois das cinco melhorias
│   ├── pit1-atualizado/        # Artefatos do PIT 1 revisados
│   ├── situacao-1/             # Planejamento revisado, UML, banco e IHC
│   │   ├── banco/              # Schema, seed, modelos de dados e dicionário
│   │   ├── ihc/                # Mapa conceitual e protótipo navegável
│   │   └── uml/                # 19 diagramas UML (PlantUML + SVG/PNG)
│   ├── situacao-2/             # Manual do usuário e do administrador
│   └── situacao-3/             # Laudo de qualidade e consolidação de opiniões
├── situacao-2/                 # Implementação
│   ├── backend/                # API MVC, serviços, auth, rate limit, uploads
│   ├── frontend/               # Páginas públicas e painel admin (HTML/CSS/JS puros)
│   ├── tests/                  # 55 testes pytest
│   ├── manual/                 # Manual do usuário/admin (MD/DOCX/PDF)
│   └── evidencias/             # XML JUnit e README das evidências
├── nixpacks.toml               # Build do back-end no Railway
├── railway.toml                # Configuração de deploy do Railway
└── README.md
```

## Stack prevista

| Camada | Tecnologia |
|---|---|
| Front-end | HTML, CSS e JavaScript puros; sem framework, sem build e sem bibliotecas de UI |
| Back-end | Python + Flask, API REST, arquitetura MVC |
| Banco de dados | PostgreSQL 17 no Supabase |
| Deploy | Front-end na Vercel; back-end no Railway |
| Pagamento | PIX manual, com confirmação pelo admin e comprovante via WhatsApp |
| Testes | pytest (back-end); Playwright opcional para capturas de tela |

## Dados que ainda devem ser configurados

| Item | Valor atual |
|---|---|
| Chave PIX | `chave-pix-exemplo@exemplo.com` |
| WhatsApp | `5541999999999` |

O painel administrativo exibirá o aviso: **“Configure os dados reais de PIX e WhatsApp antes de publicar.”**

## Situação 2 e 3

O código da Situação 2 fica em `situacao-2/` (backend, frontend, testes e manual), com o manual também em `documentação/situacao-2/`. O laudo de qualidade da Situação 3 fica em `documentação/situacao-3/`.

## Licença e uso

Projeto acadêmico.
