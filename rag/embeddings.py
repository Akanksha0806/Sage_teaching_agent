
from sentence_transformers import SentenceTransformer


class EmbeddingModel:
    def __init__(self):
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