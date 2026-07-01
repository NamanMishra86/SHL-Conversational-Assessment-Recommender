import json
from pathlib import Path
from typing import List, Dict
from urllib.parse import urlparse
from pydantic import BaseModel, HttpUrl, field_validator


class CatalogItem(BaseModel):
    name: str
    url: HttpUrl
    test_type: str
    description: str
    keywords: List[str]
    focus_areas: List[str]
    seniority: List[str]
    recommended_for: List[str]

    @field_validator("test_type")
    @classmethod
    def validate_test_type(cls, value: str) -> str:
        normalized = value.upper()
        if normalized not in {"P", "K"}:
            raise ValueError("test_type must be P or K")
        return normalized

    @field_validator("url")
    @classmethod
    def validate_url_domain(cls, value: HttpUrl) -> HttpUrl:
        domain = urlparse(str(value)).netloc
        if not domain.endswith("shl.com"):
            raise ValueError("URLs must be on shl.com")
        return value


DATASET_PATH = Path(__file__).resolve().parent / "data" / "catalog.json"


def _normalize_list(value: object) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


def _infer_test_type(item: Dict[str, object]) -> str:
    text = " ".join(
        str(item.get(field, "") or "")
        for field in ["name", "description", "keywords", "keys", "focus_areas", "focusAreas"]
    ).lower()
    if any(token in text for token in ["personality", "behaviour", "behavior", "motivational", "values", "culture", "leadership", "styles"]):
        return "P"
    if any(token in text for token in ["reasoning", "ability", "logical", "numerical", "cognitive", "judgement", "judgment", "decision", "abstract", "inductive", "problem solving"]):
        return "K"
    return "P"


def _normalize_catalog_item(item: Dict[str, object]) -> Dict[str, object]:
    name = item.get("name") or item.get("entity_name") or item.get("title")
    if not name:
        raise ValueError("Catalog item missing name")

    url = item.get("url") or item.get("link") or item.get("href")
    if not url:
        raise ValueError(f"Catalog item '{name}' must include a URL")

    test_type = item.get("test_type") or item.get("type")
    if test_type:
        test_type = str(test_type).upper()
    else:
        test_type = _infer_test_type(item)

    return {
        "name": str(name),
        "url": str(url),
        "test_type": test_type,
        "description": str(item.get("description", "") or ""),
        "keywords": _normalize_list(item.get("keywords") or item.get("keys") or []),
        "focus_areas": _normalize_list(item.get("focus_areas") or item.get("focusAreas") or []),
        "seniority": _normalize_list(item.get("seniority") or item.get("job_levels") or item.get("jobLevels") or []),
        "recommended_for": _normalize_list(item.get("recommended_for") or item.get("recommendedFor") or []),
    }


def load_catalog_dataset(dataset_path: Path | str | None = None) -> List[Dict[str, object]]:
    dataset_path = Path(dataset_path) if dataset_path else DATASET_PATH
    with dataset_path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if isinstance(payload, dict):
        payload = [payload]
    if not isinstance(payload, list):
        raise ValueError("Catalog dataset must be a list of item objects")

    normalized_items = [_normalize_catalog_item(item) for item in payload]
    if not normalized_items:
        raise ValueError("Catalog dataset must contain at least one item")
    return normalized_items


CATALOG_ITEMS: List[CatalogItem] = [CatalogItem(**item) for item in load_catalog_dataset()]


def get_all_items() -> List[CatalogItem]:
    return CATALOG_ITEMS


