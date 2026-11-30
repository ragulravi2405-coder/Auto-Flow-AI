// Demo data for frontend development — not connected to backend yet
export const DEMO_OVERVIEW = {
  total_emails: 142,
  total_documents: 38,
  total_workflows: 7,
  active_workflows: 5,
  pending_tasks: 23,
  in_progress_tasks: 11,
  completed_tasks: 87,
  failed_tasks: 3,
  high_priority_emails: 18,
  total_workflow_runs: 94,
  workflow_success_rate: 96.8,
  workflow_failure_rate: 3.2,
};

export const DEMO_EMAILS = [
  { id: "1", subject: "Urgent complaint: checkout failure", sender: "maya.patel@northstar.io", category: "Complaint", urgency: "Critical", sentiment: "Negative", status: "Classified", assigned_department: "Customer Support", summary: "Customer reports repeated double-charge on checkout, demands immediate escalation.", reply_approved: false, created_at: "2026-11-30T07:12:00Z" },
  { id: "2", subject: "Invoice INV-9041 payment confirmation", sender: "ap@lumina-retail.com", category: "Payment", urgency: "Medium", sentiment: "Neutral", status: "In Review", assigned_department: "Finance", summary: "Request to confirm receipt of wire payment for INV-9041 and issue updated billing receipt.", reply_approved: false, created_at: "2026-11-30T06:45:00Z" },
  { id: "3", subject: "Enterprise license pricing – 120 seats", sender: "david.kim@horizonlabs.co", category: "Sales", urgency: "Low", sentiment: "Positive", status: "Classified", assigned_department: "Sales", summary: "Prospective customer requesting enterprise quote and demo for 120 seats.", reply_approved: true, created_at: "2026-11-29T15:30:00Z" },
  { id: "4", subject: "API 500 error on production login endpoint", sender: "dev@client.io", category: "Technical Issue", urgency: "High", sentiment: "Negative", status: "New", assigned_department: "Engineering", summary: "Critical 500 errors on login affecting all production users.", reply_approved: false, created_at: "2026-11-29T14:00:00Z" },
  { id: "5", subject: "General question about onboarding", sender: "hr@newcorp.com", category: "General Enquiry", urgency: "Low", sentiment: "Positive", status: "Resolved", assigned_department: "Operations", summary: "New client asking about standard onboarding timeline and support availability.", reply_approved: true, created_at: "2026-11-28T10:00:00Z" },
];

export const DEMO_DOCUMENTS = [
  { id: "1", filename: "invoice_nov_2026.pdf", document_type: "Invoice", status: "Processed", file_size: 48200, page_count: 2, summary: "Vendor invoice for cloud hosting services.", extracted_fields: { invoice_number: "INV-2026-0842", vendor: "CloudScale Technologies", total_amount: "$2,450.00", payment_status: "Pending", date: "2026-11-15" }, created_at: "2026-11-30T08:00:00Z" },
  { id: "2", filename: "q4_financial_report.pdf", document_type: "Report", status: "Processed", file_size: 182000, page_count: 12, summary: "Quarterly financial summary for Q4 2026 including revenue and expense breakdown.", extracted_fields: {}, created_at: "2026-11-29T12:00:00Z" },
  { id: "3", filename: "nda_horizonlabs.pdf", document_type: "Contract", status: "Processed", file_size: 95000, page_count: 5, summary: "Non-disclosure agreement with Horizon Labs Co for enterprise pilot.", extracted_fields: { vendor: "Horizon Labs Co.", date: "2026-11-20" }, created_at: "2026-11-28T09:30:00Z" },
  { id: "4", filename: "receipt_aws_nov.pdf", document_type: "Receipt", status: "Processed", file_size: 22000, page_count: 1, summary: "AWS cloud service receipt for November 2026.", extracted_fields: { total_amount: "$890.00", payment_status: "Paid", date: "2026-11-01" }, created_at: "2026-11-27T11:00:00Z" },
  { id: "5", filename: "proposal_lumina.pdf", document_type: "Proposal", status: "Uploaded", file_size: 134000, page_count: 8, summary: null, extracted_fields: {}, created_at: "2026-11-30T09:15:00Z" },
];

