import os
# from langchain_openai import OpenAIEmbeddings
# from langchain_community.vectorstores import PGVector
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter

PDF_PATH = "CompaniesAct2013.pdf"
COLLECTION_NAME = "CompaniesAct2013.pdf"
CONNECTION_STRING = os.environ["DATABASE_URL"]

loader = PyPDFLoader(PDF_PATH)
documents = loader.load()

print(f"Loaded {len(documents)} pages")

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=200,
    separators=["\n\n", "\n", ".", ";", " ", ""]
)

chunks = text_splitter.split_documents(documents)

for chunk in chunks:
    chunk.metadata.update({
        "document_type": "legal_policy",
        "source_file": PDF_PATH,
        "jurisdiction": "IN",
        "page": chunk.metadata.get("page")
    })

print(f"Created {len(chunks)} chunks")
with open("extracted_text_preview.txt", "w", encoding="utf-8") as f:
    for i, doc in enumerate(documents[:5]):
        f.write(f"\n\n--- PAGE {i+1} ---\n\n")
        f.write(doc.page_content)
