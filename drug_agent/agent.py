from openai import OpenAI
from dotenv import load_dotenv
import logging
import openai
import json
from drug_agent.tools import get_drug_label, tools, get_adverse_event_counts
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

if __name__ == "__main__":
    model = "gpt-6-luna"
    messages = [
        {"role": "system", "content": "You are a helpful drug information assistant that uses the FDA label tool for drug questions. Answer in 2-3 sentences."},
        {"role": "user", "content": "Compare the warnings of ibuprofen and naproxen."},
    ]
    # What are the warnings for ibuprofen?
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
                if tool_call_name == "get_drug_label":
                    tool_response = get_drug_label(argument["drug"])
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": tool_response
                    })
                elif tool_call_name == "get_adverse_event_counts":
                    tool_response = get_adverse_event_counts(argument["drug"])
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": tool_response
                    })
                else:
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": f"Unknown tool: {tool_call_name}"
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

