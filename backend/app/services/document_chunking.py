
import re

import tiktoken
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk


DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 150
ENCODING_NAME = "cl100k_base"

HEADING_PATTERN = re.compile(r"^#{1,6}\s+(.+?)\s*$")
PART_PATTERN = re.compile(r"^Part\s+\d+\.", re.IGNORECASE)


def _get_encoding():
    return tiktoken.get_encoding(ENCODING_NAME)


def _split_long_paragraph(
    paragraph: str,
    encoding,
    max_tokens: int
) -> list[list[int]]:
    """Split oversized paragraphs into sentence-level token groups."""

    sentences = re.split(
        r"(?<=[.!?])\s+",
        paragraph.strip()
    )

    groups = []

    for sentence in sentences:
        sentence = sentence.strip()

        if not sentence:
            continue

        tokens = encoding.encode(sentence)

        if len(tokens) <= max_tokens:
            groups.append(tokens)
            continue

        for start in range(0, len(tokens), max_tokens):
            groups.append(tokens[start:start + max_tokens])

    return groups


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP
) -> list[str]:
    """Split text into overlapping token-limited chunks."""

    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero")

    if chunk_overlap < 0:
        raise ValueError("Chunk overlap cannot be negative")

    if chunk_overlap >= chunk_size:
        raise ValueError(
            "Chunk overlap must be smaller than chunk size"
        )

    encoding = _get_encoding()
    separator_tokens = encoding.encode("\n\n")

    max_unit_tokens = (
        chunk_size - chunk_overlap - len(separator_tokens)
    )

    if max_unit_tokens <= 0:
        raise ValueError("Invalid chunk size and overlap configuration")

    paragraphs = re.split(r"\n\s*\n", text.strip())

    units: list[list[int]] = []

    for paragraph in paragraphs:
        paragraph = paragraph.strip()

        if not paragraph:
            continue

        paragraph_tokens = encoding.encode(paragraph)

        if len(paragraph_tokens) <= max_unit_tokens:
            units.append(paragraph_tokens)
        else:
            units.extend(
                _split_long_paragraph(
                    paragraph=paragraph,
                    encoding=encoding,
                    max_tokens=max_unit_tokens
                )
            )

    chunks: list[str] = []
    current_tokens: list[int] = []

    for unit_tokens in units:
        if not current_tokens:
            current_tokens = unit_tokens.copy()
            continue

        candidate = (
            current_tokens
            + separator_tokens
            + unit_tokens
        )

        if len(candidate) <= chunk_size:
            current_tokens = candidate
            continue

        chunk = encoding.decode(current_tokens).strip()

        if chunk:
            chunks.append(chunk)

        overlap_tokens = (
            current_tokens[-chunk_overlap:]
            if chunk_overlap > 0
            else []
        )

        current_tokens = (
            overlap_tokens
            + separator_tokens
            + unit_tokens
        )

    if current_tokens:
        final_chunk = encoding.decode(current_tokens).strip()

        if final_chunk:
            chunks.append(final_chunk)

    return chunks


def _is_major_section_heading(
    heading: str,
    has_seen_part: bool
) -> bool:
    """Identify policy boundaries and standalone sections."""

    normalized = heading.strip().lower()

    if PART_PATTERN.match(heading):
        return False

    if not has_seen_part:
        return True

    if "policy" in normalized:
        return True

    if normalized in {
        "code of conduct",
        "acknowledgement of receipt",
    }:
        return True

    return False

def _extract_sections(text: str) -> list[dict[str, str]]:
    """
    Extract logical sections from Markdown.

    Before the first Part heading, each heading starts a separate
    introductory section.

    After a Part heading, policy headings start new sections.
    Other headings are treated as subsections of the current policy.
    """

    sections: list[dict[str, str]] = []

    current_part: str | None = None
    current_title: str | None = None
    current_body: list[str] = []

    def save_current_section():
        if current_title is None:
            return

        # The contents table lists policy names but contains no policy details.
        if current_title.strip().lower() == "contents":
            return

        body = "\n".join(current_body).strip()

        sections.append({
            "part": current_part or "",
            "title": current_title,
            "body": body
        })
    for line in text.splitlines():
        match = HEADING_PATTERN.match(line.strip())

        if not match:
            current_body.append(line)
            continue

        heading = match.group(1).strip()

        if PART_PATTERN.match(heading):
            save_current_section()

            current_title = None
            current_body = []
            current_part = heading

            continue

        is_major = _is_major_section_heading(
            heading=heading,
            has_seen_part=current_part is not None
        )

        if is_major:
            save_current_section()

            current_title = heading
            current_body = []
        else:
            # Preserve subsection headings inside their parent section.
            current_body.append(line)

    save_current_section()

    # Support documents that do not contain Markdown headings.
    if not sections and text.strip():
        sections.append({
            "part": "",
            "title": "Document content",
            "body": text.strip()
        })

    return sections


def _chunk_section(
    section: dict[str, str],
    encoding,
    chunk_size: int,
    chunk_overlap: int
) -> list[str]:
    """Chunk one logical section while repeating its heading context."""

    part = section["part"]
    title = section["title"]
    body = section["body"]

    if part:
        prefix = f"## {part}\n## {title}"
    else:
        prefix = f"## {title}"

    prefix_tokens = len(encoding.encode(prefix))
    separator_tokens = len(encoding.encode("\n\n"))

    body_budget = (
        chunk_size - prefix_tokens - separator_tokens
    )

    if body_budget <= 0:
        raise ValueError(
            f"Section heading is too large for chunk size: {title}"
        )

    if not body:
        return [prefix]

    effective_overlap = min(
        chunk_overlap,
        body_budget - 1
    )

    body_chunks = chunk_text(
        text=body,
        chunk_size=body_budget,
        chunk_overlap=effective_overlap
    )

    if not body_chunks:
        return [prefix]

    return [
        f"{prefix}\n\n{chunk}"
        for chunk in body_chunks
    ]


def chunk_markdown_by_section(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP
) -> list[str]:
    """
    Split Markdown into structure-aware, overlapping chunks.

    Policy boundaries are preserved, and parent headings are
    repeated in every chunk for retrieval context.
    """

    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero")

    if chunk_overlap < 0:
        raise ValueError("Chunk overlap cannot be negative")

    if chunk_overlap >= chunk_size:
        raise ValueError(
            "Chunk overlap must be smaller than chunk size"
        )

    encoding = _get_encoding()

    sections = _extract_sections(text)

    chunks: list[str] = []

    for section in sections:
        chunks.extend(
            _chunk_section(
                section=section,
                encoding=encoding,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap
            )
        )

    return chunks


def chunk_document(
    db: Session,
    document: Document,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP
) -> list[DocumentChunk]:
    """
    Generate and persist structure-aware document chunks.

    Existing chunks are replaced within the same transaction.
    """

    if document.status != "processed":
        raise ValueError(
            "Document must be processed before chunking"
        )

    if not document.extracted_text:
        raise ValueError(
            "Document has no extracted text"
        )

    generated_chunks = chunk_markdown_by_section(
        text=document.extracted_text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    if not generated_chunks:
        raise ValueError(
            "No chunks could be generated from the document"
        )

    try:
        db.execute(
            delete(DocumentChunk).where(
                DocumentChunk.document_id == document.id
            )
        )

        chunk_records = [
            DocumentChunk(
                document_id=document.id,
                chunk_index=index,
                content=content
            )
            for index, content in enumerate(generated_chunks)
        ]

        db.add_all(chunk_records)
        db.commit()

        for chunk in chunk_records:
            db.refresh(chunk)

        return chunk_records

    except Exception:
        db.rollback()
        raise
