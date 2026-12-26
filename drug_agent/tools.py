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

def get_adverse_event_counts(drug: str) -> str:
    base_url = "https://api.fda.gov/drug/event.json"
    params = {
        "search": f'patient.drug.openfda.generic_name:"{drug}"',
        "count": "patient.reaction.reactionmeddrapt.exact",
        "limit": 10
    }
    try:
        response = requests.get(base_url,params=params,timeout=10)
    except requests.RequestException as e:
        return f"Could not reach openFDA: {e}"
    status_code = response.status_code
    if status_code == 404:
        return f"No FAERS reactions found for '{drug}'."
    elif status_code != 200:
        return f"openFDA error {status_code}. Could not get the FAERS reactions for '{drug}'."
    data = response.json()
    results = data["results"]
    if not results:
        return f"No FAERS reactions found for '{drug}'."
    output = [f"Top reported reactions for {drug} (FAERS):"]
    disclaimer = (
        "Note: these are voluntary reports to the FDA. They do not prove the drug caused the reaction, "
        "and counts depend on how widely the drug is used."
    )
    output.extend(f'{result["term"]}: {result["count"]} reports' for result in results)
    output.append(disclaimer)
    return "\n".join(output)
    

tools = [
    {
        "type": "function",
        "function":{
            "name": "get_drug_label",
            "description": (
                "Get the official FDA label for a drug: what it is used for (indications), the side effects and warnings "
                "the manufacturer lists. Use this for questions about a drug's uses, official warnings, or what side effects "
                "it can cause."
            ),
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
    },
    {
        "type": "function",
        "function":{
            "name": "get_adverse_event_counts",
            "description": (
                "Get the most frequently reported side effects for a drug from real-world FDA adverse event reports (FAERS), "
                "with the number of reports for each. Use this when the user asks which side effects are most commonly reported, "
                "how often a reaction is reported, or about real-world safety reports. These are reports, not proof the drug caused "
                "the reaction."
            ),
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

tools_dict = {
        "get_drug_label": get_drug_label,
        "get_adverse_event_counts": get_adverse_event_counts
}