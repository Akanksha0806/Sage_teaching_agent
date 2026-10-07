
import chromadb
from sentence_transformers import SentenceTransformer


class Retriever:
    def __init__(self):
        self.client = chromadb.PersistentClient(
            path="rag/chroma_db"
        )

        self.collection = self.client.get_or_create_collection(
            name="educational_content"
        )

        self.model = SentenceTransformer("all-MiniLM-L6-v2")

    def add_documents(self, documents):
        for index, document in enumerate(documents):
            embedding = self.model.encode(
                document["content"]
            ).tolist()

            self.collection.upsert(
                ids=[str(index)],
                documents=[document["content"]],
                embeddings=[embedding],
                metadatas=[{
                    "source": document["source"]
                }]
            )

    def search(self, query, top_k=3):
        query_embedding = self.model.encode(
            query
        ).tolist()

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )

        return results