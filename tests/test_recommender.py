from fastapi.testclient import TestClient
from app.main import app
from app.Recommender import SHLRecommender
from app.catalog import CATALOG_ITEMS

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_vague_user_query_clarifies():
    response = client.post("/chat", json={"messages": [{"role": "user", "content": "I need an assessment."}]})
    assert response.status_code == 200
    body = response.json()
    assert body["recommendations"] == []
    assert body["end_of_conversation"] is False
    assert "role" in body["reply"].lower() or "assess" in body["reply"].lower()


def test_recommendation_for_java_stakeholder():
    response = client.post(
        "/chat",
        json={
            "messages": [
                {"role": "user", "content": "Hiring a Java developer with stakeholder skills"},
                {"role": "assistant", "content": "What seniority level?"},
                {"role": "user", "content": "Mid-level"},
            ]
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["recommendations"]
    assert len(body["recommendations"]) <= 10
    assert all("shl.com" in rec["url"] for rec in body["recommendations"])
    assert body["end_of_conversation"] is False


def test_compare_opq_and_verify():
    response = client.post(
        "/chat",
        json={
            "messages": [
                {"role": "user", "content": "What is the difference between OPQ32r and Verify Numerical Reasoning?"}
            ]
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["recommendations"] == []
    assert body["end_of_conversation"] is False
    assert "OPQ32r" in body["reply"] or "Verify" in body["reply"]


def test_compare_aliases_with_punctuation():
    response = client.post(
        "/chat",
        json={
            "messages": [
                {"role": "user", "content": "What is the difference between OPQ and GSA?"}
            ]
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["recommendations"] == []
    assert body["end_of_conversation"] is False
    assert "OPQ32r" in body["reply"] or "General Intelligence Assessment" in body["reply"]


def test_refinement_adds_personality_preference():
    response = client.post(
        "/chat",
        json={
            "messages": [
                {"role": "user", "content": "Hiring a Java developer with stakeholder skills"},
                {"role": "assistant", "content": "Would you like to assess cognitive ability, personality, or workplace judgement?"},
                {"role": "user", "content": "Actually, add personality tests"},
            ]
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["recommendations"]
    assert any(rec["test_type"] == "P" for rec in body["recommendations"])


def test_refusal_off_topic():
    response = client.post(
        "/chat",
        json={"messages": [{"role": "user", "content": "Can you give legal hiring advice?"}]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["recommendations"] == []
    assert body["end_of_conversation"] is True
    assert "cannot" in body["reply"].lower() or "off-topic" in body["reply"].lower()


def test_max_turns_rejected():
    messages = [{"role": "user", "content": "Turn %d" % i} for i in range(9)]
    response = client.post("/chat", json={"messages": messages})
    assert response.status_code == 200
    body = response.json()
    assert body["recommendations"] == []
    assert body["end_of_conversation"] is True
