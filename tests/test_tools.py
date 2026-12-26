from unittest.mock import patch
import requests
from drug_agent.tools import get_drug_label, get_adverse_event_counts
import pytest

@patch("drug_agent.tools.requests.get")
def test_drug_label_not_found(mock_get):
    mock_get.return_value.status_code = 404
    assert get_drug_label("NotaDrug") == "No FDA label found for 'NotaDrug'."

@patch("drug_agent.tools.requests.get")
def test_drug_label_network_error(mock_get):
    mock_get.side_effect = requests.ConnectionError("No internet")
    result = get_drug_label("ibuprofen")
    assert result == "Could not reach openFDA: No internet"

@pytest.fixture
def fake_label():
    return {
                "results": [
                    {
                        "openfda": {"brand_name": ["TestBrand"]},
                        "indications_and_usage": ["Relieves pain"],
                        "adverse_reactions": ["Nausea"],
                        "warnings": ["Allergy alert"],
                    }
                ]
            }

@patch("drug_agent.tools.requests.get")
def test_drug_label_success(mock_get, fake_label):
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = fake_label
    assert get_drug_label("TestBrand") == "Brand: TestBrand\nIndication: Relieves pain\nAdverse_reactions: Nausea\nWarning: Allergy alert"

@patch("drug_agent.tools.requests.get")
def test_drug_label_missing_field(mock_get, fake_label):
    fake_label["results"][0].pop("adverse_reactions")
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = fake_label
    assert get_drug_label("TestBrand") == "Brand: TestBrand\nIndication: Relieves pain\nAdverse_reactions: Not available\nWarning: Allergy alert"

@pytest.mark.parametrize("code", [429, 500, 503])
@patch("drug_agent.tools.requests.get")
def test_drug_label_openfda_error(mock_get, code):
    mock_get.return_value.status_code = code
    assert get_drug_label("ibuprofen") == f"openFDA error {code}. Could not get the label for 'ibuprofen'."

@pytest.fixture
def fake_reports():
    return {
                "results": [
                    {
                        "term": "NAUSEA",
                        "count": 30683
                    },
                    {
                        "term": "DIARRHOEA",
                        "count": 28791
                    },
                    {
                        "term": "BLOOD GLUCOSE INCREASED",
                        "count": 27784
                    },
                    {
                        "term": "DRUG INEFFECTIVE",
                        "count": 23144
                    }
                ]
            }

@patch("drug_agent.tools.requests.get")
def test_adverse_event_success(mock_get, fake_reports):
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = fake_reports
    assert get_adverse_event_counts("ibuprofen") == (
        "Top reported reactions for ibuprofen (FAERS):\n"
        "NAUSEA: 30683 reports\n"
        "DIARRHOEA: 28791 reports\n"
        "BLOOD GLUCOSE INCREASED: 27784 reports\n"
        "DRUG INEFFECTIVE: 23144 reports\n"
        "Note: these are voluntary reports to the FDA. They do not prove the drug caused the reaction, and counts depend on how widely the drug is used."
    )

@patch("drug_agent.tools.requests.get")
def test_adverse_event_not_found(mock_get):
    mock_get.return_value.status_code = 404
    assert get_adverse_event_counts("NotaDrug") == "No FAERS reactions found for 'NotaDrug'."

@patch("drug_agent.tools.requests.get")
def test_adverse_event_network_error(mock_get):
    mock_get.side_effect = requests.ConnectionError("No internet")
    assert get_adverse_event_counts("ibuprofen") == "Could not reach openFDA: No internet"

@patch("drug_agent.tools.requests.get")
def test_adverse_event_empty_results(mock_get):
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = {"results": []}
    assert get_adverse_event_counts("TestBrand") == "No FAERS reactions found for 'TestBrand'."

