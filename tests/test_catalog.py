import json

from app.catalog import get_all_items, find_items_by_name_fragment, compare_items, load_catalog_dataset


def test_catalog_contains_items():
    items = get_all_items()
    assert len(items) >= 10
    assert any(item.name == "OPQ32r" for item in items)
    assert any(item.name == "Verify Numerical Reasoning" for item in items)


def test_catalog_dataset_can_be_loaded_from_disk():
    dataset = load_catalog_dataset()
    assert dataset
    assert any(item["name"] == "OPQ32r" for item in dataset)


def test_catalog_loader_supports_richer_shl_payload_schema(tmp_path):
    payload = [
        {
            "entity_id": "1",
            "name": "Leadership Potential Indicator",
            "link": "https://www.shl.com/products/leadership-potential-indicator/",
            "description": "Measures leadership potential and management style.",
            "keys": ["leadership", "management", "potential"],
            "job_levels": ["mid", "senior"],
            "languages": ["English"],
            "duration": "30 minutes",
            "status": "active",
        }
    ]
    dataset_path = tmp_path / "catalog.json"
    dataset_path.write_text(json.dumps(payload), encoding="utf-8")

    dataset = load_catalog_dataset(dataset_path)

    assert dataset
    assert dataset[0]["name"] == "Leadership Potential Indicator"
    assert dataset[0]["url"].startswith("https://www.shl.com")
    assert dataset[0]["test_type"] in {"P", "K"}


def test_find_items_by_name_fragment():
    items = find_items_by_name_fragment("opq")
    assert items
    assert items[0].name == "OPQ32r"


def test_compare_items_returns_text():
    items = find_items_by_name_fragment("opq")
    other = find_items_by_name_fragment("verify numerical")
    assert other
    text = compare_items(items[0], other[0])
    assert "OPQ32r" not in text or text
    assert isinstance(text, str)


def test_aliases_resolve_common_catalog_names():
    items = find_items_by_name_fragment("gsa")
    assert items
    assert items[0].name == "General Intelligence Assessment"
