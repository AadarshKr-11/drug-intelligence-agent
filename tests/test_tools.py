from unittest.mock import patch, MagicMock
import requests
from drug_agent.tools import (
    get_drug_label,
    get_adverse_event_counts,
    get_recalls,
    RECALL_CLASS_MEANINGS,
    brand_to_generic,
)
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
    assert (
        get_drug_label("TestBrand")
        == "Brand: TestBrand\nIndication: Relieves pain\nAdverse_reactions: Nausea\nWarning: Allergy alert"
    )


@patch("drug_agent.tools.requests.get")
def test_drug_label_missing_field(mock_get, fake_label):
    fake_label["results"][0].pop("adverse_reactions")
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = fake_label
    assert (
        get_drug_label("TestBrand")
        == "Brand: TestBrand\nIndication: Relieves pain\nAdverse_reactions: Not available\nWarning: Allergy alert"
    )


@pytest.mark.parametrize("code", [429, 500, 503])
@patch("drug_agent.tools.requests.get")
def test_drug_label_openfda_error(mock_get, code):
    mock_get.return_value.status_code = code
    assert (
        get_drug_label("ibuprofen")
        == f"openFDA error {code}. Could not get the label for 'ibuprofen'."
    )


@pytest.fixture
def fake_reports():
    return {
        "results": [
            {"term": "NAUSEA", "count": 30683},
            {"term": "DIARRHOEA", "count": 28791},
            {"term": "BLOOD GLUCOSE INCREASED", "count": 27784},
            {"term": "DRUG INEFFECTIVE", "count": 23144},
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
    assert (
        get_adverse_event_counts("NotaDrug")
        == "No FAERS reactions found for 'NotaDrug'."
    )


@patch("drug_agent.tools.requests.get")
def test_adverse_event_network_error(mock_get):
    mock_get.side_effect = requests.ConnectionError("No internet")
    assert (
        get_adverse_event_counts("ibuprofen") == "Could not reach openFDA: No internet"
    )


@patch("drug_agent.tools.requests.get")
def test_adverse_event_empty_results(mock_get):
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = {"results": []}
    assert (
        get_adverse_event_counts("TestBrand")
        == "No FAERS reactions found for 'TestBrand'."
    )


@pytest.fixture
def fake_recalls():
    return {
        "meta": {"results": {"total": 2}},
        "results": [
            {
                "recall_initiation_date": "20261123",
                "classification": "Class II",
                "reason_for_recall": "Presence of foreign substance: metal particles.",
                "product_description": "TestDrug Tablets 800 mg, 500-count bottle",
                "recalling_firm": "Test Pharma Inc.",
                "country": "United States",
                "status": "Ongoing",
            },
            {
                "recall_initiation_date": "20250814",
                "classification": "Class I",
                "reason_for_recall": "Product mix-up: wrong drug in syringe.",
                "product_description": "TestDrug Oral Suspension, 150 mg per 7.5 mL",
                "recalling_firm": "Example Health LLC",
                "country": "India",
                "status": "Terminated",
            },
        ],
    }


@patch("drug_agent.tools.requests.get")
def test_recalls_success(mock_get, fake_recalls):
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = fake_recalls
    result = get_recalls("testdrug")

    assert "showing 2 of 2" in result
    assert "2026-11-23" in result
    assert "2025-08-14" in result
    assert "Presence of foreign substance: metal particles." in result
    assert "Product mix-up: wrong drug in syringe." in result
    assert "Test Pharma Inc. (United States)" in result
    assert "Example Health LLC (India)" in result
    assert RECALL_CLASS_MEANINGS["Class I"] in result
    assert "not to the drug in general" in result


@patch("drug_agent.tools.requests.get")
def test_recalls_not_found(mock_get):
    mock_get.return_value.status_code = 404
    assert get_recalls("notadrug") == "No FDA recalls found for 'notadrug'."


@patch("drug_agent.tools.requests.get")
def test_recalls_not_found_with_filters(mock_get):
    mock_get.return_value.status_code = 404
    result = get_recalls("notadrug", classification="Class I")
    assert "Class I" in result


@pytest.mark.parametrize("code", [429, 500, 503])
@patch("drug_agent.tools.requests.get")
def test_recalls_other_error(mock_get, code):
    mock_get.return_value.status_code = code
    assert (
        get_recalls("ibuprofen")
        == f"openFDA error {code}. Could not get recalls for 'ibuprofen'."
    )


@patch("drug_agent.tools.requests.get")
def test_recalls_network_error(mock_get):
    mock_get.side_effect = requests.ConnectionError("No internet")
    assert get_recalls("ibuprofen") == "Could not reach openFDA: No internet"


@patch("drug_agent.tools.requests.get")
def test_recalls_missing_fields(mock_get, fake_recalls):
    fake_recalls["results"][0].pop("recall_initiation_date")
    fake_recalls["results"][0].pop("classification")
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = fake_recalls
    result = get_recalls("ibuprofen")
    assert "Not available" in result


@patch("drug_agent.tools.requests.get")
def test_recalls_date_range_swapped(mock_get):
    mock_get.return_value.status_code = 404
    get_recalls("testdrug", start_date="2021-01-01", end_date="2019-01-01")
    params_sent = mock_get.call_args.kwargs["params"]
    assert "[20190101 TO 20210101]" in params_sent["search"]


@patch("drug_agent.tools.requests.get")
def test_recalls_limit_capped(mock_get):
    mock_get.return_value.status_code = 404
    get_recalls("testdrug", limit=500)
    params_sent = mock_get.call_args.kwargs["params"]
    assert params_sent["limit"] == 20


@patch("drug_agent.tools.requests.get")
def test_recalls_invalid_date(mock_get):
    result = get_recalls("testdrug", start_date="2018/01/01")
    assert "Invalid date" in result
    mock_get.assert_not_called()


@patch("drug_agent.tools.requests.get")
def test_brand_to_generic_network_error(mock_get):
    mock_get.side_effect = requests.ConnectionError("No internet")
    assert brand_to_generic("Advil") == "Could not reach openFDA: No internet"


@pytest.mark.parametrize("code", [429, 500, 503])
@patch("drug_agent.tools.requests.get")
def test_brand_to_generic_other_error(mock_get, code):
    mock_get.return_value.status_code = code
    assert (
        brand_to_generic("Advil")
        == f"openFDA error {code}. Could not get generic name for 'Advil'."
    )


@pytest.fixture
def fake_ingredients():
    return {
        "results": [
            {
                "brand_name": "Advil",
                "active_ingredients": [{"name": "IBUPROFEN", "strength": "200 mg/1"}],
            },
            {
                "brand_name": "Advil",
                "active_ingredients": [
                    {"name": "IBUPROFEN SODIUM", "strength": "256 mg/1"}
                ],
            },
            {
                "brand_name": "Advil",
                "active_ingredients": [{"name": "IBUPROFEN", "strength": "200 mg/1"}],
            },
        ],
    }


@patch("drug_agent.tools.requests.get")
def test_brand_to_generic_single_ingredient(mock_get, fake_ingredients):
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = fake_ingredients
    assert (
        brand_to_generic("Advil")
        == "FDA NDC directory: 'Advil' contains: ibuprofen, ibuprofen sodium."
    )


@patch("drug_agent.tools.requests.get")
def test_brand_to_generic_combination(mock_get, fake_ingredients):
    fake_ingredients["results"][0]["active_ingredients"].append(
        {"name": "DIPHENHYDRAMINE CITRATE", "strength": "38 mg/1"}
    )
    mock_get.return_value.status_code = 200
    mock_get.return_value.json.return_value = fake_ingredients
    assert (
        brand_to_generic("Advil PM")
        == "FDA NDC directory: 'Advil PM' contains: diphenhydramine citrate, ibuprofen, ibuprofen sodium. (combination product; look up each ingredient separately)"
    )


@patch("drug_agent.tools.requests.get")
def test_brand_to_generic_fallback(mock_get):
    first = MagicMock(status_code=404)
    second = MagicMock(status_code=200)
    second.json.return_value = {"results": [{"brand_name": "ADVIL COLD AND SINUS"}]}
    mock_get.side_effect = [first, second]
    result = brand_to_generic("advil cold")
    assert (
        result
        == "No exact FDA match for 'advil cold'. Similar brands: ADVIL COLD AND SINUS. Call again with the exact brand name."
    )
    assert mock_get.call_count == 2


@patch("drug_agent.tools.requests.get")
def test_brand_to_generic_not_found(mock_get):
    mock_get.return_value.status_code = 404
    assert brand_to_generic("notabrand") == "No match found for 'notabrand'."
    assert mock_get.call_count == 2


@patch("drug_agent.tools.requests.get")
def test_brand_to_generic_variants(mock_get):
    mock_get.return_value.status_code = 404
    brand_to_generic("advil pm")
    # 0 - for the first call - exact search, 1 - for the fallback call
    first_call = mock_get.call_args_list[0]
    search_sent = first_call.kwargs["params"]["search"]
    assert 'brand_name.exact:"advil pm"' in search_sent
    assert 'brand_name.exact:"ADVIL PM"' in search_sent
    assert 'brand_name.exact:"Advil Pm"' in search_sent


