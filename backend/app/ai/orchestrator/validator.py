from __future__ import annotations

from dataclasses import dataclass, field

from app.ai.agents.contracts import AgentResponse, ExecutionStatus


@dataclass
class ValidationResult:
    """Represents the outcome of agent response validation per TDD §29."""

    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class OutputValidator:
    """Validates structured AgentResponse contracts before results enter

    workflow state per TDD §29 and §30.
    """

    def validate(
        self,
        response: AgentResponse,
        expected_agent_id: str | None = None,
        expected_execution_id: str | None = None,
    ) -> ValidationResult:
        """Perform structural, traceability, and consistency validation on an

        AgentResponse per TDD §29.2, §29.4, and §30.9.
        """
        errors: list[str] = []
        warnings: list[str] = []

        if not isinstance(response, AgentResponse):
            return ValidationResult(
                is_valid=False,
                errors=["Payload must be an instance of AgentResponse."],
            )

        # 1. Structural validation of required identity fields (TDD §29.2)
        if not response.execution_id or not isinstance(response.execution_id, str):
            errors.append("Field 'execution_id' must be a non-empty string.")

        if not response.agent_id or not isinstance(response.agent_id, str):
            errors.append("Field 'agent_id' must be a non-empty string.")

        # 2. Traceability validation against expected IDs (TDD §30.9)
        if expected_agent_id and response.agent_id != expected_agent_id:
            errors.append(
                f"Agent ID mismatch: expected '{expected_agent_id}', "
                f"got '{response.agent_id}'."
            )

        if expected_execution_id and response.execution_id != expected_execution_id:
            errors.append(
                f"Execution ID mismatch: expected '{expected_execution_id}', "
                f"got '{response.execution_id}'."
            )

        # 3. Execution status validation (TDD §26.4, §29.2)
        valid_statuses = {s.value for s in ExecutionStatus}
        status_value = (
            response.status.value
            if isinstance(response.status, ExecutionStatus)
            else response.status
        )

        if status_value not in valid_statuses:
            errors.append(
                f"Invalid execution status '{response.status}'. "
                f"Must be one of {sorted(valid_statuses)}."
            )

        # 4. Data types validation (TDD §29.2)
        if not isinstance(response.result, dict):
            errors.append("Field 'result' must be a dictionary.")

        if not isinstance(response.evidence, list):
            errors.append("Field 'evidence' must be a list.")

        if not isinstance(response.sources, list):
            errors.append("Field 'sources' must be a list.")

        if not isinstance(response.warnings, list):
            errors.append("Field 'warnings' must be a list.")

        if response.confidence is not None:
            if not isinstance(response.confidence, (int, float)):
                errors.append("Field 'confidence' must be a float, int, or None.")
            elif not (0.0 <= response.confidence <= 1.0):
                errors.append("Field 'confidence' must be between 0.0 and 1.0.")

        # 5. Status / error / result consistency (TDD §29.2, §29.6)
        if status_value == ExecutionStatus.FAILED.value:
            if not response.error:
                errors.append("Status is FAILED but 'error' description is missing.")
        elif status_value in (
            ExecutionStatus.COMPLETED.value,
            ExecutionStatus.PARTIAL.value,
        ):
            if response.error:
                warnings.append(
                    f"Response status is {status_value} but 'error' is populated: "
                    f"'{response.error}'."
                )

        # Propagate any warnings present on the response itself
        if isinstance(response.warnings, list):
            warnings.extend(response.warnings)

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
        )
