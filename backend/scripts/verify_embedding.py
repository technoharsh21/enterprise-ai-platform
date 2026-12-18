
import sys
from pathlib import Path

# Add the project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.services.embedding import (
    generate_embedding,
    generate_embeddings
)


text = "How can I reset my password?"

embedding = generate_embedding(text)

print("Single embedding dimensions:", len(embedding))
print("First 5 values:", embedding[:5])

texts = [
    "How can I reset my password?",
    "I forgot my login credentials.",
    "What is machine learning?"
]

embeddings = generate_embeddings(texts)

print("Batch count:", len(embeddings))
print(
    "Batch dimensions:",
    [len(item) for item in embeddings]
)
