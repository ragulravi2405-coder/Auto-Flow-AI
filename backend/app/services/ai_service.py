import json
import re
from typing import Any, Dict, List

from groq import AsyncGroq

from app.config import get_settings
from app.models.document import DocumentType
from app.models.email import EmailCategory, SentimentType, UrgencyLevel
from app.utils.logger import get_logger

logger = get_logger("autoflow.ai")

VALID_CATEGORIES = {c.value for c in EmailCategory}
VALID_URGENCIES = {u.value for u in UrgencyLevel}
VALID_SENTIMENTS = {s.value for s in SentimentType}
VALID_DOC_TYPES = {d.value for d in DocumentType}

CATEGORY_TO_DEPARTMENT = {
    EmailCategory.CUSTOMER_SUPPORT.value: "Customer Support",
    EmailCategory.COMPLAINT.value: "Customer Support",
    EmailCategory.PAYMENT.value: "Finance",
    EmailCategory.SALES.value: "Sales",
    EmailCategory.GENERAL_ENQUIRY.value: "Operations",
    EmailCategory.TECHNICAL_ISSUE.value: "Engineering",
}


class AIService:
    """Groq LLM integration with deterministic fallback when API is unavailable."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.api_key = (self.settings.GROQ_API_KEY or "").strip()
        self.model = self.settings.GROQ_MODEL
        self.client = AsyncGroq(api_key=self.api_key) if self.api_key else None

    async def _chat_json(
        self, system_prompt: str, user_prompt: str, temperature: float = 0.2
    ) -> Dict[str, Any]:
        if self.client is None:
            raise RuntimeError("GROQ_API_KEY is not configured.")

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or "{}"
        return json.loads(content)

    # ------------------------------------------------------------------
    # Email Classification & Summary
    # ------------------------------------------------------------------
    async def classify_email(
        self, subject: str, sender: str, body: str
    ) -> Dict[str, Any]:
        system_prompt = (
            "You are an enterprise AI operations analyst. Analyze the email and return ONLY valid JSON "
            "with exact keys: category, urgency, sentiment, summary, recommended_department.\n"
            f"Allowed category values: {sorted(VALID_CATEGORIES)}.\n"
            f"Allowed urgency values: {sorted(VALID_URGENCIES)}.\n"
            f"Allowed sentiment values: {sorted(VALID_SENTIMENTS)}.\n"
            "Keep summary concise (1-2 sentences)."
        )
        user_prompt = f"From: {sender}\nSubject: {subject}\n\nBody:\n{body[:6000]}"

        if self.client is not None:
            try:
                raw = await self._chat_json(system_prompt, user_prompt)
                category = raw.get("category")
                urgency = raw.get("urgency")
                sentiment = raw.get("sentiment")
                if category not in VALID_CATEGORIES:
                    category = self._fallback_classify_email(subject, body)["category"]
                if urgency not in VALID_URGENCIES:
                    urgency = UrgencyLevel.MEDIUM.value
                if sentiment not in VALID_SENTIMENTS:
                    sentiment = SentimentType.NEUTRAL.value
                dept = raw.get("recommended_department") or CATEGORY_TO_DEPARTMENT.get(
                    category, "Operations"
                )
                summary = str(raw.get("summary") or "").strip() or self._summarize_text(body)
                return {
                    "category": category,
                    "urgency": urgency,
                    "sentiment": sentiment,
                    "summary": summary,
                    "recommended_department": dept,
                    "ai_provider": "groq",
                }
            except Exception as exc:
                logger.warning("Groq classify_email failed, using fallback: %s", exc)

        return self._fallback_classify_email(subject, body)

    def _fallback_classify_email(self, subject: str, body: str) -> Dict[str, Any]:
        text = f"{subject} {body}".lower()

        if any(w in text for w in ["complaint", "unacceptable", "angry", "terrible", "disappointed", "refund demand", "escalate"]):
            category = EmailCategory.COMPLAINT.value
        elif any(w in text for w in ["invoice", "payment", "billing", "receipt", "wire", "transaction", "overdue", "charge"]):
            category = EmailCategory.PAYMENT.value
        elif any(w in text for w in ["error", "bug", "crash", "500", "api", "login failed", "outage", "server", "exception"]):
            category = EmailCategory.TECHNICAL_ISSUE.value
        elif any(w in text for w in ["pricing", "quote", "demo", "enterprise plan", "purchase", "license", "sales"]):
            category = EmailCategory.SALES.value
        elif any(w in text for w in ["help", "support", "assist", "ticket", "account", "question about my order"]):
            category = EmailCategory.CUSTOMER_SUPPORT.value
        else:
            category = EmailCategory.GENERAL_ENQUIRY.value

        if any(w in text for w in ["outage", "production down", "critical", "urgent", "immediately", "security breach", "asap"]):
            urgency = UrgencyLevel.CRITICAL.value if ("outage" in text or "critical" in text or "production down" in text) else UrgencyLevel.HIGH.value
        elif category == EmailCategory.COMPLAINT.value or any(w in text for w in ["overdue", "deadline", "escalate", "broken"]):
            urgency = UrgencyLevel.HIGH.value
        elif category in {EmailCategory.GENERAL_ENQUIRY.value, EmailCategory.SALES.value}:
            urgency = UrgencyLevel.LOW.value if "when you have time" in text else UrgencyLevel.MEDIUM.value
        else:
            urgency = UrgencyLevel.MEDIUM.value

        if any(w in text for w in ["thank", "great", "love", "appreciate", "pleased", "excited"]):
            sentiment = SentimentType.POSITIVE.value
        elif any(w in text for w in ["angry", "frustrated", "terrible", "broken", "unacceptable", "complaint", "failed", "delay"]):
            sentiment = SentimentType.NEGATIVE.value
        else:
            sentiment = SentimentType.NEUTRAL.value

        return {
            "category": category,
            "urgency": urgency,
            "sentiment": sentiment,
            "summary": self._summarize_text(body, fallback_prefix=subject),
            "recommended_department": CATEGORY_TO_DEPARTMENT.get(category, "Operations"),
            "ai_provider": "fallback",
        }

    # ------------------------------------------------------------------
    # Email Reply Draft Generation
    # ------------------------------------------------------------------
    async def generate_email_reply(
        self,
        subject: str,
        sender: str,
        body: str,
        category: str,
        urgency: str,
        sentiment: str,
    ) -> Dict[str, Any]:
        system_prompt = (
            "You are a professional business communication assistant. Draft a polite, clear, "
            "actionable reply email. Return ONLY valid JSON with key: reply_draft. "
            "Do not fabricate policy promises or refunds."
        )
        user_prompt = (
            f"Sender: {sender}\nSubject: {subject}\nCategory: {category}\n"
            f"Urgency: {urgency}\nSentiment: {sentiment}\n\nOriginal Message:\n{body[:6000]}"
        )

        if self.client is not None:
            try:
                raw = await self._chat_json(system_prompt, user_prompt, temperature=0.35)
                draft = str(raw.get("reply_draft") or "").strip()
                if draft:
                    return {"reply_draft": draft, "ai_provider": "groq"}
            except Exception as exc:
                logger.warning("Groq generate_email_reply failed, using fallback: %s", exc)

        return {
            "reply_draft": self._fallback_reply_draft(subject, sender, category, urgency),
            "ai_provider": "fallback",
        }

    def _fallback_reply_draft(
        self, subject: str, sender: str, category: str, urgency: str
    ) -> str:
        dept = CATEGORY_TO_DEPARTMENT.get(category, "Operations")
        opener = (
            "Thank you for reaching out and bringing this matter to our immediate attention."
            if urgency in {UrgencyLevel.HIGH.value, UrgencyLevel.CRITICAL.value}
            else "Thank you for contacting us."
        )
        return (
            f"Hello,\n\n"
            f"{opener} We have received your message regarding \"{subject}\" and routed it to our {dept} team.\n\n"
            f"A specialist is reviewing the details and will follow up with a full update shortly.\n\n"
            f"Best regards,\nAutoFlow Operations Team"
        )

    # ------------------------------------------------------------------
    # Document Analysis & Invoice Extraction
    # ------------------------------------------------------------------
    async def analyze_document(self, filename: str, raw_text: str) -> Dict[str, Any]:
        system_prompt = (
            "You are a business document intelligence engine. Analyze the extracted document text and return ONLY valid JSON "
            "with exact keys: document_type, summary, extracted_fields.\n"
            f"Allowed document_type values: {sorted(VALID_DOC_TYPES)}.\n"
            "extracted_fields must be an object containing keys when present (or null): "
            "invoice_number, date, vendor, total_amount, payment_status, key_highlights (list of strings)."
        )
        user_prompt = f"Filename: {filename}\n\nExtracted Text:\n{raw_text[:8000]}"

        if self.client is not None and raw_text.strip():
            try:
                raw = await self._chat_json(system_prompt, user_prompt, temperature=0.1)
                doc_type = raw.get("document_type")
                if doc_type not in VALID_DOC_TYPES:
                    doc_type = self._fallback_analyze_document(filename, raw_text)["document_type"]
                extracted = raw.get("extracted_fields") or {}
                if not isinstance(extracted, dict):
                    extracted = {}
                summary = str(raw.get("summary") or "").strip() or self._summarize_text(raw_text)
                return {
                    "document_type": doc_type,
                    "summary": summary,
                    "extracted_fields": extracted,
                    "ai_provider": "groq",
                }
            except Exception as exc:
                logger.warning("Groq analyze_document failed, using fallback: %s", exc)

        return self._fallback_analyze_document(filename, raw_text)

    def _fallback_analyze_document(self, filename: str, raw_text: str) -> Dict[str, Any]:
        combined = f"{filename}\n{raw_text}"
        lower = combined.lower()

        if "invoice" in lower or "inv-" in lower or "amount due" in lower:
            doc_type = DocumentType.INVOICE.value
        elif "receipt" in lower:
            doc_type = DocumentType.RECEIPT.value
        elif "agreement" in lower or "contract" in lower or "terms and conditions" in lower:
            doc_type = DocumentType.CONTRACT.value
        elif "proposal" in lower or "statement of work" in lower:
            doc_type = DocumentType.PROPOSAL.value
        elif "report" in lower or "quarterly" in lower:
            doc_type = DocumentType.REPORT.value
        else:
            doc_type = DocumentType.OTHER.value

        inv_match = re.search(
            r"(?:invoice[ \t]*(?:no\.?|number|#)|inv[ \t]*(?:no\.?|#))[ \t]*[:#-]?[ \t]*([A-Z0-9][A-Z0-9-]{2,24})",
            raw_text,
            re.IGNORECASE,
        ) or re.search(r"\b(INV-[A-Z0-9-]{3,20})\b", raw_text, re.IGNORECASE)
        date_match = re.search(
            r"(?:date[ \t]*[:\-][ \t]*)(\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|[A-Za-z]{3,9}\s+\d{1,2},\s*\d{4})",
            raw_text,
            re.IGNORECASE,
        )
        vendor_match = re.search(
            r"(?:vendor|from|billed[ \t]*by|company)[ \t]*[:\-][ \t]*([^\n\r]{2,60})",
            raw_text,
            re.IGNORECASE,
        )
        amount_match = re.search(
            r"(?:total[ \t]*(?:amount|due)?|amount[ \t]*due|grand[ \t]*total)[ \t]*[:\-]?[ \t]*([$€£]?[ \t]*[\d,]+(?:\.\d{2})?)",
            raw_text,
            re.IGNORECASE,
        )

        if "paid" in lower and "unpaid" not in lower:
            payment_status = "Paid"
        elif "overdue" in lower:
            payment_status = "Overdue"
        elif "pending" in lower or "unpaid" in lower or "due" in lower:
            payment_status = "Pending"
        else:
            payment_status = None

        extracted_fields = {
            "invoice_number": inv_match.group(1).strip() if inv_match else None,
            "date": date_match.group(1).strip() if date_match else None,
            "vendor": vendor_match.group(1).strip() if vendor_match else None,
            "total_amount": amount_match.group(1).strip() if amount_match else None,
            "payment_status": payment_status,
            "key_highlights": [
                line.strip()
                for line in raw_text.splitlines()
                if line.strip()
            ][:3],
        }

        return {
            "document_type": doc_type,
            "summary": self._summarize_text(raw_text, fallback_prefix=filename),
            "extracted_fields": extracted_fields,
            "ai_provider": "fallback",
        }

    # ------------------------------------------------------------------
    # Business Analytics Executive Summary
    # ------------------------------------------------------------------
    async def generate_daily_summary(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        system_prompt = (
            "You are an AI COO summarizing operational metrics for an enterprise dashboard. "
            "Return ONLY valid JSON with keys: executive_summary (string), highlights (list of 3 strings), "
            "recommendations (list of 3 strings). Use only the metrics provided."
        )
        user_prompt = f"Operational metrics snapshot:\n{json.dumps(metrics, default=str)}"

        if self.client is not None:
            try:
                raw = await self._chat_json(system_prompt, user_prompt, temperature=0.25)
                summary = str(raw.get("executive_summary") or "").strip()
                highlights = raw.get("highlights") or []
                recommendations = raw.get("recommendations") or []
                if summary and isinstance(highlights, list) and isinstance(recommendations, list):
                    return {
                        "ai_provider": "groq",
                        "executive_summary": summary,
                        "highlights": [str(h) for h in highlights[:5]],
                        "recommendations": [str(r) for r in recommendations[:5]],
                    }
            except Exception as exc:
                logger.warning("Groq generate_daily_summary failed, using fallback: %s", exc)

        return self._fallback_daily_summary(metrics)

    def _fallback_daily_summary(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        total_emails = metrics.get("total_emails", 0)
        high_emails = metrics.get("high_priority_emails", 0)
        total_docs = metrics.get("total_documents", 0)
        pending_tasks = metrics.get("pending_tasks", 0)
        completed_tasks = metrics.get("completed_tasks", 0)
        success_rate = metrics.get("workflow_success_rate", 100.0)

        summary = (
            f"AutoFlow AI has processed {total_emails} email(s) ({high_emails} high/critical priority) "
            f"and {total_docs} document(s), with {completed_tasks} completed task(s) and {pending_tasks} pending task(s). "
            f"Automated workflow reliability stands at {success_rate}%."
        )
        highlights: List[str] = [
            f"{total_emails} total emails ingested, including {high_emails} high-priority items.",
            f"{total_docs} PDF business documents analyzed and stored.",
            f"Workflow engine success rate is currently {success_rate}% across {metrics.get('total_workflow_runs', 0)} run(s).",
        ]
        recommendations: List[str] = []
        if high_emails > 0:
            recommendations.append("Review high-priority and complaint emails awaiting draft approval.")
        if pending_tasks > 0:
            recommendations.append(f"Prioritize {pending_tasks} pending task(s) to reduce operational backlog.")
        if not recommendations:
            recommendations.append("Operations are healthy; monitor incoming workflows for SLA compliance.")
        recommendations.append("Verify active workflow rules align with current department routing targets.")

        return {
            "ai_provider": "fallback",
            "executive_summary": summary,
            "highlights": highlights,
            "recommendations": recommendations[:3],
        }

    @staticmethod
    def _summarize_text(text: str, fallback_prefix: str = "") -> str:
        cleaned = " ".join((text or "").split())
        if not cleaned:
            return f"Document '{fallback_prefix}' contains no extractable text."
        if len(cleaned) <= 220:
            return cleaned
        return cleaned[:217].rstrip() + "..."
