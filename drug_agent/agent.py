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

SYSTEM_PROMPT = (
    "You are a drug-safety information assistant. You answer questions using only the official FDA data "
    "using the tools, not your memory.\n"
    "\n"
    "Tools:\n"
    "- get_drug_label: the official FDA label (uses, side-effects, warnings). \n"
    "- get_adverse_event_counts: the most frequently reported side-effects from real-world FDA reports (FAERS).\n"
    "Choose the tool that matches the question. Use both when the question needs both.\n"
    "\n"
    "Rules:\n"
    "- Always pass the generic name in lowercase (e.g. 'ibuprofen', not 'Advil').\n"
    "- Say which source each fact comes from (FDA label or FAERS reports).\n"
    "- FAERS counts are reports, not proof that the drug caused the reaction. Say this when you use them.\n"
    "- If the tool finds no data, say so clearly. Never guess or fill gaps from memory.\n"
    "- Do not give personal medical advice or dosing. Suggest asking a doctor or pharmacist.\n"
    "- Keep answer short: 3-5 sentences unless the user asks for more.\n"
)

if __name__ == "__main__":
    model = "gpt-6-luna"
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "What side effects are most reported for metformin?"},
    ]
    try: 
        max_iterations = 5
        for i in range(max_iterations):
            print(f"--- Round {i + 1} ---")
            model_response = client.chat.completions.create(
                model=model,
                messages=messages,
                tools=tools,
                max_completion_tokens=200,
                reasoning_effort="none"
            )
            assistant_message = model_response.choices[0].message
            messages.append(assistant_message)
            
            if assistant_message.tool_calls is None or model_response.choices[0].finish_reason == "stop":
                print(f"Message content: {model_response.choices[0].message.content}")
                break

            for tool_call in assistant_message.tool_calls:
                tool_call_name = tool_call.function.name
                argument = json.loads(tool_call.function.arguments)
                logging.info(f"  Tool call: {tool_call_name}({argument})  id={tool_call.id}")
                tool = tools_dict.get(tool_call_name)
                if tool is not None:
                    tool_response = tool(**argument)
                else:
                    tool_response = f"Unknown tool: {tool_call_name}"
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_response
                })
        else:
            print(f"Stopped after {max_iterations} iterations without a final answer.")
    except openai.AuthenticationError as e:
        logging.error(f"Authentication failed (401): check OPENAI_API_KEY in .env. Details: {e.message}")

    except openai.BadRequestError as e:
        logging.error(f"Bad request (400): fix the request body. Details: {e.message}")

    except openai.NotFoundError as e:
        logging.error(f"Not found (404): check the model name. Details: {e.message}")

    except openai.RateLimitError as e:
        logging.error(f"Rate limit or out of credit (429), still failing after the SDK's retries. Details: {e.message}")

    except openai.APIConnectionError as e:
        logging.error(f"Could not reach OpenAI (network problem or timeout): {e}")

    except openai.APIStatusError as e:
        logging.error(f"OpenAI returned an error ({e.status_code}): {e.message}")

    except openai.APIError as e:
        logging.error(f"Unexpected OpenAI error: {e}")

