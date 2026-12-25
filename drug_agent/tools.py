import requests

def get_drug_label(drug: str) -> str:
    base_url = "https://api.fda.gov/drug/label.json"
    params = {
        "search": f'openfda.generic_name:"{drug}"',
        "limit": 1
    }
    try:
        response = requests.get(base_url, params=params, timeout=10)
    except requests.RequestException as e:
        return f"Could not reach openFDA: {e}"
    status_code = response.status_code
    if status_code == 404:
        return f"No FDA label found for '{drug}'."
    elif status_code != 200:
        return f"openFDA error {status_code}. Could not get the label for '{drug}'."
    data = response.json()
    results = data["results"][0]
    openfda = results.get("openfda", {})
    brand = openfda.get("brand_name", ["Not available"])[0]
    indications = results.get("indications_and_usage", ["Not available"])[0][:1000]
    adverse_reactions = results.get("adverse_reactions", ["Not available"])[0][:1000]
    warnings = results.get("warnings", ["Not available"])[0][:1000]
    return f"Brand: {brand}\nIndication: {indications}\nAdverse_reactions: {adverse_reactions}\nWarning: {warnings}"

tools = [
    {
        "type": "function",
        "function":{
            "name": "get_drug_label",
            "description": "Get the official label for a drug: indications, adverse reactions and warnings. Use this when the user asks about a drug's uses, side effects or safety.",
            "parameters": {
                "type": "object",
                "properties": {
                    "drug":{
                        "type": "string",
                        "description": "Generic drug name in lowercase, e.g. 'ibuprofen' or 'metformin'. Use the generic name, not the brand name (e.g. 'ibuprofen', not 'Advil')."
                    }
                },
                "required": ["drug"]
            }
        }
    }
]