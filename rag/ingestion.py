
from pathlib import Path


def load_documents(folder_path):
    documents = []

    folder = Path(folder_path)

    for file in folder.glob("*.txt"):
        content = file.read_text(encoding="utf-8")

        documents.append({
            "content": content,
            "source": file.name
        })

    return documents


def split_into_chunks(text, chunk_size=300):
    chunks = []

    for i in range(0, len(text), chunk_size):
        chunk = text[i:i + chunk_size]
        chunks.append(chunk)

    return chunks


if __name__ == "__main__":
    documents = load_documents("rag/documents")

    for document in documents:
        chunks = split_into_chunks(document["content"])

        print("Source:", document["source"])
        print("Number of chunks:", len(chunks))

        for index, chunk in enumerate(chunks):
            print(f"\nChunk {index + 1}:")
            print(chunk)