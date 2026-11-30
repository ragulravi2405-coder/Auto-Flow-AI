import pytest


@pytest.mark.asyncio
async def test_task_crud_lifecycle_and_filtering(client, auth_headers):
    create_res = await client.post(
        "/api/tasks",
        json={
            "title": "Follow up on billing invoice",
            "description": "Verify payment status for ACME Corp",
            "priority": "High",
            "status": "Pending",
            "department": "Finance",
        },
        headers=auth_headers,
    )
    assert create_res.status_code == 201
    task = create_res.json()
    task_id = task["id"]
    assert task["priority"] == "High"
    assert len(task["history"]) == 1

    # List & filter
    list_res = await client.get(
        "/api/tasks?priority=High&search=ACME",
        headers=auth_headers,
    )
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    # Update status
    patch_res = await client.patch(
        f"/api/tasks/{task_id}",
        json={"status": "Completed"},
        headers=auth_headers,
    )
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["status"] == "Completed"
    assert len(updated["history"]) == 2

    # Delete task
    del_res = await client.delete(f"/api/tasks/{task_id}", headers=auth_headers)
    assert del_res.status_code == 200

    get_missing = await client.get(f"/api/tasks/{task_id}", headers=auth_headers)
    assert get_missing.status_code == 404