ALIASES = {
    "opq": "OPQ32r",
    "opq32r": "OPQ32r",
    "gsa": "General Intelligence Assessment",
    "gia": "General Intelligence Assessment",
    "general intelligence assessment": "General Intelligence Assessment",
    "general intelligence": "General Intelligence Assessment",
    "verify numerical": "Verify Numerical Reasoning",
    "verify verbal": "Verify Verbal Reasoning",
    "verify logical": "Verify Logical Reasoning",
    "situational judgement": "Situational Judgement Test",
    "situational judgment": "Situational Judgement Test",
    "motivational questionnaire": "Motivational Questionnaire",
    "papi": "PAPI Personality Inventory",
    "emotional intelligence": "Emotional Intelligence Questionnaire",
    "teamwork": "Teamwork and Collaboration Assessment",
    "leadership styles": "Leadership Styles Assessment",
    "customer service": "Customer Service Assessment",
    "decision making": "Decision Making Assessment",
    "inductive reasoning": "Inductive Reasoning Test",
    "abstract reasoning": "Abstract Reasoning Test",
    "work personality": "Work Personality Profile",
    "behavioural competency": "Behavioural Competency Inventory",
    "behavioral competency": "Behavioural Competency Inventory",
    "leadership potential": "Leadership Potential Indicator",
    "sales potential": "Sales Potential Assessment",
    "customer service skills": "Customer Service Skills Profile",
}


def find_items_by_name_fragment(fragment: str) -> List[CatalogItem]:
    fragment_lower = fragment.strip().lower()
    alias_target = ALIASES.get(fragment_lower)
    if alias_target:
        matches = [item for item in CATALOG_ITEMS if item.name.lower() == alias_target.lower()]
        if matches:
            return matches

    return [
        item
        for item in CATALOG_ITEMS
        if fragment_lower in item.name.lower()
        or fragment_lower in " ".join(item.keywords).lower()
        or fragment_lower in " ".join(item.focus_areas).lower()
    ]


def sanitize_recommendation(item: CatalogItem) -> Dict[str, str]:
    return {"name": item.name, "url": str(item.url), "test_type": item.test_type}


def score_item(item: CatalogItem, constraints: Dict[str, List[str]]) -> float:
    score = 0.0
    text = " ".join([item.name] + item.keywords + item.focus_areas + item.recommended_for).lower()

    for role in constraints.get("roles", []):
        if role in text:
            score += 2.0
    for skill in constraints.get("skills", []):
        if skill in text:
            score += 2.0
    for goal in constraints.get("goals", []):
        if goal in text:
            score += 2.0
    if constraints.get("personality") and item.test_type == "P":
        score += 2.0
    if constraints.get("ability") and item.test_type == "K":
        score += 2.0
    for senior in constraints.get("seniority", []):
        if senior in item.seniority:
            score += 1.0
    if constraints.get("test_types") and item.test_type in constraints["test_types"]:
        score += 1.0
    return score


def search_items(constraints: Dict[str, List[str]], limit: int = 10) -> List[CatalogItem]:
    candidates = CATALOG_ITEMS
    if constraints.get("test_types"):
        candidates = [item for item in candidates if item.test_type in constraints["test_types"]]
    scored = [(score_item(item, constraints), item) for item in candidates]
    scored = [pair for pair in scored if pair[0] > 0 or not constraints.get("required_fields")]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:limit]]


def compare_items(item_a: CatalogItem, item_b: CatalogItem) -> str:
    differences = []
    if item_a.test_type != item_b.test_type:
        differences.append(
            f"{item_a.name} is a {item_a.test_type}-type assessment, while {item_b.name} is a {item_b.test_type}-type assessment."
        )
    shared = set(item_a.focus_areas) & set(item_b.focus_areas)
    unique_a = set(item_a.focus_areas) - shared
    unique_b = set(item_b.focus_areas) - shared
    if shared:
        differences.append(f"Both cover {', '.join(sorted(shared))}.")
    if unique_a:
        differences.append(f"{item_a.name} focuses more on {', '.join(sorted(unique_a))}.")
    if unique_b:
        differences.append(f"{item_b.name} focuses more on {', '.join(sorted(unique_b))}.")
    if not differences:
        differences.append("The two assessments appear similar in the catalog and can be used together for a broader profile.")
    return " ".join(differences)
