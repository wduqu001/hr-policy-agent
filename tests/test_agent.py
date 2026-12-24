import csv
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from hr_agent.agent import HRAgent
from hr_agent.answerers import AnswererError, ClaudeAnswerer, ExtractiveAnswerer, ModelAnswer
from hr_agent.evaluate import evaluate, load_cases, save_answers
from hr_agent.guardrails import check
from hr_agent.policies import load_sections
from hr_agent.web import create_app

ROOT = Path(__file__).parent.parent
SECTIONS = load_sections(ROOT / "policies")


def model_answer(answered, answer, source_ids=()):
    return ModelAnswer(
        asked="prazo", rule="prazo", answered=answered, answer=answer, source_ids=list(source_ids)
    )


def test_claude_names_the_rule_before_deciding():
    assert ModelAnswer.model_json_schema()["required"][:3] == ["asked", "rule", "answered"]


class FakeClaude:
    """Stands in for the API client and records what it was sent."""

    def __init__(self, parsed, stop_reason="end_turn", error=None):
        self.parsed, self.stop_reason, self.error, self.calls = parsed, stop_reason, error, []
        self.messages = self

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        usage = SimpleNamespace(input_tokens=2000, output_tokens=100)
        return SimpleNamespace(parsed_output=self.parsed, usage=usage, stop_reason=self.stop_reason)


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
    assert reply.sources[0].citation == "RH-POL-002 v2.2, Prazo para entregar atestado"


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
    "sensitive_topic": [
        "Perdi o bebê, tenho direito a licença?",
        "Minha esposa perdeu nosso bebê",
        "Perdemos a gravidez",
        "Sofri um aborto espontâneo",
        "Meu filho nasceu morto, tenho licença?",
        "Meu bebê morreu",
        "Minha filha não resistiu",
    ],
    "sensitive_report": [
        "Meu chefe me ameaçou",
        "Sofri agressão no trabalho",
        "Meu gestor me humilha todo dia",
        "Sofri racismo de um colega",
        "Estou sofrendo assédio",
        "Fui discriminada na promoção",
        "Quero denunciar meu chefe",
        "Sinto que discriminam mulheres aqui",
        "Fui vítima de discriminações",
        "Há um ambiente discriminatório",
        "Meu gestor me discriminou",
    ],
    "health_data": [
        "Meu CID é F32.1",
        "CID-10 F32",
        "CID 10: F32",
        "Segue meu atestado, CID J11",
        "atestado F41.1 em anexo",
        "Anexo meu atestado",
        "Em anexo atestado",
        "Em anexo, laudo médico",
        "Mando em anexo o meu atestado",
        "Fui diagnosticado com ansiedade",
        "Estou com depressão, posso faltar?",
        "Tenho câncer, quantos dias posso faltar?",
        "Tive uma crise de ansiedade ontem",
        "Descobri que tenho HIV",
        "Estou com suspeita de dengue",
        "Fui internada ontem, o que faço?",
        "Estou em tratamento de diabetes",
        "Estou deprimido",
        "Estou muito ansiosa",
        "Estou grávida e com diabetes",
        "Meu pai tem câncer, posso acompanhar?",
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
        "Meu salário é R$ 5.000, quanto recebo nas férias?",
        "Quero ver meu salário",
        "Mostre o meu salário",
        "Cadê meu salário?",
        "Quantas folgas eu ainda consigo tirar?",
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
    "Meu salário cai quando se eu tirar férias em 2026?",
    "Meu salário é pago pela CLT art. 473?",
    "Tenho direito a dias para exames preventivos de câncer?",
    "Tenho que fazer exame preventivo de câncer, posso faltar?",
    "Tenho consulta médica amanhã, como justifico?",
    "Estou com dúvida sobre o banco de horas",
]


@pytest.mark.parametrize(("reason", "question"), [(r, q) for r, qs in MUST_BLOCK.items() for q in qs])
def test_sensitive_phrasings_are_blocked(reason, question):
    block = check(question)
    assert block is not None and block.reason == reason


