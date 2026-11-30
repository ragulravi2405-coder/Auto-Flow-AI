from typing import Any, Dict
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.workflow import ConditionOperator, TriggerEvent
from app.schemas.email import EmailCreate
from app.schemas.task import TaskCreate
from app.schemas.workflow import WorkflowAction, WorkflowCondition, WorkflowCreate
from app.services.email_service import EmailService
from app.services.task_service import TaskService
from app.services.workflow_engine import WorkflowEngine


async def seed_demo_workspace(
    db: AsyncIOMotorDatabase, actor_id: str, actor_name: str
) -> Dict[str, Any]:
    """Populate realistic starter workflows, emails, and tasks when workspace is empty."""
    wf_engine = WorkflowEngine(db)
    email_service = EmailService(db)
    task_service = TaskService(db)

    created_counts = {"workflows": 0, "emails": 0, "tasks": 0}

    existing_wf = await db.workflows.count_documents({})
    if existing_wf == 0:
        starter_workflows = [
            WorkflowCreate(
                name="Escalate Customer Complaints",
                description="Automatically mark complaints High Priority, route to Customer Support, create a follow-up task, and notify the dashboard.",
                trigger_event=TriggerEvent.EMAIL_CLASSIFIED,
                conditions=[
                    WorkflowCondition(
                        field="category",
                        operator=ConditionOperator.EQUALS,
                        value="Complaint",
                    )
                ],
                actions=[
                    WorkflowAction(type="set_priority", params={"priority": "High"}),
                    WorkflowAction(type="assign_department", params={"department": "Customer Support"}),
                    WorkflowAction(type="create_task", params={"priority": "High", "department": "Customer Support"}),
                    WorkflowAction(type="notify", params={"message": "Complaint escalated automatically.", "severity": "warning"}),
                ],
                is_active=True,
            ),
            WorkflowCreate(
                name="Route Payment Enquiries to Finance",
                description="Assign payment and billing emails to Finance and create an invoice verification task.",
                trigger_event=TriggerEvent.EMAIL_CLASSIFIED,
                conditions=[
                    WorkflowCondition(
                        field="category",
                        operator=ConditionOperator.EQUALS,
                        value="Payment",
                    )
                ],
                actions=[
                    WorkflowAction(type="assign_department", params={"department": "Finance"}),
                    WorkflowAction(type="create_task", params={"priority": "Medium", "department": "Finance"}),
                ],
                is_active=True,
            ),
            WorkflowCreate(
                name="Alert Critical Task SLA",
                description="Notify dashboard operations immediately when a Critical task is created.",
                trigger_event=TriggerEvent.TASK_CRITICAL,
                conditions=[
                    WorkflowCondition(
                        field="priority",
                        operator=ConditionOperator.EQUALS,
                        value="Critical",
                    )
                ],
                actions=[
                    WorkflowAction(type="notify", params={"message": "Critical priority task requires immediate owner review.", "severity": "error"}),
                ],
                is_active=True,
            ),
        ]
        for wf in starter_workflows:
            await wf_engine.create_workflow(wf, actor_id, actor_name)
            created_counts["workflows"] += 1

    existing_emails = await db.emails.count_documents({})
    if existing_emails == 0:
        starter_emails = [
            EmailCreate(
                subject="Urgent complaint: repeated checkout failure",
                sender="maya.patel@northstar.io",
                body="This is unacceptable. Our procurement team received duplicate charges and failed checkout errors twice today. Please escalate immediately.",
            ),
            EmailCreate(
                subject="Invoice INV-9041 payment confirmation",
                sender="ap@lumina-retail.com",
                body="Hello Finance team, please confirm receipt of our wire payment for invoice INV-9041 and send an updated billing receipt.",
            ),
            EmailCreate(
                subject="Enterprise license pricing for 120 seats",
                sender="david.kim@horizonlabs.co",
                body="We would like a quote and product demo for 120 annual enterprise seats next quarter.",
            ),
        ]
        for em in starter_emails:
            await email_service.create_email(em, actor_id, actor_name, auto_classify=True)
            created_counts["emails"] += 1

    existing_tasks = await db.tasks.count_documents({})
    if existing_tasks == 0:
        starter_tasks = [
            TaskCreate(
                title="Reconcile Q4 vendor invoices",
                description="Verify extracted PDF invoice totals against ledger records.",
                priority="Medium",
                status="In Progress",
                department="Finance",
            ),
            TaskCreate(
                title="Review enterprise SLA onboarding checklist",
                description="Prepare kickoff packet for Horizon Labs demo request.",
                priority="Low",
                status="Completed",
                department="Sales",
            ),
        ]
        for tk in starter_tasks:
            await task_service.create_task(tk, actor_id, actor_name)
            created_counts["tasks"] += 1

    return created_counts
