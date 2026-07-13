"""
template_service.py
====================

Business logic for working with prompt templates.

A template is simply prompt content containing placeholders in the
form ``{variable_name}``. This service extracts those placeholders
and renders a template by substituting supplied values.
"""

from __future__ import annotations

from utils.decorators import log_execution
from utils.exceptions import TemplateVariableError
from utils.logger import get_logger
from utils.validators import Validator

logger = get_logger(__name__)


class TemplateService:
    """
    Service responsible for extracting and rendering prompt template
    variables.
    """

    @log_execution
    def extract_variables(self, template: str) -> list[str]:
        """
        Extract unique variable names from a template, in order of
        first appearance.
        """
        variables = Validator.extract_template_variables(template)
        seen: list[str] = []
        for variable in variables:
            if variable not in seen:
                seen.append(variable)
        return seen

    @log_execution
    def is_template(self, content: str) -> bool:
        """
        Determine whether the given content contains at least one
        template variable.
        """
        return bool(self.extract_variables(content))

    @log_execution
    def render(self, template: str, values: dict[str, str]) -> str:
        """
        Render a template by substituting variables with supplied
        values.

        Args:
            template:
                Template content containing ``{variable}``
                placeholders.
            values:
                Mapping of variable name to replacement value.

        Returns:
            Rendered content.

        Raises:
            TemplateVariableError:
                If the template references a variable that is not
                present in `values`.
        """
        required = self.extract_variables(template)
        missing = [name for name in required if name not in values]
        if missing:
            raise TemplateVariableError(
                f"Missing values for variable(s): {', '.join(missing)}"
            )
        rendered = template
        for name in required:
            rendered = rendered.replace(f"{{{name}}}", str(values[name]))
        return rendered

    @log_execution
    def preview(self, template: str, values: dict[str, str]) -> str:
        """
        Render a template, substituting only the variables that have
        values supplied and leaving the rest untouched. Useful for
        live previews while the user is still filling in values.
        """
        rendered = template
        for name, value in values.items():
            rendered = rendered.replace(f"{{{name}}}", str(value))
        return rendered

    @log_execution
    def validate_values(self, template: str, values: dict[str, str]) -> list[str]:
        """
        Return the list of required variable names that are still
        missing from `values`.
        """
        required = self.extract_variables(template)
        return [name for name in required if name not in values]