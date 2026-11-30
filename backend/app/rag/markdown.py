import re
from dataclasses import dataclass

# Box-drawing / arrow glyphs used by the ASCII architecture diagrams in
# the docs. A fenced block containing them is a picture, not prose, and
# only adds noise to both retrieval and the displayed passage.
_DIAGRAM_CHARS = re.compile(r"[─│┌┐└┘├┤┬┴┼▼▲►◄]")
_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_TABLE_SEPARATOR = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")
_HORIZONTAL_RULE = re.compile(r"^(-{3,}|\*{3,}|_{3,})$")
_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
# Pictographic emoji and variation selectors (e.g. 🚀, 📌, 🛠️, 🚧).
_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF"
    "\U00002B00-\U00002BFF️‍]"
)
_EMPHASIS = re.compile(r"(\*\*|__|\*|`)")
_BULLET = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+")


@dataclass
class Section:
    heading: str  # "Parent > Child" heading path, "" before any heading
    text: str  # cleaned text, one logical line per row


def clean_inline(text: str) -> str:
    text = _LINK.sub(r"\1", text)
    text = _EMOJI.sub("", text)
    text = _EMPHASIS.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def _clean_line(line: str) -> str:
    stripped = line.strip()
    if not stripped or _HORIZONTAL_RULE.match(stripped):
        return ""
    if stripped.startswith(">"):
        stripped = stripped.lstrip("> ").strip()
    if stripped.startswith("|"):
        if _TABLE_SEPARATOR.match(stripped):
            return ""
        cells = [clean_inline(cell) for cell in stripped.strip("|").split("|")]
        return " — ".join(cell for cell in cells if cell)
    return clean_inline(_BULLET.sub("", stripped))


def split_sections(text: str) -> list[Section]:
    """Splits markdown into sections by heading and cleans each one.

    Plain text with no markdown comes back as a single section whose
    text is unchanged apart from whitespace normalisation, so callers
    can treat every document the same way.
    """
    sections: list[Section] = []
    heading_stack: list[tuple[int, str]] = []
    # One entry per logical line: a paragraph (hard-wrapped source
    # lines joined back together), a list item, a table row, or a
    # line of a code block.
    lines: list[str] = []
    # Whether the next plain source line continues the last entry.
    can_continue = False
    in_fence = False
    fence_lines: list[str] = []

    def flush() -> None:
        body = "\n".join(line for line in lines if line)
        if body:
            heading = " > ".join(title for _, title in heading_stack)
            sections.append(Section(heading=heading, text=body))
        lines.clear()

    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.startswith("```"):
            if in_fence:
                block = "\n".join(fence_lines)
                if not _DIAGRAM_CHARS.search(block):
                    lines.extend(line.strip() for line in fence_lines)
                fence_lines = []
            in_fence = not in_fence
            can_continue = False
            continue
        if in_fence:
            fence_lines.append(raw)
            continue

        match = _HEADING.match(stripped)
        if match:
            flush()
            level = len(match.group(1))
            title = clean_inline(match.group(2))
            heading_stack[:] = [h for h in heading_stack if h[0] < level]
            if title:
                heading_stack.append((level, title))
            can_continue = False
            continue

        cleaned = _clean_line(raw)
        if not cleaned:
            can_continue = False
            continue

        starts_new = stripped.startswith("|") or bool(_BULLET.match(raw))
        if can_continue and not starts_new and lines:
            lines[-1] = f"{lines[-1]} {cleaned}"
        else:
            lines.append(cleaned)
        can_continue = not stripped.startswith("|")

    flush()
    return sections
