import logging
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.document_converter import DocumentConverter

from app.core.config import MAX_DOCUMENT_SIZE
from app.models.document import Document


logger = logging.getLogger(__name__)

# Reuse the converter across requests.
# Docling initializes its processing pipelines lazily.
_converter = DocumentConverter(
    allowed_formats=[
        InputFormat.PDF,
        InputFormat.DOCX,
    ]
)


class DocumentExtractionError(Exception):
    """Raised when document content extraction fails."""


def extract_document_content(document: Document) -> str:
    """
    Extract text and structure from an uploaded PDF or DOCX.

    Returns:
        Extracted document content in Markdown format.
    """

    file_path = Path(document.storage_path)

    if not file_path.exists() or not file_path.is_file():
        raise DocumentExtractionError(
            "Document file could not be found."
        )

    if file_path.stat().st_size > MAX_DOCUMENT_SIZE:
        raise DocumentExtractionError(
            "Document exceeds the maximum allowed size."
        )

    extension = file_path.suffix.lower()

    if extension not in {".pdf", ".docx"}:
        raise DocumentExtractionError(
            "Only PDF and DOCX documents can be processed."
        )

    try:
        result = _converter.convert(
            file_path,
            max_file_size=MAX_DOCUMENT_SIZE,
        )

        status = result.status.name

        if status not in {"SUCCESS", "PARTIAL_SUCCESS"}:
            error_messages = [
                error.error_message
                for error in result.errors
            ]

            logger.error(
                "Docling conversion failed for document %s: %s",
                document.id,
                error_messages,
            )

            raise DocumentExtractionError(
                "Could not extract content from the document."
            )

        extracted_content = (
            result.document.export_to_markdown()
        ).strip()

        if not extracted_content:
            raise DocumentExtractionError(
                "No readable content was found in the document."
            )

        logger.info(
            "Successfully extracted document %s (%s characters)",
            document.id,
            len(extracted_content),
        )

        return extracted_content

    except DocumentExtractionError:
        raise

    except Exception as exc:
        logger.exception(
            "Unexpected extraction error for document %s",
            document.id,
        )

        raise DocumentExtractionError(
            "An unexpected error occurred during document extraction."
        ) from exc