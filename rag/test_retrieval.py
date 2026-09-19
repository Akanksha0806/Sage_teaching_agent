
from rag.ingestion import load_documents
from rag.retriever import Retriever


documents = load_documents("rag/documents")

retriever = Retriever()

retriever.add_documents(documents)

results = retriever.search(
    "What is the time complexity of binary search?"
)

print("Search Results:")

for document in results["documents"][0]:
    print(document)