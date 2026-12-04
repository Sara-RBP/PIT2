# Sara Cupcakes — Projeto Integrador Transdisciplinar em Engenharia de Software II

Loja de cupcakes gourmet com entrega em Araucária/PR, pagamento via PIX manual e painel administrativo.

> **Aluno(a):** Sara Ribeiro de Lima Mendes Pinto  
> **RGM:** 35556625  
> **Instituição:** Universidade Cruzeiro do Sul  
> **Disciplina:** Projeto Integrador Transdisciplinar em Engenharia de Software II

## Situação atual

- **Situação 1 — entregue:** planejamento revisado, UML, banco (12 tabelas), dicionário, IHC e relatório em [`documentação/situacao-1/`](documentação/situacao-1/README.md).
- **Situação 2 — entregue:** back-end Flask (MVC), front-end puro (HTML/CSS/JS), 55 testes automatizados e manual em [`situacao-2/`](situacao-2/README.md). Arquitetura de deploy: front-end na Vercel, back-end (somente API, `SERVE_FRONTEND=0`) no Railway e banco + imagens (Supabase Storage) no Supabase — guia em [`situacao-2/deploy.md`](situacao-2/deploy.md).
- **Situação 3 — em coleta:** kit de avaliação por colegas pronto (roteiro, formulários e termo); falta aplicar com cinco colegas, consolidar, corrigir e gerar o laudo de qualidade em [`documentação/situacao-3/`](documentação/situacao-3/README.md).

| Item | Onde encontrar |
|---|---|
| Estrutura de pastas | este README e [`documentação/situacao-1/README.md`](documentação/situacao-1/README.md) |
| Requisitos revisados | [`documentação/situacao-1/requisitos/requisitos-revisados.md`](documentação/situacao-1/requisitos/requisitos-revisados.md) |
| UML completo | [`documentação/situacao-1/uml/`](documentação/situacao-1/uml/) (19 diagramas) + [`modelo-DER`](documentação/situacao-1/banco/modelo-DER.png) e [`modelo-logico`](documentação/situacao-1/banco/modelo-logico.png) em `documentação/situacao-1/banco/` |
| Escopo revisado | [`documentação/situacao-1/Escopo revisado.pdf`](documentação/situacao-1/Escopo%20revisado.pdf) (e `.docx`) |
| SQL com 12 tabelas | [`documentação/situacao-1/banco/schema.sql`](documentação/situacao-1/banco/schema.sql) |
| Seed do catálogo demonstrativo | [`documentação/situacao-1/banco/seed.sql`](documentação/situacao-1/banco/seed.sql) |
| Dicionário de dados | [`documentação/situacao-1/banco/dicionario-dados.pdf`](documentação/situacao-1/banco/dicionario-dados.pdf) |
| Revisão de IHC | [`S1-IHC-01-revisao-ihc.pdf`](documentação/situacao-1/evidencias/S1-IHC-01-revisao-ihc.pdf) |
| Mapa conceitual | [`documentação/situacao-1/ihc/mapa-conceitual.png`](documentação/situacao-1/ihc/mapa-conceitual.png) |
| Protótipo navegável | [`documentação/situacao-1/ihc/prototipo/index.html`](documentação/situacao-1/ihc/prototipo/index.html) e [`capturas`](documentação/situacao-1/ihc/prototipo/) |
| Relatório da Situação 1 | [`documentação/situacao-1/relatorio/Relatorio-Situacao-1.pdf`](documentação/situacao-1/relatorio/Relatorio-Situacao-1.pdf) |
| Evidências da Situação 1 | [`documentação/situacao-1/evidencias/`](documentação/situacao-1/evidencias/) |
| Implementação (Situação 2) | [`situacao-2/backend/`](situacao-2/backend/), [`situacao-2/frontend/`](situacao-2/frontend/) e [`situacao-2/tests/`](situacao-2/tests/) |
| Manual do usuário/admin | [`documentação/situacao-2/manual-usuario.pdf`](documentação/situacao-2/manual-usuario.pdf) |
| Evidências dos testes (Situação 2) | [`evidencias/`](evidencias/) e [`situacao-2/evidencias/`](situacao-2/evidencias/README.md) |
| Kit de testes com colegas (Situação 3) | [`documentação/situacao-3/`](documentação/situacao-3/README.md) |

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
│   ├── situacao-1/             # Planejamento revisado, UML, banco, IHC e relatório
│   │   ├── requisitos/         # Requisitos, regras, contratos de API e rastreabilidade
│   │   ├── uml/                # Diagramas UML (PlantUML + SVG/PNG)
│   │   ├── banco/              # Schema, seed, modelos de dados e dicionário
│   │   ├── ihc/                # Mapa conceitual e protótipo navegável
│   │   ├── relatorio/          # Relatório acadêmico em DOCX e PDF
│   │   ├── evidencias/         # Evidências nomeadas para o relatório final
│   │   └── pit1-atualizado/    # Artefatos do PIT 1 revisados
│   ├── situacao-2/             # Manual do usuário e do administrador
│   └── situacao-3/             # Roteiros, formulários, evidências e laudo
├── evidencias/                 # Log e XML dos testes automatizados
├── situacao-2/                 # Implementação: backend Flask, frontend puro, testes
│   ├── backend/                # API MVC, serviços, auth, rate limit, uploads
│   ├── frontend/               # Páginas públicas e painel admin (HTML/CSS/JS puros)
│   ├── tests/                  # 55 testes pytest (entrega, checkout, admin, storage)
│   ├── deploy.md               # Guia de deploy (Vercel + Railway + Supabase)
│   └── evidencias/             # Registro das capturas e dos testes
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
| Testes | pytest, Playwright, axe e Lighthouse |

## Dados que ainda devem ser configurados

| Item | Valor atual |
|---|---|
| Chave PIX | `chave-pix-exemplo@exemplo.com` |
| WhatsApp | `5541999999999` |

O painel administrativo exibirá o aviso: **“Configure os dados reais de PIX e WhatsApp antes de publicar.”**

## Situação 2 e 3

O código da Situação 2 fica em `situacao-2/` (backend, frontend, testes e deploy) e a documentação em `documentação/situacao-2/`. Os roteiros, formulários e evidências da Situação 3 ficam em `documentação/situacao-3/`. Consulte os READMEs internos para o escopo.

## Licença e uso

Projeto acadêmico. As imagens do catálogo serão geradas por IA para fins demonstrativos e estarão creditadas em `situacao-2/frontend/assets/img/produtos/CREDITOS-IMAGENS.md`.
