"""Load one passage per level-two heading in the company support documents."""

import re
from pathlib import Path

from .models import Document

KNOWLEDGE_PATH = Path(__file__).resolve().parents[1] / "knowledge"
SECTION_HEADING = re.compile(r"^## (.+)$", re.MULTILINE)


def load_knowledge(path: Path = KNOWLEDGE_PATH) -> list[Document]:
    documents = []
    for file in sorted(path.glob("*.md")):
        sections = SECTION_HEADING.split(file.read_text(encoding="utf-8"))
        for title, body in zip(sections[1::2], sections[2::2], strict=True):
            title, passage = title.strip(), body.strip()
            if not title or not passage:
                raise ValueError(f"Empty knowledge section in {file.name}: {title!r}")
            slug = re.sub(r"[^a-z0-9]+", "-", title.casefold()).strip("-")
            documents.append(Document(f"{file.stem}/{slug}", f"{title}\n{passage}", title))

    if not documents:
        raise ValueError(f"No knowledge sections found in {path}")
    return documents
