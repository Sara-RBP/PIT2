# Evidências — Situação 2

Registro das comprovações de execução da Situação 2.

## Testes automatizados

| Arquivo | Conteúdo |
|---|---|
| [`S2-TESTE-01-testes.xml`](S2-TESTE-01-testes.xml) | Relatório JUnit da suíte completa. |
| [`../../documentação/evidencias/S2-TESTE-01-testes.log`](../../documentação/evidencias/S2-TESTE-01-testes.log) | Log da execução: **55 testes aprovados**. |

Para reproduzir:

```bash
cd situacao-2
pytest -v --no-header --junitxml=evidencias/S2-TESTE-01-testes.xml
```

## Capturas de tela

As 19 capturas da validação visual foram produzidas contra o back-end local com
PostgreSQL semeado, ViaCEP real e o front-end puro, e estão incorporadas ao
relatório final do PIT 2. Os fluxos registrados são:

1. Vitrine com o catálogo completo;
2. Detalhe do produto;
3. Produto esgotado (selo e botão desabilitado);
4. Carrinho vazio;
5. Carrinho com itens;
6. Checkout preenchido com CEP validado;
7. Revisão do pedido com cupom;
8. Pedido confirmado com PIX;
9. Consulta pública do pedido;
10. Painel — visão geral;
11. Painel — pedidos;
12. Detalhe do pedido;
13. Confirmação de pagamento;
14. Painel — produtos;
15. Painel — categorias;
16. Painel — cupons;
17. Painel — horários;
18. Painel — configurações;
19. Erro de CEP fora da área de entrega.

> **Vídeo de demonstração:** as instruções do PIT 2 exigem vídeo **narrado,
> com pelo menos 5 minutos**; grave a jornada com uma ferramenta externa de
> captura de tela.
