
try:
    from sentence_transformers import SentenceTransformer  # type: ignore
    _HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    SentenceTransformer = None  # type: ignore
    _HAS_SENTENCE_TRANSFORMERS = False


class EmbeddingModel:
    def __init__(self):
        if not _HAS_SENTENCE_TRANSFORMERS:
            raise ImportError(
                "sentence-transformers is not installed. "
                "Run: pip install sentence-transformers"
            )
        self.model = SentenceTransformer("all-MiniLM-L6-v2")

    def generate_embeddings(self, texts):
        embeddings = self.model.encode(texts)

        return embeddings.tolist()


if __name__ == "__main__":
    embedding_model = EmbeddingModel()

    texts = [
        "Binary search works on sorted arrays.",
        "Binary search has O(log n) time complexity."
    ]

    embeddings = embedding_model.generate_embeddings(texts)

    print("Number of embeddings:", len(embeddings))
    print("Embedding size:", len(embeddings[0]))