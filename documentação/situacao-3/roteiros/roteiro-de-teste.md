# Roteiro de teste — Situação 3 (Sara Cupcakes)

**Objetivo:** avaliar a implementação da Situação 2 com colegas, sem induzir respostas.
**Sistema sob teste:** loja virtual com entrega agendada em Araucária/PR.
**Perfil do avaliador:** colega de turma, sem conhecimento prévio do projeto.

> Instruções para o aplicador: leia as tarefas em voz alta, deixe o participante
> navegar sozinho e registre no formulário o que ele fez — sem corrigir nem
> explicar o caminho. Use os dados de teste abaixo.

---

## Dados de teste

| Dado | Valor |
|---|---|
| Endereço da loja | informada pelo aplicador (servidor local ou implantada) |
| Admin | `admin@saracupcakes.com.br` / `SaraAdmin@2026` |
| Cupom válido | `BEMVINDO10` |
| CEP válido (Araucária/PR) | `83702-000` |
| CEP fora da área | `80010-010` (Curitiba/PR) |
| Produto esgotado | Sem Glúten de Limão |
| WhatsApp de teste | `(41) 98765-4321` |

## Tarefas — cliente

1. **T1 — Explorar a vitrine.** Abra a loja e diga o que consegue ver. Em seguida, procure o produto "Sem Glúten de Limão" e tente adicioná-lo ao carrinho. *Observar:* o produto aparece? O que acontece ao tentar comprar?
2. **T2 — Buscar e adicionar.** Adicione 2 unidades de "Chocolate Belga" e 1 de "Morango com Cream Cheese" ao carrinho. *Observar:* feedback da ação e badge do carrinho.
3. **T3 — Carrinho.** Abra o carrinho e aumente/diminua quantidades. Remova um item e adicione de novo. *Observar:* clareza dos valores e da taxa de entrega.
4. **T4 — CEP fora da área.** Inicie o checkout e informe o CEP `80010-010`. *Observar:* o que o sistema responde?
5. **T5 — Checkout completo.** Troque para o CEP `83702-000`, preencha os dados de entrega, escolha um horário e aplique o cupom `BEMVINDO10`. Revise e confirme. *Observar:* preenchimento automático do endereço, horários indisponíveis, totais e mensagens.
6. **T6 — Pagamento e consulta.** Na tela de confirmação, localize a chave PIX e o prazo. Depois, saia da página e consulte o pedido usando número e e-mail. *Observar:* facilidade de encontrar as informações.

## Tarefas — administrador

7. **T7 — Login.** Entre no painel com as credenciais de teste. *Observar:* feedback em caso de senha errada (peça para errar a senha uma vez).
8. **T8 — Confirmar pagamento.** Localize o pedido criado nas tarefas anteriores e confirme o pagamento. *Observar:* mudança de status e de estoque.
9. **T9 — Avançar status.** Avance o pedido até "entregue". *Observar:* sequência de status e histórico.
10. **T10 — Estoque.** Aumente o estoque do produto "Sem Glúten de Limão" e veja se ele volta a ficar disponível na vitrine. *Observar:* registro da movimentação.
11. **T11 — Horários.** Bloqueie um horário de entrega com o motivo "Feriado municipal" e libere em seguida. *Observar:* clareza do processo.
12. **T12 — Configurações.** Altere a taxa de entrega e confira se a vitrine reflete o novo valor. *Observar:* consistência entre painel e loja.

## Encerramento

- Pergunte: houve alguma etapa confusa? O que você mudaria?
- Peça para preencher o formulário de avaliação (o que funcionou, o que falhou, o que não foi testado e sugestões).
- Agradeça e registre data/horário da sessão.
