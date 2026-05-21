"""Wrap WeasyPrint so the rest of the app can stay clean."""
from io import BytesIO
from weasyprint import HTML, CSS
from pathlib import Path

STATIC = Path(__file__).parent / "static"


def render_pdf(html_string: str) -> bytes:
    """Render an HTML string to PDF bytes."""
    css_files = [CSS(filename=str(STATIC / "pdf.css"))]
    buf = BytesIO()
    HTML(string=html_string, base_url=str(Path(__file__).parent)).write_pdf(
        target=buf, stylesheets=css_files
    )
    return buf.getvalue()
