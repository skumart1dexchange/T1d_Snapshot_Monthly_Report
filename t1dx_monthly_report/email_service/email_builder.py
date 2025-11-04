from jinja2 import Environment, FileSystemLoader, select_autoescape, TemplateNotFound
import os


class EmailBuilder:
    """Builds email body content using Jinja2 templates."""

    def __init__(self, template_dir=None):
        if template_dir is None:
            template_dir = os.path.join(os.path.dirname(__file__), "templates")

        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(["html", "xml"])
        )

    def render_template(self, template_name, context):
        """Render a Jinja2 template with the given context."""
        try:
            template = self.env.get_template(template_name)
            return template.render(**context)
        except TemplateNotFound:
            raise FileNotFoundError(f"Template '{template_name}' not found in template directory.")
        except Exception as e:
            raise RuntimeError(f"Error rendering template '{template_name}': {e}")

    def build_validation_error(self, context):
        """Build validation error email (HTML + plain text)."""
        html_body = self.render_template("validation_error.html", context)
        text_body = self.render_template("plain_text.txt", context)
        return html_body, text_body

    def build_success_report(self, context):
        """Build success email (HTML + plain text)."""
        html_body = self.render_template("success_report.html", context)
        text_body = self.render_template("plain_text.txt", context)
        return html_body, text_body

    def build_health_check(self, context):
        """Build system health check email (HTML + plain text)."""
        html_body = self.render_template("health_check.html", context)
        text_body = self.render_template("health_check.txt", context)
        return html_body, text_body
