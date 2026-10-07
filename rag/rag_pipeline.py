
from rag.ingestion import load_documents
from rag.retriever import Retriever


class RAGPipeline:
    def __init__(self):
        self.retriever = Retriever()

    def index_documents(self, folder_path):
        documents = load_documents(folder_path)
        self.retriever.add_documents(documents)

    def retrieve_context(self, query, top_k=3):
        results = self.retriever.search(query, top_k)

        context = []

        for document, metadata in zip(
            results["documents"][0],
            results["metadatas"][0]
        ):
            context.append({
                "content": document,
                "source": metadata["source"]
            })

        return context


if __name__ == "__main__":
    rag = RAGPipeline()

    rag.index_documents("rag/documents")

    results = rag.retrieve_context(
        "What is the time complexity of binary search?"
    )

    for result in results:
        print("\nSource:", result["source"])
        print("Content:", result["content"])