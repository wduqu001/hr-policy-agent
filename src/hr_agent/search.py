"""Small BM25 index. A few dozen sections do not need a vector database."""

import math
import re
import unicodedata
from collections import Counter

from .policies import Section

STOPWORDS = set(
    "a o as os um uma uns umas de do da dos das em no na nos nas por para pra pro com sem e ou "
    "que se eu meu minha meus minhas me ao aos qual quais quando quanto quantos quanta quantas como "
    "onde posso pode podem preciso precisa devo deve tenho tem ter ser sao foi fazer faco faz "
    "empresa isso esse essa este esta ate mais ja nao sim sobre voces voce".split()
)
# Words found in any HR question. They help rank sections, but sharing only these is not a match.
GENERIC = set(
    "prazo solicitar pedir pedido direito dia dias ano mes semana hora trabalho trabalhar colaborador "
    "gestor rh portal data inicio fim limite pagar pago pagamento quem salario medico consulta politica "
    "enviar aprovar licenca".split()
)
# Everyday words people use for terms the policies write differently.
SYNONYMS = {
    "folga": "ferias", "descanso": "ferias", "fracionar": "dividir", "parcelar": "dividir",
    "quebrar": "dividir", "consulta": "comparecimento", "exame": "comparecimento",
    "vendo": "vender", "homeoffice": "remoto", "casa": "remoto", "casar": "casamento",
    "faleceu": "luto", "morreu": "luto", "falecimento": "luto", "mudar": "remarcar",
    "adiar": "remarcar", "marcar": "solicitar", "pedir": "solicitar", "mandar": "enviar",
    "timesheet": "folha", "mamografia": "preventivos",
    "papanicolau": "preventivos",
    "nasceu": "nascimento",
    "adotei": "adotar", "recebo": "pagamento", "pago": "pagamento",
}  # fmt: skip


def _stem(word: str) -> str:
    for suffix in ("amento", "imento", "acao", "coes", "ando", "ar", "er", "ir", "as", "os", "es"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[: -len(suffix)]
    return word[:-1] if len(word) > 4 and word[-1] in "aeos" else word


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn")


def tokenize(text: str, expand: bool = False) -> list[str]:
    text = normalize(text).replace("home office", "homeoffice")
    text = re.sub(r"\bexames? d[aeo] (prostata|mama|colo do utero|utero)\b", "exame preventivos", text)
    text = re.sub(r"\bser pai\b", "paternidade", text)
    text = re.sub(r"\b(sou|estou) gestante\b", "maternidade", text)
    text = re.sub(r"\b(?:teve|ganhou) (?:o |um |nosso )?bebe\b", "nascimento", text)
    if "nasc" in text:  # "ficar em casa" with a newborn is not remote work
        text = text.replace("ficar em casa", "")
    words = re.findall(r"[a-z0-9]+", text)
    words = [w for w in words if w not in STOPWORDS]
    if expand:
        words += [SYNONYMS[w] for w in words if w in SYNONYMS]
    return [_stem(w) for w in words]


GENERIC_STEMS = {_stem(w) for w in GENERIC}


class Index:
    def __init__(self, sections: list[Section], k1: float = 1.4, b: float = 0.6):
        self.sections, self.k1, self.b = sections, k1, b
        # Headings carry the topic, so they count three times.
        self.docs = [Counter(tokenize(f"{(s.heading + ' ') * 3}{s.text}")) for s in sections]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.average = sum(self.lengths) / len(self.lengths)
        self.df = Counter(term for doc in self.docs for term in doc)

    def _idf(self, term: str) -> float:
        n = self.df[term]
        return math.log(1 + (len(self.docs) - n + 0.5) / (n + 0.5))

    def search(self, question: str, k: int = 3) -> list[tuple[Section, float]]:
        """Best sections that share at least one topic word with the question.

        Scores are relative to the rarest possible word, so a cutoff keeps its meaning as policies are added.
        """
        rarest = math.log(1 + (len(self.docs) - 0.5) / 1.5)
        terms = set(tokenize(question, expand=True))
        topics = terms - GENERIC_STEMS
        scored = []
        for section, doc, length in zip(self.sections, self.docs, self.lengths, strict=True):
            if not topics & doc.keys():
                continue
            norm = self.k1 * (1 - self.b + self.b * length / self.average)
            score = sum(self._idf(t) * doc[t] * (self.k1 + 1) / (doc[t] + norm) for t in terms if t in doc)
            if score > 0:
                scored.append((section, score / rarest))
        return sorted(scored, key=lambda pair: -pair[1])[:k]
