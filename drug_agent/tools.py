import requests
from datetime import date, datetime

EARLIEST_RECALL_DATE = "20040101"
RECALL_CLASS_MEANINGS = {
    "Class I": "A dangerous or defective product that predictably could cause serious health problems or death.",
    "Class II": "The product might cause a temporary health problem, or pose only a slight threat of a serious nature.",
    "Class III": "A product that is unlikely to cause any adverse health reaction, but that violates FDA labeling or manufacturing laws.",
}


def format_date(yyyymmdd: str) -> str:
    """'20190101' -> '2019-01-01'"""
    return f"{yyyymmdd[:4]}-{yyyymmdd[4:6]}-{yyyymmdd[6:]}"


def get_drug_label(drug: str) -> str:
    base_url = "https://api.fda.gov/drug/label.json"
    params = {"search": f'openfda.generic_name:"{drug}"', "limit": 1}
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
        "limit": 10,
    }
    try:
        response = requests.get(base_url, params=params, timeout=10)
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
    output.extend(f"{result['term']}: {result['count']} reports" for result in results)
    output.append(disclaimer)
    return "\n".join(output)


def get_recalls(
    drug: str,
    start_date: str | None = None,
    end_date: str | None = None,
    classification: str | None = None,
    limit: int = 5,
) -> str:
    base_url = "https://api.fda.gov/drug/enforcement.json"

    # Validate the date format before using it
    for value in (start_date, end_date):
        if value is not None:
            try:
                datetime.strptime(value, "%Y-%m-%d")
            except ValueError:
                return f"Invalid date '{value}'. Use the format YYYY-MM-DD, e.g. 2018-01-01."

    # Keep the output short: between 1 and 20 recalls
    limit = max(1, min(limit, 20))

    # openFDA stores dates as YYYYMMDD
    since_date = start_date.replace("-", "") if start_date is not None else None
    to_date = end_date.replace("-", "") if end_date is not None else None

    # Search both fields: older recall records often have no openfda section
    query_parts = [f'(openfda.generic_name:"{drug}" OR product_description:"{drug}")']
    filters_used = []

    # Date filter: only if at least one date was given
    if since_date is not None or to_date is not None:
        if since_date is None:
            since_date = EARLIEST_RECALL_DATE
        if to_date is None:
            to_date = date.today().strftime("%Y%m%d")  # up to today
        # If the dates are reversed, swap them instead of failing
        if since_date > to_date:
            since_date, to_date = to_date, since_date
        query_parts.append(f"recall_initiation_date:[{since_date} TO {to_date}]")
        filters_used.append(f"from {format_date(since_date)} to {format_date(to_date)}")

    if classification is not None:
        query_parts.append(f'classification:"{classification}"')
        filters_used.append(f"classification {classification}")

    query = " AND ".join(query_parts)
    params = {"search": query, "limit": limit, "sort": "recall_initiation_date:desc"}

    try:
        response = requests.get(base_url, params=params, timeout=10)
    except requests.RequestException as e:
        return f"Could not reach openFDA: {e}"

    status_code = response.status_code
    if status_code == 404:
        if filters_used:
            return f"No FDA recalls found for '{drug}' ({', '.join(filters_used)})."
        return f"No FDA recalls found for '{drug}'."
    elif status_code != 200:
        return f"openFDA error {status_code}. Could not get recalls for '{drug}'."

    data = response.json()
    total_results = data["meta"]["results"]["total"]
    results = data["results"]

    output = [
        f"FDA recalls for {drug} (showing {len(results)} of {total_results}, newest first):"
    ]
    for number, recall in enumerate(results, start=1):
        raw_date = recall.get("recall_initiation_date")
        recall_initiation_date = format_date(raw_date) if raw_date else "Not available"
        recall_class = recall.get("classification", "Not available")
        meaning = RECALL_CLASS_MEANINGS.get(recall_class, "Not available")
        reason_for_recall = recall.get("reason_for_recall", "Not available")
        product_description = recall.get("product_description", "Not available")[:200]
        recalling_firm = recall.get("recalling_firm", "Not available")
        country = recall.get("country", "Not available")
        status = recall.get("status", "Not available")
        recall_output = (
            f"{number}. {recall_initiation_date} | {recall_class}: {meaning}\n"
            f"Reason: {reason_for_recall}\n"
            f"Product: {product_description}\n"
            f"Company: {recalling_firm} ({country})\n"
            f"Status: {status}\n"
        )
        output.append(recall_output)
    output.append(
        "Note: Recalls apply to specific products or batches from specific companies, "
        "not to the drug in general."
    )
    return "\n".join(output)


tools = [
    {
        "type": "function",
        "function": {
            "name": "get_drug_label",
            "description": (
                "Get the official FDA label for a drug: what it is used for (indications), the side effects and warnings "
                "the manufacturer lists. Use this for questions about a drug's uses, official warnings, or what side effects "
                "it can cause."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "drug": {
                        "type": "string",
                        "description": "Generic drug name in lowercase, e.g. 'ibuprofen' or 'metformin'. Use the generic name, not the brand name (e.g. 'ibuprofen', not 'Advil').",
                    }
                },
                "required": ["drug"],
            },
        },
    },
    {
        "type": "function",
        "function": {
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
                    "drug": {
                        "type": "string",
                        "description": "Generic drug name in lowercase, e.g. 'ibuprofen' or 'metformin'. Use the generic name, not the brand name (e.g. 'ibuprofen', not 'Advil').",
                    }
                },
                "required": ["drug"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_recalls",
            "description": (
                "Returns FDA recalls for a drug: date, classification (severity), reason, product, company and status, "
                "newest first. Use this when the user asks whether a drug has been recalled or withdrawn, about defective "
                "or contaminated batches, or about recall severity, optionally within a date range or for one class. "
                "Do not use it for side effects or warnings: a recall is about product quality problems, not how the drug "
                "normally affects patients. Recalls apply to specific products or batches from specific companies, "
                "not to the drug in general."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "drug": {
                        "type": "string",
                        "description": (
                            "Generic drug name in lowercase, e.g. 'ibuprofen' or 'valsartan'. "
                            "Use the generic name, not the brand name (e.g. 'ibuprofen', not 'Advil')."
                        ),
                    },
                    "start_date": {
                        "type": "string",
                        "description": (
                            "Optional. Only include recalls that started on or after this date. Format: YYYY-MM-DD, "
                            "e.g. '2018-01-01'."
                        ),
                    },
                    "end_date": {
                        "type": "string",
                        "description": (
                            "Optional. Only include recalls that started on or before this date. Format: YYYY-MM-DD. "
                            "Defaults to today."
                        ),
                    },
                    "classification": {
                        "type": "string",
                        "enum": ["Class I", "Class II", "Class III"],
                        "description": (
                            "Optional. Recall severity: 'Class I' is the most serious (could cause serious harm or death), "
                            "'Class II' may cause temporary or reversible problems, 'Class III' is unlikely to cause harm. "
                            "Leave it out to get all classes."
                        ),
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Optional. How many recalls to return, newest first. Default 5, maximum 20.",
                    },
                },
                "required": ["drug"],
            },
        },
    },
]

tools_dict = {
    "get_drug_label": get_drug_label,
    "get_adverse_event_counts": get_adverse_event_counts,
    "get_recalls": get_recalls,
}
