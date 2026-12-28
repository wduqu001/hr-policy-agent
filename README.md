# HR Policy Agent: fewer repeated questions for HR

[![CI](https://github.com/wduqu001/hr-policy-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/wduqu001/hr-policy-agent/actions/workflows/ci.yml)

**[Leia em português](README.pt-BR.md)**

"Can I split my vacation?" "When is my sick note due?" "I forgot to clock in, now what?"

The answers are already written in your policies. HR Policy Agent gives employees one place to ask, and answers with the text HR wrote: the rule, the policy, its version and its date. When the policies don't cover the question, it sends the person to HR.

![An employee asks about missing work for a preventive exam and gets the rule, with the policy, version and date under it](docs/demo.png)

## What HR gains

| Benefit | In practice |
|---|---|
| **Fewer interruptions** | Employees look up the rule themselves, at any hour. |
| **One answer for everyone** | People read the official text, not a colleague's version of it. |
| **More time for people** | The team keeps its attention for exceptions, difficult moments and real conversations. |
| **Rule changes that spread themselves** | Update the policy once, and the next person who asks gets the new rule. |
| **A record of the source** | Every answer shows which policy, version and date it came from. |

These are the gains it was designed for. They haven't been measured in a company yet, which is what the [4-week pilot](#start-with-a-4-week-pilot) is for.

## A normal day, before and after

| | Today | With the assistant |
|---|---|---|
| Question about vacation | Message HR and wait | Read the rule right away |
| A rule changed | Explain it again to each person | Update the policy once |
| Sick note sent to the wrong place | HR explains where to send it | The page points to the right channel |
| A delicate situation | Talk to HR | Talk to HR |

## How much time is it worth?

> questions per week × minutes each × 4.3 ÷ 60 = **hours per month**

For example, 30 questions a week at 6 minutes each take about 13 hours a month. Those numbers are made up, so count your own for two weeks. The minutes include getting back to what you were doing.

## HR stays in control

- **You write the answers.** In the default mode, employees see your policy text word for word.
- **You make the decisions.** It doesn't approve requests, grant exceptions or look up anyone's balance or salary.
- **You handle what needs a person.** Harassment reports, health data and pregnancy loss are pointed to the right channel. A word filter does this, so it misses some phrasings.
- **Questions stay in the company.** The default mode uses no AI and sends nothing outside. The log records the outcome, never the question.

## Start with a 4-week pilot

| Week | What happens |
|---|---|
| 1 | HR gathers the current policies and 30 real questions, without names |
| 2 | HR checks the answers, and IT publishes it internally with a login |
| 3 and 4 | 5 to 10 employees use it and note what worked |

It takes HR about 2 hours a week. At the end, HR decides whether it was worth it. The [full proposal](docs/proposta-rh.md) is in Portuguese, ready to adapt.

## Try it in a minute

You need [uv](https://docs.astral.sh/uv/). No account, key or cost.

```bash
git clone https://github.com/wduqu001/hr-policy-agent.git
cd hr-policy-agent
uv sync
uv run hr-agent serve
```

Open http://127.0.0.1:8000 and ask "Posso dividir minhas férias?". To use your own policies, replace the files in [`policies/`](policies) and restart it. Do the same whenever a rule changes.

## How reliable is it?

Tested on 90 questions about a fictional company, in December 2026:

| | Default mode | Optional AI mode |
|---|---|---|
| Found the right policy | 49 of 52 | 52 of 52 |
| Declined what it shouldn't answer | 32 of 38 | 38 of 38 |

It makes mistakes, mostly by showing a passage that shares a word with the question. That's why every answer shows its source and a way to reach HR. Expect lower scores with real questions, because the project's author wrote these. In the AI mode, 4 of 156 answers cited the right policy but had problems in the text.

The AI mode writes short answers with Claude and sends the question to a provider abroad. Get legal approval before using it.

## Good to know

- This is a working demo that runs on one computer. A company rollout needs a login, a privacy review and someone in HR who owns the content.
- It's in Portuguese and follows Brazilian labour law.
- Nimbária and its policies are fictional, and nothing here is legal advice.

## For developers

Python, FastAPI, keyword search and an optional Claude engine, with an evaluation set and tests that run in CI. See [how it works and how it was tested](docs/technical.md).

[MIT license](LICENSE)
