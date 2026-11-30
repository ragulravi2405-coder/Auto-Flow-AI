from typing import Any, Dict, List

from app.models.workflow import ConditionOperator


class RuleEvaluator:
    """Evaluates structured WHEN/CONDITION rules against an event context dictionary."""

    @staticmethod
    def _extract_field(context: Dict[str, Any], field_path: str) -> Any:
        current: Any = context
        for part in field_path.split("."):
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        return current

    @classmethod
    def evaluate_condition(
        cls, condition: Dict[str, Any], context: Dict[str, Any]
    ) -> bool:
        field = condition.get("field", "")
        operator = condition.get("operator", ConditionOperator.EQUALS.value)
        expected = condition.get("value")
        actual = cls._extract_field(context, field)

        if actual is None:
            return False

        actual_norm = str(actual).strip().lower()

        if operator == ConditionOperator.EQUALS.value:
            return actual_norm == str(expected).strip().lower()

        if operator == ConditionOperator.NOT_EQUALS.value:
            return actual_norm != str(expected).strip().lower()

        if operator == ConditionOperator.CONTAINS.value:
            return str(expected).strip().lower() in actual_norm

        if operator == ConditionOperator.IN.value:
            if isinstance(expected, list):
                allowed = {str(item).strip().lower() for item in expected}
            else:
                allowed = {s.strip().lower() for s in str(expected).split(",") if s.strip()}
            return actual_norm in allowed

        return False

    @classmethod
    def matches_all(
        cls, conditions: List[Dict[str, Any]], context: Dict[str, Any]
    ) -> bool:
        if not conditions:
            return True
        return all(cls.evaluate_condition(cond, context) for cond in conditions)