export const DEMO_WORKFLOWS = [
  { id: "1", name: "Escalate Customer Complaints", trigger_event: "email_classified", is_active: true, execution_count: 32, conditions: [{ field: "category", operator: "equals", value: "Complaint" }], actions: [{ type: "set_priority" }, { type: "assign_department" }, { type: "create_task" }, { type: "notify" }], created_at: "2026-11-01T10:00:00Z" },
  { id: "2", name: "Route Payment Enquiries to Finance", trigger_event: "email_classified", is_active: true, execution_count: 18, conditions: [{ field: "category", operator: "equals", value: "Payment" }], actions: [{ type: "assign_department" }, { type: "create_task" }], created_at: "2026-11-01T10:00:00Z" },
  { id: "3", name: "Alert Critical Task SLA", trigger_event: "task_critical", is_active: true, execution_count: 7, conditions: [{ field: "priority", operator: "equals", value: "Critical" }], actions: [{ type: "notify" }], created_at: "2026-11-05T10:00:00Z" },
  { id: "4", name: "Daily Business Report", trigger_event: "scheduled_daily", is_active: false, execution_count: 44, conditions: [], actions: [{ type: "generate_daily_report" }], created_at: "2026-10-20T10:00:00Z" },
];

export const DEMO_TASKS = [
  { id: "1", title: "Follow up on billing complaint #42", description: "Customer reported double charge; verify with finance.", priority: "Critical", status: "Pending", department: "Customer Support", source_type: "workflow", created_at: "2026-11-30T07:14:00Z" },
  { id: "2", title: "Reconcile Q4 vendor invoices", description: "Verify extracted PDF invoice totals against ledger.", priority: "Medium", status: "In Progress", department: "Finance", source_type: "manual", created_at: "2026-11-29T09:00:00Z" },
  { id: "3", title: "Review enterprise SLA checklist for Horizon Labs", description: "Prepare kickoff packet for demo request.", priority: "Low", status: "Completed", department: "Sales", source_type: "manual", created_at: "2026-11-28T14:00:00Z" },
  { id: "4", title: "Investigate production 500 errors", description: "API login endpoint returning 500 for all users.", priority: "High", status: "In Progress", department: "Engineering", source_type: "workflow", created_at: "2026-11-29T14:05:00Z" },
  { id: "5", title: "Approve NDA with Horizon Labs", description: "Legal review of NDA document uploaded.", priority: "Medium", status: "Pending", department: "Legal", source_type: "manual", created_at: "2026-11-28T10:00:00Z" },
];

export const DEMO_ACTIVITY = [
  { id: "1", actor_name: "Workflow Engine", action: "workflow_executed", resource_type: "workflow", message: "Escalate Customer Complaints executed successfully.", severity: "info", is_read: false, created_at: "2026-11-30T07:14:00Z" },
  { id: "2", actor_name: "Maya Patel (AI)", action: "email_classified", resource_type: "email", message: "Email 'Urgent complaint: checkout failure' classified as Complaint (Critical urgency).", severity: "warning", is_read: false, created_at: "2026-11-30T07:12:00Z" },
  { id: "3", actor_name: "System", action: "document_processed", resource_type: "document", message: "Processed 'invoice_nov_2026.pdf' as Invoice. Extracted INV-2026-0842.", severity: "info", is_read: true, created_at: "2026-11-30T08:02:00Z" },
  { id: "4", actor_name: "Admin User", action: "task_created", resource_type: "task", message: "Task 'Follow up on billing complaint #42' created (Critical priority).", severity: "warning", is_read: false, created_at: "2026-11-30T07:14:30Z" },
  { id: "5", actor_name: "Admin User", action: "user_login", resource_type: "user", message: "Admin User signed in.", severity: "info", is_read: true, created_at: "2026-11-30T07:00:00Z" },
  { id: "6", actor_name: "Workflow Engine", action: "workflow_executed", resource_type: "workflow", message: "Route Payment Enquiries to Finance executed successfully.", severity: "info", is_read: true, created_at: "2026-11-29T16:30:00Z" },
];

export const DEMO_TREND = [
  { date: "Nov 24", emails: 12, documents: 3, workflows: 8, tasks: 5 },
  { date: "Nov 25", emails: 18, documents: 5, workflows: 12, tasks: 9 },
  { date: "Nov 26", emails: 9, documents: 2, workflows: 6, tasks: 4 },
  { date: "Nov 27", emails: 24, documents: 7, workflows: 15, tasks: 12 },
  { date: "Nov 28", emails: 31, documents: 8, workflows: 20, tasks: 16 },
  { date: "Nov 29", emails: 22, documents: 6, workflows: 18, tasks: 14 },
  { date: "Nov 30", emails: 26, documents: 7, workflows: 15, tasks: 11 },
];

export const DEMO_EMAIL_CATEGORIES = [
  { name: "Complaint", count: 28, color: "#EF4444" },
  { name: "Payment", count: 35, color: "#F59E0B" },
  { name: "Sales", count: 22, color: "#10B981" },
  { name: "Technical Issue", count: 19, color: "#6366F1" },
  { name: "Customer Support", count: 24, color: "#3B82F6" },
  { name: "General Enquiry", count: 14, color: "#8B5CF6" },
];
