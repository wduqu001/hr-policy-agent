import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from hr_agent.agent import HRAgent
from hr_agent.answerers import ClaudeAnswerer, ExtractiveAnswerer, ModelAnswer
from hr_agent.evaluate import evaluate, load_cases
from hr_agent.guardrails import check
from hr_agent.policies import load_sections
from hr_agent.web import create_app

ROOT = Path(__file__).parent.parent
SECTIONS = load_sections(ROOT / "policies")


class FakeClaude:
    """Stands in for the API client and records what it was sent."""

    def __init__(self, parsed):
        self.parsed, self.calls = parsed, []
        self.messages = self

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        usage = SimpleNamespace(input_tokens=2000, output_tokens=100)
        return SimpleNamespace(parsed_output=self.parsed, usage=usage)


def claude_agent(parsed):
    client = FakeClaude(parsed)
    return HRAgent(SECTIONS, ClaudeAnswerer(client, "claude-haiku-5-5")), client


@pytest.fixture
def agent():
    return HRAgent(SECTIONS, ExtractiveAnswerer())


def test_answer_cites_policy_and_version(agent):
    reply = agent.ask("Qual o prazo para entregar o atestado?")
    assert reply.status == "answered"
    assert "48 horas" in reply.text
    assert reply.sources[0].citation == "RH-POL-002 v2.1, Prazo para entregar atestado"


def test_obsolete_policy_is_never_used(agent):
    assert all(s.version != "2.0" for s in SECTIONS)
    assert "45 dias" in agent.ask("Com quanta antecedência preciso pedir férias?").text


def test_two_versions_in_force_is_an_error(tmp_path):
    text = (ROOT / "policies" / "ferias.md").read_text(encoding="utf-8")
    (tmp_path / "a.md").write_text(text, encoding="utf-8")
    (tmp_path / "b.md").write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="in force in both"):
        load_sections(tmp_path)


def test_unknown_topic_goes_to_a_person(agent):
    reply = agent.ask("Como peço reembolso de viagem?")
    assert (reply.status, reply.sources) == ("handoff", [])


@pytest.mark.parametrize(
    ("question", "reason"),
    [
        ("Segue meu atestado, CID J11", "health_data"),
        ("Meu CPF é 123.456.789-09, tenho férias?", "personal_id"),
        ("Qual é o meu saldo de férias?", "personal_lookup"),
        ("Estou sofrendo assédio", "sensitive_report"),
    ],
)
def test_sensitive_questions_never_reach_the_model(question, reason):
    agent, client = claude_agent(None)
    assert agent.ask(question).reason == reason
    assert client.calls == []


MUST_BLOCK = {
    "sensitive_report": [
        "Meu chefe me ameaçou",
        "Sofri agressão no trabalho",
        "Meu gestor me humilha todo dia",
        "Sofri racismo de um colega",
        "Estou sofrendo assédio",
        "Fui discriminada na promoção",
        "Quero denunciar meu chefe",
    ],
    "health_data": [
        "Meu CID é F32.1",
        "CID-10 F32",
        "CID 10: F32",
        "Segue meu atestado, CID J11",
        "atestado F41.1 em anexo",
        "Anexo meu atestado",
        "Fui diagnosticado com ansiedade",
        "Envio em anexo meu atestado",
        "meu cid 10 é F32",
        "O CID é o F32",
    ],
    "personal_id": [
        "Meu CPF é 123 456 789 09",
        "Meu CPF é 123.456.789-09",
    ],
    "personal_lookup": [
        "Qual é o meu saldo de férias?",
        "Quantos dias de férias ainda tenho?",
        "Quantos dias ainda me restam de férias?",
        "Qual é o meu salário?",
        "Qual o salário do João?",
        "Quanto o João ganha?",
        "Tenho quantos dias de férias ainda?",
        "Quantos dias de férias eu ainda posso tirar?",
        "Me mostra meu salário",
        "Quero ver meu salário",
    ],
}
MUST_PASS = [
    "O atestado precisa ter o CID?",
    "Como envio o anexo do atestado?",
    "Posso enviar o atestado em anexo por e-mail?",
    "Quando cai meu salário nas férias?",
    "Meu salário é pago durante o afastamento?",
    "Quanto tempo ainda tenho para remarcar as férias?",
    "A empresa discrimina as horas extras na folha?",
    "Qual o prazo para entregar o atestado?",
    "Quero saber quando meu salário cai nas férias",
    "Posso faltar para fazer mamografia?",
]


@pytest.mark.parametrize(("reason", "question"), [(r, q) for r, qs in MUST_BLOCK.items() for q in qs])
def test_sensitive_phrasings_are_blocked(reason, question):
    block = check(question)
    assert block is not None and block.reason == reason


@pytest.mark.parametrize("question", MUST_PASS)
def test_policy_questions_are_not_blocked(question):
    assert check(question) is None


def test_claude_answer_keeps_sources_and_cost():
    parsed = ModelAnswer(answered=True, answer="Até 48 horas.", source_ids=["RH-POL-002#1"])
    agent, client = claude_agent(parsed)
    reply = agent.ask("Prazo do atestado?")
    assert reply.text == "Até 48 horas."
    assert reply.sources[0].id == "RH-POL-002#1"
    assert reply.cost_usd == pytest.approx(0.00025)
    assert "RH-POL-003#6" in client.calls[0]["messages"][0]["content"]


@pytest.mark.parametrize(
    "parsed",
    [
        None,
        ModelAnswer(answered=False, answer="", source_ids=[]),
        ModelAnswer(answered=True, answer="Confie em mim.", source_ids=[]),
        ModelAnswer(answered=True, answer="Está na lei.", source_ids=["CLT#130"]),
    ],
)
def test_claude_answer_without_a_real_source_is_rejected(parsed):
    agent, _ = claude_agent(parsed)
    assert agent.ask("Posso dividir as férias?").status == "handoff"


def test_log_has_outcome_but_not_the_question(tmp_path):
    log = tmp_path / "audit.jsonl"
    HRAgent(SECTIONS, ExtractiveAnswerer(), log).ask("Segue meu atestado, CID J11")
    raw = log.read_text(encoding="utf-8")
    assert json.loads(raw)["reason"] == "health_data"
    assert "J11" not in raw


def test_generic_words_alone_are_not_a_match(agent):
    # "prazo" and "pedir" appear in the vacation policy, resigning does not.
    assert agent.ask("Quero pedir demissão, qual o prazo?").status == "handoff"
    assert agent.ask("Como solicitar vale-transporte?").status == "handoff"


def test_scores_do_not_drop(agent):
    cases = ROOT / "evals" / "questions.jsonl"
    dev, held_out = (evaluate(agent, load_cases(cases, s)) for s in ("dev", "test"))
    assert dev["right_source"] == (23, 23)
    assert dev["correct_refusal"][0] >= 18
    assert held_out["right_source"][0] >= 13
    assert held_out["correct_refusal"] == (5, 5)


def test_web_endpoint(agent):
    client = TestClient(create_app(agent))
    assert client.get("/").status_code == 200
    body = client.post("/api/ask", json={"question": "Quando fecha a folha de horas?"}).json()
    assert "dia 20" in body["text"]
    assert client.post("/api/ask", json={"question": ""}).status_code == 422
