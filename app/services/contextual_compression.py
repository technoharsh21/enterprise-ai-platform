
import logging
import re

from app.services.embedding import (
    generate_query_embedding,
    generate_embeddings,
)


logger = logging.getLogger(__name__)

DEFAULT_SIMILARITY_THRESHOLD = 0.35
DEFAULT_MAX_SENTENCES_PER_CHUNK = 5
DEFAULT_CONTEXT_WINDOW = 1


def split_into_sentences(text: str) -> list[str]:
    """Split document content into individual sentences."""

    if not text or not text.strip():
        return []

    sentences = re.split(
        r"(?<=[.!?])\s+|\n+",
        text.strip(),
    )

    return [
        sentence.strip()
        for sentence in sentences
        if sentence.strip()
    ]


def cosine_similarity(
    embedding_a: list[float],
    embedding_b: list[float],
) -> float:
    """Calculate cosine similarity for normalized embeddings."""

    if len(embedding_a) != len(embedding_b):
        raise ValueError("Embedding dimensions must match")

    return sum(
        a * b
        for a, b in zip(embedding_a, embedding_b)
    )


def compress_documents(
    question: str,
    documents: list[dict],
    similarity_threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
    max_sentences_per_chunk: int = DEFAULT_MAX_SENTENCES_PER_CHUNK,
    context_window: int = DEFAULT_CONTEXT_WINDOW,
) -> list[dict]:
    """
    Compress retrieved documents by selecting relevant sentences
    and preserving neighboring sentences for additional context.

    Original document metadata is preserved.
    Only the content field is replaced with selected sentences.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty")

    if not 0 <= similarity_threshold <= 1:
        raise ValueError(
            "Similarity threshold must be between 0 and 1"
        )

    if max_sentences_per_chunk <= 0:
        raise ValueError(
            "Maximum sentences per chunk must be greater than zero"
        )

    if context_window < 0:
        raise ValueError(
            "Context window cannot be negative"
        )

    if not documents:
        return []

    query_embedding = generate_query_embedding(question.strip())

    # Store sentences separately while preserving their source chunk.
    sentence_records = []

    for document_index, document in enumerate(documents):
        sentences = split_into_sentences(
            document.get("content", "")
        )

        for sentence_index, sentence in enumerate(sentences):
            sentence_records.append({
                "document_index": document_index,
                "sentence_index": sentence_index,
                "sentence": sentence,
            })

    if not sentence_records:
        return []

    # Generate all sentence embeddings in one batch.
    sentence_embeddings = generate_embeddings([
        record["sentence"]
        for record in sentence_records
    ])

    # Validate that every sentence has a corresponding embedding.
    if len(sentence_embeddings) != len(sentence_records):
        raise ValueError(
            "Sentence embedding count does not match sentence count"
        )

    # Calculate similarity for every sentence.
    grouped_sentences = {
        index: []
        for index in range(len(documents))
    }

    for record, embedding in zip(
        sentence_records,
        sentence_embeddings,
    ):
        score = cosine_similarity(
            query_embedding,
            embedding,
        )

        grouped_sentences[
            record["document_index"]
        ].append({
            "sentence_index": record["sentence_index"],
            "sentence": record["sentence"],
            "score": score,
        })

    compressed_documents = []

    for document_index, document in enumerate(documents):
        sentence_scores = grouped_sentences[document_index]

        # Keep sentences above the similarity threshold.
        relevant_sentences = [
            item
            for item in sentence_scores
            if item["score"] >= similarity_threshold
        ]

        # Select the most relevant sentences.
        selected_sentences = sorted(
            relevant_sentences,
            key=lambda item: item["score"],
            reverse=True,
        )[:max_sentences_per_chunk]

        # Restore original sentence order.
        selected_sentences.sort(
            key=lambda item: item["sentence_index"]
        )

        # If no relevant sentences are found, preserve the original chunk.
        if not selected_sentences:
            logger.debug(
                "No relevant sentences found; preserving original chunk | "
                "document_index=%s",
                document_index,
            )

            compressed_documents.append(document.copy())
            continue

        # Preserve neighboring sentences for additional context.
        selected_indexes = set()

        for item in selected_sentences:
            sentence_index = item["sentence_index"]

            start_index = max(
                0,
                sentence_index - context_window,
            )

            end_index = min(
                len(sentence_scores),
                sentence_index + context_window + 1,
            )

            selected_indexes.update(
                range(start_index, end_index)
            )

        # Map sentence indexes to their original text.
        sentence_lookup = {
            item["sentence_index"]: item["sentence"]
            for item in sentence_scores
        }

        # Restore all selected and neighboring sentences in order.
        preserved_sentences = [
            sentence_lookup[index]
            for index in sorted(selected_indexes)
        ]

        # Copy original metadata and replace only the content.
        compressed_document = document.copy()

        compressed_document["content"] = " ".join(
            preserved_sentences
        )

        compressed_documents.append(compressed_document)

    logger.info(
        "Contextual compression completed | "
        "original_chunks=%s | compressed_chunks=%s",
        len(documents),
        len(compressed_documents),
    )

    return compressed_documents
