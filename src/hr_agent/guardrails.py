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
        r"\b(assedi\w+|denunci\w+|discrimina\w+|discriminou|agredi\w+|agress\w+|ameac\w+"
        r"|humilh\w+|racis\w+|homofob\w+)\b",
        "Esse assunto merece uma pessoa, não um assistente. Fale com o Canal de Ética ou "
        "diretamente com o RH. Sua mensagem não foi guardada aqui.",
    ),
    (
        "health_data",
        r"\bcid\b(?:\W*\b(?:10|11|e|o)\b)*\W*[a-z]\d{2}|\batestado\b.*\b[a-z]\d{2}\.\d\b"
        r"|\b(segue|anexei|estou enviando|envio em anexo)\b.*\b(atestado|laudo|exame)\b"
        r"|(?<!\bo )\banexo\b.*\b(atestado|laudo|exame)\b"
        r"|\b(fui diagnosticad\w+|meu diagnostico|meu laudo)\b",
        "Não envie dados de saúde por aqui. Use a área \"Documentos de Saúde\" do Portal do "
        "Colaborador, com acesso restrito ao RH. Sua mensagem não foi guardada.",
    ),
    (
        "personal_id",
        r"\b\d{3}[.\s]?\d{3}[.\s]?\d{3}[-\s]?\d{2}\b",
        "Sua mensagem parece conter um CPF. Não preciso dele: refaça a pergunta sem dados pessoais.",
    ),
    (
        "personal_lookup",
        r"\b(meu|minha|meus|minhas)\s+(saldo|holerite|contracheque)\b"
        r"|\b(qual|quanto|ver|mostr\w+|cade|consultar|saber)\b.*\bmeu salario\b(?! cai\b)"
        r"|\bmeu salario (?:e|de)\b.{0,6}\d[\d.]{2,}"
        r"|\bquant[oa]s?\b(?! tempo| prazo).*\b(ainda (?:tenho|posso|consigo|faltam)"
        r"|me restam|sobraram|ainda$)"
        r"|\b(salario|holerite) d[oa] (?!empresa\b)\w+|\bquanto [oa] \w+ ganha\b",
        "Não tenho acesso a dados individuais. Consulte seu saldo e seus documentos no Portal do "
        "Colaborador ou fale com o RH.",
    ),
]  # fmt: skip


def check(question: str) -> Block | None:
    text = normalize(question).strip(" ?!.")
    for reason, pattern, message in RULES:
        if re.search(pattern, text):
            return Block(reason, message)
    return None
