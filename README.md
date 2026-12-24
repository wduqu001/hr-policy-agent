# HR Policy Agent

An assistant that answers employees' HR questions from the company's own policies, shows its source, and sends the person to HR when the policies don't have the answer.

![The assistant answering a question about splitting vacation, with the policy section shown as the source](docs/demo.png)

> **Everything here is fictional.** Nimbária, its policies and its contacts were invented for this demo. The policies are not legal advice.

*Em português: [proposta para o RH](docs/proposta-rh.md).*

## The problem

HR teams answer the same questions about vacation, sick notes and timesheets every week. The answers exist, but in documents few people open. A general chatbot would reply quickly, and could invent a deadline.

## How it works

```mermaid
flowchart LR
    Q[Question] --> G{Sensitive or<br/>personal data?}
    G -->|yes| C[Point to the right channel]
    G -->|no| P[Policies in force]
    P --> A[Write answer]
    A --> V{Has a real source?}
    V -->|yes| R[Answer + policy, version, section]
    V -->|no| H[Send to HR]
```

- **Sensitive questions stop first.** Health data, ID numbers, harassment reports and personal balances are caught by pattern rules before any model call. The rules reduce exposure; they won't catch every phrasing.
- **Only policies in force are used.** Obsolete versions are never loaded, and two active versions of one policy is an error.
- **No source, no answer.** A model reply that cites nothing, or cites a section that doesn't exist, is discarded.
- **The log keeps outcomes, not questions.** It records status, sources, cost and time.

## Two engines

| | `extractive` (default) | `claude` |
|---|---|---|
| Answer | The policy section, word for word | A short answer written from the policies |
| Finds the section by | Keyword search (BM25) | Reading all the policies |
| Needs | Nothing, runs offline | `ANTHROPIC_API_KEY` |
| Cost | Zero | Estimated under US$1 per 1,000 questions with Claude Haiku 5.5 |

There is no vector database. The whole policy set is under 4,000 characters, so it fits in one prompt. That changes with hundreds of documents.

## Results

40 labelled questions, split in two halves. The search was tuned on `dev` only.

| `extractive` engine | dev | held-out test |
|---|---|---|
| Right source | 15/15 | **12/15** |
| Correct refusal | 5/5 | 5/5 |

The three misses are the useful part. One became an unnecessary handoff. The other two returned the **wrong policy with confidence**: "I was off for 20 days, who pays?" matched the vacation policy because the words overlap. Keyword search can't fix that kind of question, which is the case for the `claude` engine.

The `claude` engine is covered by unit tests with a fake client. **It has not been scored on these questions yet**, so there is no accuracy claim for it here.

One person wrote both the questions and the policies, so expect lower scores with real employees. A pilot should start by collecting their actual questions.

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
export ANTHROPIC_API_KEY=...
uv run hr-agent --engine claude eval       # paid: 40 questions at most
uv run hr-agent --engine claude serve
```

## Before real use

This is a demo that listens on your machine only. A real rollout also needs company sign-in, a rate limit and spending cap, HR sign-off on the policies and answers, a privacy review of the model provider, and a named owner for the content.

## License

[MIT](LICENSE)
