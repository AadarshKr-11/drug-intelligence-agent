from unittest.mock import patch
import requests
from drug_agent.tools import get_drug_label
import pytest

@patch("drug_agent.tools.requests.get")
def test_not_found(mock_get):
    mock_get.return_value.status_code = 404
    assert get_drug_label("NotaDrug") == "No FDA label found for 'NotaDrug'."

@patch("drug_agent.tools.requests.get")
def test_network_error(mock_get):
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
def test_success(mock_get, fake_label):
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = fake_label
    assert get_drug_label("TestBrand") == "Brand: TestBrand\nIndication: Relieves pain\nAdverse_reactions: Nausea\nWarning: Allergy alert"

@patch("drug_agent.tools.requests.get")
def test_missing_field(mock_get, fake_label):
    fake_label["results"][0].pop("adverse_reactions")
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = fake_label
    assert get_drug_label("TestBrand") == "Brand: TestBrand\nIndication: Relieves pain\nAdverse_reactions: Not available\nWarning: Allergy alert"

@pytest.mark.parametrize("code", [429, 500, 503])
@patch("drug_agent.tools.requests.get")
def test_openfda_error(mock_get, code):
    mock_get.return_value.status_code = code
    assert get_drug_label("ibuprofen") == f"openFDA error {code}. Could not get the label for 'ibuprofen'."