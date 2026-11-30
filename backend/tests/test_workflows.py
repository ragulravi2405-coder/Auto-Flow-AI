import pytest

from app.automation.rules import RuleEvaluator


def test_rule_evaluator_operators():
    context = {
        "category": "Complaint",
        "urgency": "High",
        "subject": "Urgent billing complaint #42",
    }
    assert RuleEvaluator.matches_all(
        [
            {"field": "category", "operator": "equals", "value": "Complaint"},
            {"field": "subject", "operator": "contains", "value": "billing"},
            {"field": "urgency", "operator": "in", "value": ["High", "Critical"]},
            {"field": "urgency", "operator": "not_equals", "value": "Low"},
        ],
        context,
    )
    assert not RuleEvaluator.matches_all(
        [{"field": "category", "operator": "equals", "value": "Sales"}],
        context,
    )


@pytest.mark.asyncio
async def test_workflow_auto_executes_on_complaint_email(client, auth_headers):
    wf_res = await client.post(
        "/api/workflows",
        json={
            "name": "Escalate Complaint Rule",
            "description": "Auto mark High priority, assign Support, create task, and notify",
            "trigger_event": "email_classified",
            "conditions": [
                {"field": "category", "operator": "equals", "value": "Complaint"}
            ],
            "actions": [
                {"type": "set_priority", "params": {"priority": "Critical"}},
                {"type": "assign_department", "params": {"department": "Customer Support"}},
                {"type": "create_task", "params": {"priority": "High", "department": "Customer Support"}},
                {"type": "notify", "params": {"message": "Complaint escalated!", "severity": "warning"}},
            ],
            "is_active": True,
        },
        headers=auth_headers,
    )
    assert wf_res.status_code == 201
    wf_id = wf_res.json()["id"]

    # Ingest a Complaint email (triggers email_classified workflow automatically)
    email_res = await client.post(
        "/api/emails",
        json={
            "subject": "Formal complaint regarding outage",
            "sender": "angry.client@enterprise.io",
            "body": "This service quality is unacceptable and we demand an immediate escalation.",
        },
        headers=auth_headers,
    )
    assert email_res.status_code == 201
    email_data = email_res.json()
    assert email_data["category"] == "Complaint"
    assert email_data["urgency"] == "Critical"
    assert email_data["assigned_department"] == "Customer Support"

    # Verify workflow created a real task
    tasks_res = await client.get("/api/tasks", headers=auth_headers)
    assert tasks_res.status_code == 200
    assert tasks_res.json()["total"] == 1
    assert tasks_res.json()["items"][0]["source_type"] == "workflow"

    # Verify workflow execution log recorded
    logs_res = await client.get(f"/api/workflows/logs?workflow_id={wf_id}", headers=auth_headers)
    assert logs_res.status_code == 200
    assert logs_res.json()["total"] == 1
    log_item = logs_res.json()["items"][0]
    assert log_item["status"] == "success"
    assert len(log_item["actions_executed"]) == 4


@pytest.mark.asyncio
async def test_workflow_manual_execute_and_failure_logging(client, auth_headers):
    bad_wf_res = await client.post(
        "/api/workflows",
        json={
            "name": "Faulty Action Rule",
            "trigger_event": "manual",
            "conditions": [],
            "actions": [{"type": "unknown_action_type", "params": {}}],
            "is_active": True,
        },
        headers=auth_headers,
    )
    assert bad_wf_res.status_code == 201
    wf_id = bad_wf_res.json()["id"]

    exec_res = await client.post(
        f"/api/workflows/{wf_id}/execute",
        json={"context": {"sample": "test"}},
        headers=auth_headers,
    )
    assert exec_res.status_code == 200
    log = exec_res.json()
    assert log["status"] == "failed"
    assert "Unsupported workflow action type" in log["error_message"]
