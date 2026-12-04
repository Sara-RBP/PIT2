"""Erros de API padronizados em português do Brasil."""

from __future__ import annotations

from flask import jsonify

MESSAGES = {
    "CEP_INVALIDO": (400, "Informe um CEP válido com 8 dígitos."),
    "CEP_NAO_ENCONTRADO": (404, "CEP não encontrado. Confira os números e tente novamente."),
    "SERVICO_CEP_INDISPONIVEL": (503, "Não foi possível consultar o CEP agora. Tente novamente em instantes."),
    "ENDERECO_NAO_ATENDIDO": (422, "No momento realizamos entregas apenas em Araucária/PR."),
    "SLOT_INDISPONIVEL": (409, "O horário escolhido não está mais disponível. Escolha outro."),
    "PRODUTO_INDISPONIVEL": (409, "Este produto está esgotado no momento."),
    "ESTOQUE_INSUFICIENTE": (409, "A quantidade solicitada não está disponível."),
    "PRODUTO_NAO_ENCONTRADO": (404, "Produto não encontrado."),
    "CUPOM_INVALIDO": (422, "Cupom inválido ou expirado."),
    "CUPOM_ESGOTADO": (409, "Este cupom atingiu o limite de usos."),
    "PEDIDO_MINIMO_NAO_ATINGIDO": (422, "O valor mínimo para entrega não foi atingido."),
    "PEDIDO_NAO_ENCONTRADO": (404, "Pedido não encontrado. Confira o número e o e-mail."),
    "PEDIDO_EXPIRADO": (409, "Este pedido expirou. Faça um novo pedido."),
    "TRANSICAO_INVALIDA": (409, "Esta mudança de status não é permitida."),
    "CREDENCIAIS_INVALIDAS": (401, "E-mail ou senha incorretos."),
    "NAO_AUTORIZADO": (401, "Faça login para continuar."),
    "ACESSO_NEGADO": (403, "Você não tem permissão para esta ação."),
    "DADOS_INVALIDOS": (400, "Verifique os dados informados."),
    "CONFIGURACAO_INVALIDA": (422, "Revise as configurações da loja."),
    "SERVICO_INDISPONIVEL": (503, "Serviço temporariamente indisponível. Tente novamente."),
    "NAO_ENCONTRADO": (404, "Recurso não encontrado."),
    "METODO_NAO_PERMITIDO": (405, "Método não permitido."),
    "LIMITE_REQUISICOES": (429, "Muitas tentativas. Aguarde um minuto e tente novamente."),
    "ARQUIVO_INVALIDO": (400, "Envie uma imagem WebP, PNG ou JPG de até 4 MB."),
    "UPLOAD_IMAGEM_FALHOU": (502, "Não foi possível salvar a imagem. Tente novamente em instantes."),
}


class ApiError(Exception):
    def __init__(self, code: str, *, details=None, message: str | None = None, status: int | None = None):
        self.code = code
        default_status, default_message = MESSAGES.get(code, (400, "Não foi possível concluir a operação."))
        self.status = status or default_status
        self.message = message or default_message
        self.details = details or []
        super().__init__(self.message)

    def to_response(self):
        return (
            jsonify(
                {
                    "error": {
                        "code": self.code,
                        "message": self.message,
                        "details": self.details,
                    }
                }
            ),
            self.status,
        )


def invalid(field: str, message: str, code: str = "DADOS_INVALIDOS") -> ApiError:
    return ApiError(code, details=[{"field": field, "message": message}])
