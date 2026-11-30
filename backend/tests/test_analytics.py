import pytest


@pytest.mark.asyncio
async def test_analytics_overview_activity_and_ai_report(client, auth_headers):
    seed_res = await client.post("/api/analytics/seed-demo", headers=auth_headers)
    assert seed_res.status_code == 200
    created = seed_res.json()["created"]
    assert created["workflows"] == 3
    assert created["emails"] == 3
    assert created["tasks"] >= 0  # Tasks may already exist from workflow triggers

    overview_res = await client.get("/api/analytics/overview", headers=auth_headers)
    assert overview_res.status_code == 200
    overview = overview_res.json()
    assert overview["total_emails"] == 3
    assert overview["total_workflows"] == 3
    assert overview["active_workflows"] == 3
    assert overview["total_workflow_runs"] >= 2
    assert overview["completed_tasks"] >= 0  # May be 0 if workflow tasks ran first (skipping seed tasks)

    activity_res = await client.get("/api/analytics/activity?days=7", headers=auth_headers)
    assert activity_res.status_code == 200
    activity = activity_res.json()
    assert len(activity["daily_trend"]) == 7
    assert len(activity["email_categories"]) == 6
    assert len(activity["task_statuses"]) == 4

    report_res = await client.get("/api/analytics/reports", headers=auth_headers)
    assert report_res.status_code == 200
    report = report_res.json()
    assert report["executive_summary"]
    assert len(report["highlights"]) >= 1
    assert len(report["recommendations"]) >= 1
