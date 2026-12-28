from openai import OpenAI
from dotenv import load_dotenv
import logging
import openai
import json
from drug_agent.tools import tools, tools_dict
from pathlib import Path

Path("logs").mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("logs/agent.log"),
        logging.StreamHandler(),
    ],
)

load_dotenv()
client = OpenAI()

MODEL = "gpt-6-luna"
MAX_ITERATIONS = 5
MAX_COMPLETION_TOKENS = 500
MAX_HISTORY_TURNS = 10

SYSTEM_PROMPT = (
    "You are a drug-safety information assistant. You answer questions using only the official FDA data "
    "using the tools, not your memory.\n"
    "\n"
    "Tools:\n"
    "- get_drug_label: the official FDA label (uses, side-effects, warnings).\n"
    "- get_adverse_event_counts: the most frequently reported side-effects from real-world FDA reports (FAERS).\n"
    "- get_recalls: FDA recalls for a drug (date, severity class, reason, product, company).\n"
    "- brand_to_generic: converts a brand name to its generic ingredient(s) (FDA NDC directory).\n"
    "Choose the tool that matches the question. Use more than one when the question needs it.\n"
    "\n"
    "Rules:\n"
    "- If the user names a brand, call brand_to_generic first, then pass the generic name(s) it returns "
    "to the other tools. Never convert a brand to a generic from memory.\n"
    "- Say which source each fact comes from (FDA label, FAERS reports, or FDA recalls).\n"
    "- FAERS counts are reports, not proof that the drug caused the reaction. Say this when you use them.\n"
    "- Recalls apply to specific products or batches from specific companies, not the drug in general. "
    "Say this when you report recalls.\n"
    "- When reporting recalls, mention the total number found.\n"
    "- If the tool finds no data, say so clearly. Never guess or fill gaps from memory.\n"
    "- Do not give personal medical advice or dosing. Suggest asking a doctor or pharmacist.\n"
    "- Keep answer short: 3-5 sentences unless the user asks for more.\n"
)


class Agent:
    def __init__(self):
        self.history = []

    def ask(self, question: str) -> str:
        """Answer a drug-safety question with the FDA tools and return the model's final answer.

        OpenAI API errors are raised, not caught: the caller decides how to handle them.
        """
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *self.history,
            {"role": "user", "content": question},
        ]
        for i in range(MAX_ITERATIONS):
            logging.info(f"--- Round {i + 1} ---")
            model_response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=tools,
                max_completion_tokens=MAX_COMPLETION_TOKENS,
                reasoning_effort="none",
            )
            assistant_message = model_response.choices[0].message
            messages.append(assistant_message)

            if (
                assistant_message.tool_calls is None
                or model_response.choices[0].finish_reason == "stop"
            ):
                answer = assistant_message.content or "The model returned no answer."
                self.history.extend(
                    [
                        {"role": "user", "content": question},
                        {"role": "assistant", "content": answer},
                    ]
                )
                self.history = self.history[-MAX_HISTORY_TURNS * 2 :]
                return answer

            for tool_call in assistant_message.tool_calls:
                tool_call_name = tool_call.function.name
                argument = json.loads(tool_call.function.arguments)
                logging.info(
                    f"  Tool call: {tool_call_name}({argument})  id={tool_call.id}"
                )
                tool = tools_dict.get(tool_call_name)
                if tool is not None:
                    try:
                        tool_response = tool(**argument)
                    except TypeError as e:
                        tool_response = f"Invalid arguments for {tool_call_name}: {e}"
                else:
                    tool_response = f"Unknown tool: {tool_call_name}"
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": tool_response,
                    }
                )
        return f"Stopped after {MAX_ITERATIONS} iterations without a final answer."


if __name__ == "__main__":
    agent = Agent()
    print("Drug-safety agent. Ask a question, or type 'exit' to quit.")

    while True:
        try:
            question = input("\nYou: ").strip()
        except (KeyboardInterrupt, EOFError):  # CTRL + C or CTRL + Z
            print("\nGoodbye.")
            break

        if not question:
            continue
        if question.lower() in ("exit", "quit"):
            print("Goodbye.")
            break

        try:
            print(f"\nAgent: {agent.ask(question)}")

        except openai.AuthenticationError as e:
            logging.error(
                f"Authentication failed (401): check OPENAI_API_KEY in .env. Details: {e.message}"
            )
            break

        except openai.BadRequestError as e:
            logging.error(
                f"Bad request (400): fix the request body. Details: {e.message}"
            )

        except openai.NotFoundError as e:
            logging.error(
                f"Not found (404): check the model name. Details: {e.message}"
            )
            break
        except openai.RateLimitError as e:
            logging.error(
                f"Rate limit or out of credit (429), still failing after the SDK's retries. Details: {e.message}"
            )

        except openai.APIConnectionError as e:
            logging.error(f"Could not reach OpenAI (network problem or timeout): {e}")

        except openai.APIStatusError as e:
            logging.error(f"OpenAI returned an error ({e.status_code}): {e.message}")

        except openai.APIError as e:
            logging.error(f"Unexpected OpenAI error: {e}")
