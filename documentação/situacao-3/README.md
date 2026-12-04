# Situação 3 — Testes com colegas e laudo de qualidade

Etapa de **verificação e validação** da solução: cinco colegas testam o sistema seguindo um roteiro, preenchem um formulário padronizado e as sugestões pertinentes são corrigidas e documentadas antes da entrega final.

## Estrutura

| Área | Conteúdo |
|---|---|
| `roteiros/` | Roteiro de teste com 12 tarefas e dados de entrada; roteiro do vídeo de validação. |
| `formularios/` | Formulário de avaliação e termo de participação (DOCX e PDF prontos para imprimir). |
| `evidencias/` | Consolidação das respostas, registro de correções, capturas e laudo final. |

## Como conduzir a avaliação

1. **Preparar o ambiente** — suba a aplicação da Situação 2 seguindo o
   “Como executar” de [`situacao-2/README.md`](../../situacao-2/README.md):
   preparar o banco com `schema.sql` e `seed.sql`, exportar `DATABASE_URL` e
   rodar `python3 backend/run.py`.

   A loja fica em `http://127.0.0.1:5000`. Credenciais de demonstração: `admin@saracupcakes.com.br` / `SaraAdmin@2026`.

2. **Imprimir os instrumentos** — `formularios/Formulario-Avaliacao-S3.pdf` (um por colega) e `formularios/Termo-Participacao-S3.pdf`.

3. **Aplicar o roteiro** — siga `roteiros/roteiro-de-teste.md` com cada colega, sem induzir respostas. Registre no formulário:

   - Nome do avaliador e data;
   - **O que funcionou**;
   - **O que falhou**;
   - **O que não foi testado**;
   - **Sugestões**.

4. **Consolidar** — preencha `evidencias/consolidacao-modelo.md` com as ocorrências (classificação A/B/C) e o resumo quantitativo.

5. **Corrigir** — aplique as correções pertinentes no código e registre **todas** em `evidencias/registro-de-correcoes.md` (arquivo, commit e situação).

6. **Reverificar** — rode `pytest -q` em `situacao-2/` e a jornada de navegador; depois preencha `laudo-qualidade-modelo.md` e grave o vídeo de validação seguindo `roteiros/roteiro-video.md` (máximo 5 minutos).

7. **Anexar ao relatório final** — os formulários respondidos, a consolidação, o registro de correções e o laudo compõem os anexos da Situação 3 no relatório do PIT 2.

## Regras

- Os dados preenchidos são fictícios e acadêmicos (ver termo de participação).
- Nenhuma informação de contato dos colegas é publicada — apenas nome e data.
- O vídeo não pode exceder **5 minutos**.
- As correções devem ser documentadas e reexecutadas antes de fechar a etapa.

## Estado

- [x] Instrumentos prontos (roteiro, formulários, termo e modelos de consolidação/laudo).
- [ ] Coleta com os cinco colegas (aguardando sessões de teste).
- [ ] Correções, laudo de qualidade e vídeo de validação.
