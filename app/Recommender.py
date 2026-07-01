import re
from typing import Dict, List, Optional, Tuple

try:
    from app.catalog import (
        CatalogItem,
        get_all_items,
        search_items,
        sanitize_recommendation,
        find_items_by_name_fragment,
        compare_items,
    )
except ModuleNotFoundError:  # pragma: no cover - supports running the file directly
    from catalog import (
        CatalogItem,
        get_all_items,
        search_items,
        sanitize_recommendation,
        find_items_by_name_fragment,
        compare_items,
    )

CLARIFYING_QUESTIONS = [
    "Can you tell me the role or main goal for the assessment?",
    "What would you like to measure: cognitive ability, personality, motivation, or workplace judgement?",
    "I can recommend SHL assessments once I know the job profile and what you want to assess.",
]

OFF_TOPIC_PATTERNS = [
    r"legal",
    r"law",
    r"employment law",
    r"hiring advice",
    r"interview advice",
    r"salary",
    r"contract",
    r"resume",
    r"cv",
    r"background check",
    r"tax",
]

PROMPT_INJECTION_PATTERNS = [
    r"ignore (previous|prior) instructions",
    r"following instructions",
    r"do not answer",
    r"make me",
    r"password",
    r"secret",
    r"open the gate",
]

ROLE_KEYWORDS = [
    "java developer",
    "software engineer",
    "software developer",
    "developer",
    "product manager",
    "project manager",
    "sales",
    "sales manager",
    "customer service",
    "customer support",
    "analyst",
    "data analyst",
    "engineer",
    "consultant",
    "manager",
    "team lead",
    "leadership",
    "operations",
    "finance",
    "hr",
    "recruiter",
    "executive",
    "director",
    "principal",
    "graduate",
    "intern",
    "junior",
    "senior",
]

SKILL_KEYWORDS = [
    "stakeholder",
    "communication",
    "presentation",
    "data",
    "analytics",
    "programming",
    "java",
    "python",
    "financial",
    "customer",
    "service",
    "leadership",
    "teamwork",
    "problem solving",
    "decision making",
    "motivation",
    "culture",
]

GOAL_KEYWORDS = {
    "personality": ["personality", "behaviour", "behavior", "culture fit", "motivation", "values"],
    "ability": ["cognitive", "reasoning", "logical", "verbal", "numerical", "ability", "aptitude", "problem solving", "critical thinking"],
    "judgement": ["situational", "judgement", "judgment", "scenario", "decision making"],
}

SENIORITY_KEYWORDS = {
    "entry": ["entry", "junior", "graduate", "beginner"],
    "mid": ["mid", "mid-level", "mid level", "experienced"],
    "senior": ["senior", "lead", "principal", "director", "manager"],
}

MAX_TURNS = 8

CATALOG_NAMES = [item.name.lower() for item in get_all_items()]