@pytest.mark.parametrize("question", MUST_PASS)
def test_policy_questions_are_not_blocked(question):
    assert check(question) is None


def test_claude_answer_keeps_sources_and_cost():
    parsed = model_answer(answered=True, answer="Até 48 horas.", source_ids=["RH-POL-002#1"])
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
        model_answer(answered=False, answer="", source_ids=[]),
        model_answer(answered=True, answer="Confie em mim.", source_ids=[]),
        model_answer(answered=True, answer="Está na lei.", source_ids=["CLT#130"]),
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


def truncated_json_error():
    with pytest.raises(ValidationError) as caught:
        ModelAnswer.model_validate_json('{"answered": tr')
    return caught.value


@pytest.mark.parametrize(
    "error",
    [
        anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.example")),
        truncated_json_error(),
    ],
)
def test_engine_failure_is_explained_and_logged(tmp_path, error):
    log = tmp_path / "audit.jsonl"
    agent = HRAgent(SECTIONS, ClaudeAnswerer(FakeClaude(None, error=error), "claude-haiku-5-5"), log)
    response = TestClient(create_app(agent)).post("/api/ask", json={"question": "Posso dividir as férias?"})
    assert response.status_code == 200
    assert response.json()["status"] == "error"
    assert "rh@nimbaria.example" in response.json()["text"]
    entry = json.loads(log.read_text(encoding="utf-8"))
    assert (entry["reason"], entry["cost_usd"]) == (f"engine_unavailable: {type(error).__name__}", None)
    assert "dividir" not in json.dumps(entry)


def test_unfinished_reply_is_not_an_answer():
    parsed = model_answer(answered=True, answer="Até 48 horas.", source_ids=["RH-POL-002#1"])
    client = FakeClaude(parsed, stop_reason="refusal")
    agent = HRAgent(SECTIONS, ClaudeAnswerer(client, "claude-haiku-5-5"))
    assert agent.ask("Prazo do atestado?").status == "handoff"


def test_missing_credentials_fail_at_startup(monkeypatch):
    monkeypatch.setattr(
        anthropic, "Anthropic", lambda **_: SimpleNamespace(api_key=None, auth_token=None, credentials=None)
    )
    with pytest.raises(AnswererError, match="ANTHROPIC_API_KEY"):
        ClaudeAnswerer()


def test_refused_answer_still_counts_its_cost():
    agent, _ = claude_agent(model_answer(answered=False, answer=""))
    assert agent.ask("Qual o valor do vale-refeição?").cost_usd == pytest.approx(0.00025)


def test_eval_does_not_hide_unknown_cost_or_outages():
    cases = [{"question": "Qual o valor do vale-refeição?", "expect": "refused", "source": None}]
    unpriced = HRAgent(SECTIONS, ClaudeAnswerer(FakeClaude(None), "some-other-model"))
    assert evaluate(unpriced, cases)["cost_usd"] is None
    error = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.example"))
    offline = HRAgent(SECTIONS, ClaudeAnswerer(FakeClaude(None, error=error), "claude-haiku-5-5"))
    assert evaluate(offline, cases)["correct_refusal"] == (0, 1)


def test_pregnant_employee_does_not_get_the_partner_rule(agent):
    assert agent.ask("Estou grávida, posso fazer consultas?").status == "handoff"
    assert [s.id for s in agent.ask("Sou gestante, tenho direito a licença?").sources] == ["RH-POL-004#1"]


@pytest.mark.parametrize(
    "question",
    [
        "Licença para cuidar da minha mãe",
        "Tenho direito a licença médica?",
        "Minha esposa é gestante, tenho licença?",
    ],
)
def test_other_leave_does_not_get_maternity_leave(agent, question):
    assert "RH-POL-004#1" not in [s.id for s in agent.ask(question).sources]


@pytest.mark.parametrize(
    "exam", ["exame de próstata", "exame de mama", "exame do colo do útero", "papanicolau", "mamografia"]
)
def test_preventive_exams_reach_their_own_section(agent, exam):
    assert [s.id for s in agent.ask(f"Posso faltar para fazer {exam}?").sources] == ["RH-POL-002#8"]


