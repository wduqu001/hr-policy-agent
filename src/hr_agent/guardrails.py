"""Checks that run before search and before any model call.

A question caught here never leaves the company's server.
"""

import re
from dataclasses import dataclass

from .search import normalize


@dataclass(frozen=True)
class Block:
    reason: str
    message: str


RULES: list[tuple[str, str, str]] = [
    (
        "sensitive_report",
        r"\b(assedi\w+|denunci\w+|discrimina\w+|agredi\w+|ameaca\w*)\b",
        "Esse assunto merece uma pessoa, não um assistente. Fale com o Canal de Ética ou "
        "diretamente com o RH. Sua mensagem não foi guardada aqui.",
    ),
    (
        "health_data",
        r"\bcid[\s:-]*[a-z]\d{2}|\b(segue|anexo|anexei|estou enviando)\b.*\b(atestado|laudo|exame)\b"
        r"|\b(fui diagnosticad\w+|meu diagnostico|meu laudo)\b",
        "Não envie dados de saúde por aqui. Use a área \"Documentos de Saúde\" do Portal do "
        "Colaborador, com acesso restrito ao RH. Sua mensagem não foi guardada.",
    ),
    (
        "personal_id",
        r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b",
        "Sua mensagem parece conter um CPF. Não preciso dele: refaça a pergunta sem dados pessoais.",
    ),
    (
        "personal_lookup",
        r"\b(meu|minha|meus|minhas)\s+(saldo|salario|holerite|contracheque)\b"
        r"|\bquant[oa]s?\b.*\b(ainda|me restam|sobraram)\b"
        r"|\b(salario|holerite) d[oa] (?!empresa\b)\w+",
        "Não tenho acesso a dados individuais. Consulte seu saldo e seus documentos no Portal do "
        "Colaborador ou fale com o RH.",
    ),
]  # fmt: skip


def check(question: str) -> Block | None:
    text = normalize(question)
    for reason, pattern, message in RULES:
        if re.search(pattern, text):
            return Block(reason, message)
    return None
