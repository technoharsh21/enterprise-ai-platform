from app.db.session import SessionLocal
from app.models.document import Document
from app.models.document_chunk import DocumentChunk

OWNER_ID = 2
DOCUMENT_NAME = "employee-handbook-template.pdf"


def inspect_chunks():
    db = SessionLocal()

    try:
        document = (
            db.query(Document)
            .filter(
                Document.owner_id == OWNER_ID,
                Document.original_filename == DOCUMENT_NAME,
            )
            .first()
        )

        if document is None:
            print("Evaluation document not found.")
            return

        chunks = (
            db.query(DocumentChunk)
            .filter(DocumentChunk.document_id == document.id)
            .order_by(DocumentChunk.chunk_index)
            .all()
        )

        print(f"Document: {document.original_filename}")
        print(f"Total chunks: {len(chunks)}")

        for chunk in chunks:
            print("\n" + "=" * 80)
            print(f"CHUNK INDEX: {chunk.chunk_index}")
            print("=" * 80)
            print(chunk.content)

    finally:
        db.close()


if __name__ == "__main__":
    inspect_chunks()
