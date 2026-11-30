import pytest


@pytest.mark.asyncio
async def test_email_classification_reply_and_assignment_fallback(client, auth_headers):
    create_res = await client.post(
        "/api/emails",
        json={
            "subject": "Urgent complaint: billing double charge",
            "sender": "customer@acme.com",
            "body": "This is unacceptable! I was charged twice on my invoice and need an urgent escalation.",
        },
        headers=auth_headers,
    )
    assert create_res.status_code == 201
    email = create_res.json()
    assert email["category"] == "Complaint"
    assert email["urgency"] in {"High", "Critical"}
    assert email["sentiment"] == "Negative"
    assert email["assigned_department"] == "Customer Support"
    assert email["ai_provider"] == "fallback"
    assert email["reply_approved"] is False

    email_id = email["id"]

    # Generate reply draft (must NOT auto-approve)
    reply_res = await client.post(
        f"/api/emails/{email_id}/generate-reply",
        headers=auth_headers,
    )
    assert reply_res.status_code == 200
    drafted = reply_res.json()
    assert drafted["reply_draft"]
    assert drafted["reply_approved"] is False

    # Reassign email department
    assign_res = await client.patch(
        f"/api/emails/{email_id}/assign",
        json={"assigned_department": "Finance", "urgency": "Critical"},
        headers=auth_headers,
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["assigned_department"] == "Finance"
    assert assign_res.json()["urgency"] == "Critical"

    # Approve reply draft explicitly
    approve_res = await client.patch(
        f"/api/emails/{email_id}/reply",
        json={
            "reply_draft": "Approved custom response regarding your duplicate charge.",
            "reply_approved": True,
        },
        headers=auth_headers,
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["reply_approved"] is True
    assert approve_res.json()["status"] == "Resolved"


@pytest.mark.asyncio
async def test_ai_service_groq_failure_falls_back_cleanly(monkeypatch):
    from app.services.ai_service import AIService

    service = AIService()

    class BrokenCompletions:
        async def create(self, **_kwargs):
            raise ConnectionError("Simulated Groq API outage")

    class BrokenChat:
        completions = BrokenCompletions()

    class BrokenClient:
        chat = BrokenChat()

    service.client = BrokenClient()
    result = await service.classify_email(
        subject="Server outage 500 error on login",
        sender="dev@client.io",
        body="Production API is down with critical 500 errors.",
    )
    assert result["category"] == "Technical Issue"
    assert result["urgency"] == "Critical"
    assert result["ai_provider"] == "fallback"
