"""Turn HTML from job APIs into plain text"""

import html
import re


def strip_html(text: str) -> str:
    text = text.replace("</li>", "\n")
    text = text.replace("</p>", "\n")
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)

    return text.strip()