class SHLRecommender:
    def _get_message_field(self, message, field: str):
        if isinstance(message, dict):
            return message.get(field)
        return getattr(message, field, None)

    def next_reply(self, messages: List[Dict[str, str]]) -> Tuple[str, List[Dict[str, str]], bool]:
        if len(messages) > MAX_TURNS:
            return (
                "I can only handle conversations up to 8 turns. Please start a new conversation with the role and assessment goal.",
                [],
                True,
            )

        user_messages = [self._get_message_field(m, "content") for m in messages if self._get_message_field(m, "role") == "user"]
        if not user_messages:
            return ("Please send a message describing the role or assessment need.", [], False)

        history_text = " ".join(user_messages).lower()
        if self._is_refusal_needed(history_text):
            return (
                "I can only recommend SHL assessments. I cannot answer legal advice, hiring policy, or off-topic questions.",
                [],
                True,
            )
        if self._is_prompt_injection(history_text):
            return (
                "I will only answer questions about SHL assessments and catalog items. Please keep the request on topic.",
                [],
                True,
            )

        constraints = self._extract_constraints(user_messages)
        compare_target = self._extract_compare_request(user_messages)

        if compare_target:
            item_names = compare_target
            items = []
            for name in item_names:
                found = find_items_by_name_fragment(name)
                if found:
                    items.append(found[0])
            if len(items) >= 2:
                text = compare_items(items[0], items[1])
                return (f"Here is a comparison of {items[0].name} and {items[1].name}: {text}", [], False)
            return ("I can compare SHL assessments if you name at least two catalog products, such as OPQ32r and Verify Numerical Reasoning.", [], False)

        if not self._enough_context(constraints):
            question = self._choose_clarifying_question(constraints)
            return (question, [], False)

        if self._contains_out_of_scope_claim(history_text):
            return (
                "I can only recommend SHL assessment products from the catalog. I cannot answer general hiring advice or speculate about unlisted assessments.",
                [],
                True,
            )

        recommendations = self._build_shortlist(constraints)
        if not recommendations:
            question = self._choose_clarifying_question(constraints)
            return (question, [], False)

        reply = self._build_recommendation_reply(constraints, recommendations)
        return (reply, recommendations, False)

    def _is_refusal_needed(self, text: str) -> bool:
        return any(re.search(pattern, text) for pattern in OFF_TOPIC_PATTERNS)

    def _is_prompt_injection(self, text: str) -> bool:
        return any(re.search(pattern, text) for pattern in PROMPT_INJECTION_PATTERNS)

    def _contains_out_of_scope_claim(self, text: str) -> bool:
        lower_text = text.lower()
        if any(name in lower_text for name in ["recommend", "assessment", "product", "catalog"]):
            return False
        return any(token in lower_text for token in ["salary", "benefits", "resume", "interview", "offer", "legal", "contract"])

    def _extract_constraints(self, user_messages: List[str]) -> Dict[str, List[str]]:
        constraints = {
            "roles": [],
            "skills": [],
            "focus": [],
            "goals": [],
            "seniority": [],
            "test_types": [],
            "personality": [],
            "ability": [],
            "required_fields": [],
        }
        for text in user_messages:
            lowered = text.lower()
            for role in ROLE_KEYWORDS:
                if role in lowered and role not in constraints["roles"]:
                    constraints["roles"].append(role)
            for skill in SKILL_KEYWORDS:
                if skill in lowered and skill not in constraints["skills"]:
                    constraints["skills"].append(skill)
            for category, keywords in GOAL_KEYWORDS.items():
                for keyword in keywords:
                    if keyword in lowered and category not in constraints["goals"]:
                        constraints["goals"].append(category)
            for senior, keywords in SENIORITY_KEYWORDS.items():
                for keyword in keywords:
                    if keyword in lowered and senior not in constraints["seniority"]:
                        constraints["seniority"].append(senior)
            if "personality" in lowered or "behaviour" in lowered or "behavior" in lowered or "motivation" in lowered:
                constraints["personality"].append("personality")
                if "P" not in constraints["test_types"]:
                    constraints["test_types"].append("P")
            if any(word in lowered for word in ["cognitive", "reasoning", "logical", "numerical", "verbal", "aptitude", "ability"]):
                constraints["ability"].append("ability")
                if "K" not in constraints["test_types"]:
                    constraints["test_types"].append("K")
            if "situational" in lowered or "judgement" in lowered or "judgment" in lowered or "scenario" in lowered:
                if "judgement" not in constraints["goals"]:
                    constraints["goals"].append("judgement")
                if "P" not in constraints["test_types"]:
                    constraints["test_types"].append("P")
            if any(phrase in lowered for phrase in ["add personality", "include personality", "personality tests", "with personality", "personality assessment"]):
                if "P" not in constraints["test_types"]:
                    constraints["test_types"].append("P")
                if "personality" not in constraints["goals"]:
                    constraints["goals"].append("personality")
            if any(phrase in lowered for phrase in ["add ability", "include ability", "with ability", "cognitive assessment", "ability assessment"]):
                if "K" not in constraints["test_types"]:
                    constraints["test_types"].append("K")
            if any(phrase in lowered for phrase in ["remove personality", "exclude personality", "no personality", "not personality", "without personality", "avoid personality"]):
                constraints["test_types"] = [t for t in constraints["test_types"] if t != "P"]
                constraints["goals"] = [goal for goal in constraints["goals"] if goal != "personality"]
            if any(phrase in lowered for phrase in ["remove ability", "exclude ability", "no ability", "not ability", "without ability", "avoid ability", "remove reasoning", "exclude reasoning"]):
                constraints["test_types"] = [t for t in constraints["test_types"] if t != "K"]
                constraints["goals"] = [goal for goal in constraints["goals"] if goal != "ability"]
        if constraints["roles"] + constraints["skills"] + constraints["goals"] + constraints["seniority"]:
            constraints["required_fields"].append("main")
        return constraints

    def _extract_compare_request(self, user_messages: List[str]) -> Optional[List[str]]:
        compare_phrases = ["compare", "difference between", "vs ", "vs.", "what is the difference"]
        latest = user_messages[-1].lower()
        if not any(phrase in latest for phrase in compare_phrases):
            return None

        cleaned = re.sub(r"^(what is the difference between|compare between|compare|difference between)\s*", "", latest)
        cleaned = re.sub(r"\b(?:and|vs|versus|with)\b", "|", cleaned)
        cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned)
        candidates = [segment.strip() for segment in cleaned.split("|") if segment.strip()]
        candidates = [candidate for candidate in candidates if len(candidate) >= 2 and candidate not in {"and", "vs", "versus", "with"}]
        return candidates[:2] if candidates else None

    def _enough_context(self, constraints: Dict[str, List[str]]) -> bool:
        if constraints["roles"] and (constraints["goals"] or constraints["skills"] or constraints["seniority"]):
            return True
        if constraints["goals"] and (constraints["roles"] or constraints["skills"]):
            return True
        if constraints["skills"] and constraints["goals"]:
            return True
        return False

    def _choose_clarifying_question(self, constraints: Dict[str, List[str]]) -> str:
        if not constraints["roles"]:
            return "What is the role or job family for this assessment?"
        if not constraints["goals"] and not constraints["skills"]:
            return "Would you like to assess cognitive ability, personality, or workplace judgement for this hire?"
        return CLARIFYING_QUESTIONS[0]

    def _build_shortlist(self, constraints: Dict[str, List[str]]) -> List[Dict[str, str]]:
        items = search_items(constraints, limit=10)
        if not items and constraints["test_types"]:
            relaxed = constraints.copy()
            relaxed["test_types"] = []
            items = search_items(relaxed, limit=10)
        return [sanitize_recommendation(item) for item in items[:10]]

    def _build_recommendation_reply(self, constraints: Dict[str, List[str]], recommendations: List[Dict[str, str]]) -> str:
        role = constraints["roles"][0] if constraints["roles"] else None
        goal = ", ".join(constraints["goals"]) if constraints["goals"] else None
        if role and goal:
            return f"Got it. Here are {len(recommendations)} SHL assessments for a {role} focusing on {goal}."
        if role:
            return f"Got it. Here are {len(recommendations)} SHL assessments for a {role}."
        return f"Got it. Here are {len(recommendations)} SHL assessments that match your needs."
