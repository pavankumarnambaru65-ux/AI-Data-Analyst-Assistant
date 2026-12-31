
import re

from html.parser import HTMLParser


MAX_EMAIL_TEXT_LENGTH = 30000


class EmailHTMLParser(HTMLParser):
    """
    Extract readable text from HTML emails.
    """

    def __init__(self):

        super().__init__(convert_charrefs=True)

        self.text_parts = []

        self.ignored_tags = []

        self.block_tags = {
            "p", "div", "br", "li",
            "h1", "h2", "h3", "h4",
            "tr", "section", "blockquote"
        }

    def handle_starttag(self, tag, attrs):

        if tag in {"script", "style", "head"}:

            self.ignored_tags.append(tag)

            return

        if self.ignored_tags:
            return

        if tag in self.block_tags:

            self.text_parts.append("\n")

        elif tag in {"td", "th"}:

            self.text_parts.append(" ")

    def handle_endtag(self, tag):

        if self.ignored_tags:

            if tag == self.ignored_tags[-1]:

                self.ignored_tags.pop()

            return

        if tag in self.block_tags:

            self.text_parts.append("\n")

    def handle_data(self, data):

        if not self.ignored_tags:

            self.text_parts.append(data)

    def get_text(self):

        return "".join(self.text_parts)


def convert_html_to_text(html_content):
    """
    Convert HTML email into readable text.
    """

    if not isinstance(html_content, str):

        raise ValueError("Invalid HTML content.")

    parser = EmailHTMLParser()

    parser.feed(html_content)

    parser.close()

    return parser.get_text()


def normalize_email_text(text):
    """
    Remove unnecessary whitespace and
    normalize email text.
    """

    if not isinstance(text, str):

        raise ValueError("Email text must be a string.")

    text = text.replace("\r\n", "\n")

    text = text.replace("\r", "\n")

    text = text.replace("\u00a0", " ")

    text = re.sub(r"[ \t]+", " ", text)

    text = re.sub(r" *\n *", "\n", text)

    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def get_clean_email_text(email):
    """
    Extract and clean readable email content.
    """

    if not isinstance(email, dict):

        raise ValueError("Invalid email object.")

    body = email.get("body", {})

    plain_text = body.get("plain_text", "")

    html_text = body.get("html_text", "")

    # Prefer plain text when available

    if plain_text.strip():

        text = plain_text

        source = "plain_text"

    elif html_text.strip():

        text = convert_html_to_text(html_text)

        source = "html_text"

    else:

        text = email.get("snippet", "")

        source = "snippet"

    cleaned_text = normalize_email_text(text)

    original_length = len(cleaned_text)

    truncated = (
        original_length > MAX_EMAIL_TEXT_LENGTH
    )

    cleaned_text = cleaned_text[
        :MAX_EMAIL_TEXT_LENGTH
    ]

    return {
        "status": "success",
        "tool": "gmail_text_processor",
        "message_id": email.get("message_id"),
        "subject": email.get("subject", ""),
        "sender": email.get("sender", ""),
        "source": source,
        "cleaned_text": cleaned_text,
        "character_count": len(cleaned_text),
        "word_count": len(cleaned_text.split()),
        "original_character_count": original_length,
        "truncated": truncated,
        "has_readable_content": bool(cleaned_text),
        "content_is_untrusted": True
    }
