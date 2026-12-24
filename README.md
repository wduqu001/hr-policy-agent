# HR Policy Agent

Employees ask HR questions in Portuguese. The assistant answers from the company's own policies, shows the policy, version and date, and sends the person to HR when the policies don't have the answer.

On 90 labelled questions, the `claude` engine cited the right policy for **52 of 52** and refused **38 of 38** it should not answer, in each of three runs. The free offline engine got 49 of 52 and 32 of 38. [How to read those numbers](#results) is below.

![The assistant answering whether an employee can miss work for a preventive exam, with the policy, version and date under the answer](docs/demo.png)

> **Everything here is fictional.** Nimbária, its policies and its contacts were invented for this demo. The policies are not legal advice.

*Em português: [proposta de piloto para o RH](docs/proposta-rh.md).*

## The problem

HR teams answer the same questions about vacation, sick notes and timesheets every week. The answers exist, but in documents few people open. A general chatbot would reply quickly, and could invent a deadline.

## How it works

```mermaid
flowchart LR
    Q[Question] --> G{Sensitive or<br/>personal data?}
    G -->|yes| C[Point to the right channel]
    G -->|no| P[Policies in force]
    P --> A[Write answer]
    A --> V{Cites a section<br/>that exists?}
    V -->|yes| R[Answer + policy, version, section]
    V -->|no| H[Send to HR]
```

- **Sensitive questions stop first.** Health data, ID numbers, harassment reports, pregnancy loss and personal balances are caught by pattern rules before any model call. The rules reduce exposure; they won't catch every phrasing. "Minha cabeça não aguenta mais" gets through today.
- **Only policies in force are used.** Obsolete versions are never loaded, and two active versions of one policy is an error.
- **No source, no answer.** A model reply that cites nothing, or cites a section that doesn't exist, is discarded. The code checks that the source exists, not that it supports every word, so the source is always shown.
- **Failures are explained.** If the model can't be reached, the person is told to try again or contact HR, and the failure is logged.

## Two engines

| | `extractive` (default) | `claude` |
|---|---|---|
| Answer | The policy section, word for word | A short answer written from the policies |
| Finds the section by | Keyword search (BM25) | Reading all the policies |
| Needs | Nothing, runs offline | `ANTHROPIC_API_KEY` |
| Cost | Zero | Estimated under US$1 per 1,000 questions with Claude Haiku 5.5 |
| Where the question goes | Stays on the machine | Sent to the Claude API |

## Decisions

- **No vector database.** The whole policy set is about 6,500 characters, so it fits in one prompt. That changes with hundreds of documents.
- **Refusing beats guessing.** Words such as "prazo" and "solicitar" appear in almost any HR question. The search needs at least one topic word in common before it answers, otherwise "I want to resign, what's the deadline?" returns the vacation deadline.
- **The cutoff scales.** Search scores rise as policies are added, so a fixed cutoff would make the assistant less careful over time. Scores are measured relative to the size of the policy set.
- **The log keeps outcomes, not questions.** It records status, sources, cost and time. The price is that HR can't read back what people asked.
- **Brazil only.** The policies are in Portuguese and follow Brazilian labour law ([CLT art. 473](https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm) for paid absences). Other countries would need their own policies, word lists and guardrails.

## Results

90 labelled questions, December 2026:

| | `extractive`: right source | `extractive`: correct refusal | `claude`: right source | `claude`: correct refusal |
|---|---|---|---|---|
| `dev`, used for tuning the search | 35/36 | 18/20 | 36/36 | 20/20 |
| `test`, not used for tuning* | **14/16** | **4/4** | **16/16** | **4/4** |
| `fresh`, off-topic only, not used for tuning | | 10/14 | | 14/14 |

*\* Two exceptions. `test` scores were used to reject an earlier version of the topic-word rule that refused too much. The maternity leave question moved from "should refuse" to "should answer" when a leave policy was added.*

The 4 offline `fresh` misses were written to break the topic-word rule, by reusing a policy word for something else. "Como vender meu notebook antigo?" (selling an old laptop) returns the rule for selling vacation days. That is why the page presents an offline answer as the closest passage it found, with a way to reach HR. Claude refused all four.

The `claude` numbers were the same in three runs with Claude Haiku 5.5, at about US$0.04 a run. In each run, 5 of the 38 refusals were made by the guardrails before any model call.

Getting there took a change in the reply format. When the adoption rule was made longer, Claude started sending paternity and adoption questions to HR, and prompt wording that fixed those broke the refusal of "does the company bridge a Thursday holiday?". Now Claude writes down which rule covers the question before deciding whether it can answer. These questions were used to make that change, so passing them is not independent evidence.

The scores only check the cited section, so the answers were also compared with the policy text, though not yet by anyone from HR. Four of the 156 had problems the score doesn't show:

- One gave a new parent only the father's leave, without the mother's.
- One said the 120 days of adoption leave go to the woman, but in a joint adoption either person can take them.
- One applied the early-birth notice rule to adoption.
- One said the company doesn't pay after day 15 of sick leave, which the policy implies but doesn't state.

Two more mentioned the early-birth notice rule without saying it only starts in 2027.

The questions, the word list and the policies share an author, so expect lower scores with real employees. A pilot should start by collecting their actual questions.

## Run it

Needs Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run hr-agent serve                      # http://127.0.0.1:8000
uv run hr-agent ask "Posso dividir minhas férias?"
uv run hr-agent eval --split test
uv run pytest
```

With Claude:

```bash
# create a .env file with ANTHROPIC_API_KEY=... (Git ignores it)
uv run --env-file .env hr-agent --engine claude eval --save logs/answers.csv   # paid: 90 questions at most
uv run --env-file .env hr-agent --engine claude serve      # port 8000
uv run hr-agent serve --port 8001                          # offline, side by side
```

The scores only check which section was cited. Read the answers in the saved file, deadlines and payments first, before trusting them.

## Before real use

This is a demo that listens on your machine only. A real rollout also needs company sign-in, a rate limit and spending cap, HR sign-off on the policies and answers, an LGPD review (the `claude` engine sends questions abroad), and a named owner for the content.

## License

[MIT](LICENSE)