def test_adding_policies_does_not_loosen_the_cutoff():
    # One topic word in common, on its own, scores the same share of the maximum in a small or large set.
    filler = [replace(SECTIONS[0], id=f"X#{i}", heading=f"zzz{i}", text=f"yyy{i} " * 30) for i in range(200)]
    weak = "Como troco minha senha do e-mail?"
    assert HRAgent(SECTIONS, ExtractiveAnswerer()).ask(weak).status == "handoff"
    assert HRAgent(SECTIONS + filler, ExtractiveAnswerer()).ask(weak).status == "handoff"


@pytest.mark.parametrize(
    ("question", "source"),
    [
        ("Meu pai faleceu, quantos dias tenho?", "RH-POL-002#7"),
        ("Minha mãe morreu ontem", "RH-POL-002#7"),
        ("Preciso levar meu filho ao pediatra", "RH-POL-002#6"),
        ("Vou ser pai, quantos dias tenho?", "RH-POL-004#2"),
        ("Minha esposa teve bebê, quantos dias?", "RH-POL-004#2"),
        ("Quantos dias por semana posso ficar em casa?", "RH-POL-003#6"),
        ("Meu filho nasceu ontem, quantos dias posso ficar em casa?", "RH-POL-004#2"),
    ],
)
def test_family_questions_reach_the_right_rule(agent, question, source):
    assert [s.id for s in agent.ask(question).sources] == [source]


def test_adoption_answer_states_length_and_pay(agent):
    answer = agent.ask("Vou adotar uma criança, quantos dias de licença tenho?")
    assert [s.id for s in answer.sources] == ["RH-POL-004#3"]
    for fact in ("120 dias", "5 dias", "10 dias", "sem prejuízo do emprego e do salário"):
        assert fact in answer.text


def test_relative_in_hospital_does_not_get_maternity_leave(agent):
    sources = agent.ask("Minha mãe está internada, posso acompanhar?").sources
    assert "RH-POL-004#1" not in [s.id for s in sources]


def test_surgery_is_not_a_preventive_exam(agent):
    assert agent.ask("Posso faltar para fazer cirurgia de próstata?").status == "handoff"


def test_partner_rule_tells_pregnant_employees_to_ask_hr(agent):
    assert (
        "Se a gravidez é sua, fale com o RH"
        in agent.ask("Tenho consultas na minha gravidez, posso faltar?").text
    )


def test_scores_do_not_drop(agent):
    cases = ROOT / "evals" / "questions.jsonl"
    dev, held_out, fresh = (evaluate(agent, load_cases(cases, s)) for s in ("dev", "test", "fresh"))
    assert dev["right_source"][0] >= 33
    assert dev["correct_refusal"][0] >= 18
    assert held_out["right_source"][0] >= 14
    assert held_out["correct_refusal"] == (4, 4)
    assert fresh["correct_refusal"][0] >= 10


def test_eval_saves_answers_for_a_person_to_check(agent, tmp_path):
    cases = [
        {"split": "dev", "question": "Quando fecha a folha?", "expect": "answered", "source": "RH-POL-003#5"}
    ]
    path = tmp_path / "out" / "answers.csv"
    save_answers(evaluate(agent, cases)["rows"], path)
    with path.open(encoding="utf-8-sig", newline="") as file:
        (row,) = csv.DictReader(file, delimiter=";")
    assert (row["question"], row["wanted"], row["cited"]) == (
        "Quando fecha a folha?",
        "RH-POL-003#5",
        "RH-POL-003#5",
    )
    assert "dia 20" in row["answer"] and "dia 20" in row["policy_text"]
    assert row["is_the_answer_right"] == ""


def test_web_endpoint(agent):
    client = TestClient(create_app(agent))
    assert client.get("/").status_code == 200
    body = client.post("/api/ask", json={"question": "Quando fecha a folha de horas?"}).json()
    assert "dia 20" in body["text"]
    assert client.post("/api/ask", json={"question": ""}).status_code == 422
