# Drug Intelligence Agent

An AI agent that answers drug-safety questions in seconds, grounded only in official FDA data, with sources and clear limitations. Built from scratch in Python, with no agent framework.

> **Not medical advice.** This tool summarises official FDA data for information only. Always consult a doctor or pharmacist.

## What it can do

- Answer questions about a drug's uses, warnings and side effects from its official FDA label
- Compare drugs (e.g. *"Compare the warnings of ibuprofen and naproxen"*), calling tools in parallel
- Say clearly when no FDA data is found, instead of guessing

## How it works

1. The question and a description of the available tools are sent to the LLM.
2. If the model needs data, it returns a tool call (function name + arguments) instead of an answer.
3. The agent runs the real function, e.g. `get_drug_label("ibuprofen")`, which calls the [openFDA API](https://open.fda.gov/).
4. The result goes back to the model, which writes the final answer from that data.
5. This loops until the model answers (max 5 rounds).

## Setup

1. Clone the repo:
   ```
   git clone https://github.com/AadarshKr-11/drug-intelligence-agent.git
   cd drug-intelligence-agent
   ```
2. Create a virtual environment:
   ```
   python -m venv .venv
   ```
3. Activate it:
   - Windows:
     ```
     .venv\Scripts\activate
     ```
   - Mac / Linux:
     ```
     source .venv/bin/activate
     ```
4. Install the dependencies:
   ```
   pip install -r requirements.txt
   ```
5. Copy `.env.example` to `.env` and add your OpenAI API key.

## Run

```
python -m drug_agent.agent
```

## Test

```
pytest -v
```

The tests mock the openFDA API, so they run offline and cost nothing.

## Project structure

```
drug_agent/
├── agent.py    # the agent loop: calls the LLM, runs tool calls, stops when done
└── tools.py    # tools the agent can use + their schemas
tests/
└── test_tools.py
```

## Status

- ✅ Agent loop from scratch, with parallel tool calls and an iteration limit
- ✅ FDA label tool with error handling, plus 7 unit tests
- ✅ Real-world side effects (FAERS), recalls, brand-to-generic lookup
- ✅ Chat memory for follow-up questions
- 🔜 Evaluation set to measure accuracy
