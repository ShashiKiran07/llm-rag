import os
from docx import Document
from pypdf import PdfReader
import chromadb
import ollama

# Persistent Chroma
client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_or_create_collection("docs")

def load_docx(file_path):
    doc = Document(file_path)
    return "\n".join([p.text.strip() for p in doc.paragraphs if p.text.strip()])

def load_pdf(file_path):
    reader = PdfReader(file_path)
    return "\n".join([p.extract_text().strip() for p in reader.pages if p.extract_text()])

def chunk_text(text, chunk_size=500, overlap=50):
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunks.append(" ".join(words[start:end]))
        start += chunk_size - overlap
    return chunks

def embed_text(text):
    return ollama.embeddings(model="nomic-embed-text", prompt=text)["embedding"]

def add_document(file_path):
    if file_path.endswith(".docx"):
        text = load_docx(file_path)
    elif file_path.endswith(".pdf"):
        text = load_pdf(file_path)
    else:
        raise ValueError("Unsupported file type")
    
    chunks = chunk_text(text)
    for i, chunk in enumerate(chunks):
        collection.add(
            documents=[chunk],
            ids=[f"{os.path.basename(file_path)}_{i}"],
            embeddings=[embed_text(chunk)]
        )
    print(f"✅ {len(chunks)} chunks added from {file_path}")
