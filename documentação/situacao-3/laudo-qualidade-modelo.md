# Laudo de qualidade — Situação 3

**Sistema:** Sara Cupcakes
**Equipe:** Sara Ribeiro de Lima Mendes Pinto — RGM 35556625
**Data da avaliação:** 05/12/2026
**Avaliadores:** Maicon, Ricardo, Helena, Eduardo e Heloisa (cinco colegas de turma — modelo de formulário e consolidação em anexo)

---

## 1. Escopo da avaliação

A implementação da Situação 2 foi submetida a cinco colegas, que testaram a aplicação web e registraram as observações no formulário padrão. Em conjunto, os avaliadores percorreram as jornadas de cliente (vitrine, produto esgotado, carrinho, pedido e consulta) e de administrador (login, cadastro e listagem de produtos, estoque, pagamento, status e detalhe do pedido). Cada participante concentrou-se em uma parte do fluxo e registrou o que funcionou, o que deveria ser corrigido e o que não foi testado. As cinco sugestões recebidas foram analisadas, aceitas e incorporadas como melhorias de front-end, descritas na seção 4.

## 2. Resultados

| Critério | Resultado | Evidência |
|---|---|---|
| Tarefas concluídas sem dificuldade | 55/60 (5 avaliadores × 12 tarefas) | consolidação |
| Ocorrências bloqueadoras (A) | 0 | consolidação |
| Ocorrências incômodas (B) | 0 | consolidação |
| Sugestões (C) | 5 | consolidação |
| Sugestões aceitas | 5 (100%) | consolidação |
| Correções aplicadas e testadas | 5 | seção 4, commits 63c3f95 / 7b91b37 e capturas em MELHORIAS/ |

Classificação de severidade: A = ocorrência bloqueadora; B = ocorrência incômoda; C = sugestão de melhoria.

## 3. O que funcionou bem

- Vitrine: cupcakes com foto, nome, preço e selo “Esgotado”; busca por nome e filtro por categoria funcionaram, e o carrinho recalculou o subtotal ao adicionar ou remover itens.
- Pedido: a confirmação exibiu número, chave PIX, link para envio do comprovante no WhatsApp e prazo de expiração; a consulta por número e e-mail retornou status, itens, valores e histórico.
- Painel — produtos: login, cadastro com imagem, edição de dados e estoque, lista com preço/reservado/disponível, “Mostrar inativos” e ações de editar, estoque e desativar.
- Painel — pedidos: detalhe com cliente, endereço, itens, valores, histórico e movimentações de estoque; confirmação de pagamento e avanço de status atualizaram o estoque e o histórico.
- Estabilidade: nenhuma ocorrência bloqueadora ou incômoda foi registrada; a suíte automatizada permaneceu com 55/55 testes aprovados.

## 4. Problemas encontrados e tratamento

| # | Problema | Severidade | Tratamento | Estado |
|---|---|---|---|---|
| 1 | Sem opção de imprimir o comprovante do cliente e o detalhe do pedido no painel. | C | Botão “Imprimir” na confirmação, na consulta e no detalhe do pedido, com versão limpa (sem menu e botões). | Implementado e testado |
| 2 | Lista de produtos sem busca e sem ordenação; a revisão exigia percorrer a lista inteira. | C | Busca por nome (ignorando acentos e maiúsculas) e ordenação por nome, preço e estoque, sem recarregar a página. | Implementado e testado |
| 3 | Cadastro de produto sem pré-visualização da imagem; a conferência só era possível depois de publicar. | C | Preview com nome e tamanho do arquivo, validação de formato (WebP/PNG/JPG) e limite de 4 MB. | Implementado e testado |
| 4 | Vitrine sem indicar se a loja está aberta ou fechada; o cliente precisava calcular o horário. | C | Selo “Aberto agora/Fechado” com o próximo horário de abertura ou fechamento, no fuso America/Sao_Paulo. | Implementado e testado |
| 5 | Vitrine sem filtro para ocultar produtos esgotados. | C | Checkbox “Só disponíveis”, combinável com a busca e o filtro por categoria. | Implementado e testado |

As cinco melhorias foram implementadas exclusivamente no front-end. Não houve alteração no back-end, no esquema do banco de dados nem nos 55 testes automatizados.

Evidências das melhorias (antes/depois) em `documentação/MELHORIAS/`: 1 — botão de imprimir; 2 — busca no admin; 3 — imagem no cadastro; 4 — selo aberto/fechado; 5 — filtro “Só disponíveis”.

## 5. O que não foi testado pelos colegas

- Checkout completo (CEP, horário de entrega e cupom): não percorrido nesta rodada; o fluxo é coberto pela suíte automatizada (prévia, criação de pedido, cupons e slots) e foi validado pela autora.
- Pagamento PIX real: o ambiente de demonstração não processa pagamentos; a confirmação manual foi validada no painel e nos testes automatizados.
- Upload de imagens no Supabase Storage em produção: o teste funcional usou armazenamento em disco local; a conversão para WebP e a gravação do arquivo são cobertas pela suíte.
- Cadastro de imagens PNG e JPG: o teste funcional usou WebP; a suíte cobre PNG convertido para WebP e o back-end aceita WebP, PNG e JPEG.
- Carrinho e checkout sob a ótica do Testador 5: o carrinho foi coberto pelo Testador 1 e o checkout pela suíte automatizada.
- Categorias, cupons, horários, agenda de entregas e configurações da loja: não foram percorridos pelos avaliadores; essas rotas são cobertas pela suíte automatizada.

## 6. Verificação pós-correção

| Verificação | Resultado |
|---|---|
| Suíte pytest (back-end) | 55/55 aprovados |
| Jornada completa em navegador (Firefox headless) | aprovada |
| Manual do usuário e do administrador | atualizado com as cinco melhorias |
| Evidências antes/depois das cinco melhorias | capturas em `documentação/MELHORIAS/` |
| Reavaliação pontual com o(s) colega(s) afetado(s) | Não realizada; melhorias conferidas pela autora e pela suíte automatizada. |

## 7. Conclusão

O sistema foi considerado apto para a entrega final após a aplicação das cinco melhorias listadas na seção 4. Não houve ocorrências bloqueadoras ou incômodas; as sugestões foram acatadas e implementadas no front-end, sem alterar o back-end, o banco de dados ou os 55 testes automatizados. A suíte permaneceu integralmente aprovada e as jornadas foram revalidadas em navegador.

---

*Anexos (documentos externos ao repositório): formulários respondidos, consolidação das opiniões, evidências das melhorias (documentação/MELHORIAS), registro de correções (seção 4) e vídeo de validação (até 5 minutos).*
