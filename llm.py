import json
import numpy as np
from typing import List, Dict
import faiss
from sentence_transformers import SentenceTransformer
import requests

class ComplianceRAG:
    def __init__(self, json_file: str, ollama_model: str = "llama2"):
        self.data = self._load_json(json_file)
        self.documents = []
        self.ollama_model = ollama_model
        self.ollama_url = "http://localhost:11434/api/generate"
        
        # Use lightweight embedding model
        print("Loading embedding model...")
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        
        print("Indexing documents...")
        self._index_documents()
    
    def _load_json(self, file_path: str) -> List[Dict]:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _format_document(self, item: Dict) -> str:
        actions = item.get('Specific Actions Required', [])
        deps = item.get('Dependencies', [])
        
        return f"""Activity: {item.get('Compliance Activity', '')}
Frequency: {item.get('Frequency', '')}
Applicable: {item.get('Applicable To', '')}
Actions: {'; '.join(actions) if isinstance(actions, list) else actions}
Section: {item.get('Section Reference', '')}
Penalty: {item.get('Penalty for Non-Compliance', '')}""".strip()
    
    def _index_documents(self):
        self.documents = [self._format_document(item) for item in self.data]
        
        # Create embeddings
        embeddings = self.embedder.encode(self.documents, show_progress_bar=True)
        embeddings = np.array(embeddings).astype('float32')
        
        # Build FAISS index
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dimension)  # Inner product (cosine similarity)
        
        # Normalize for cosine similarity
        faiss.normalize_L2(embeddings)
        self.index.add(embeddings)
        print(f"Indexed {len(self.documents)} documents")
    
    def retrieve(self, query: str, top_k: int = 3) -> List[str]:
        # Encode and normalize query
        query_embedding = self.embedder.encode([query])
        query_embedding = np.array(query_embedding).astype('float32')
        faiss.normalize_L2(query_embedding)
        
        # Search
        scores, indices = self.index.search(query_embedding, top_k)
        return [self.documents[i] for i in indices[0]]
    
    def generate_answer(self, query: str, context: str) -> str:
        prompt = f"""Context:
{context}

Question: {query}

Answer based only on the context above:"""
        
        payload = {
            "model": self.ollama_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_predict": 256
            }
        }
        
        try:
            response = requests.post(self.ollama_url, json=payload, timeout=120)
            return response.json()['response']
        except Exception as e:
            return f"Error: {str(e)}"
    
    def query(self, question: str, top_k: int = 3) -> Dict:
        print(f"\nProcessing: {question}")
        
        # Retrieve
        print("Retrieving relevant docs...")
        retrieved_docs = self.retrieve(question, top_k)
        context = "\n\n".join(retrieved_docs)
        
        # Generate
        print("Generating answer...")
        answer = self.generate_answer(question, context)
        
        # Extract sources
        sources = []
        for doc in retrieved_docs:
            for item in self.data:
                if item['Compliance Activity'] in doc:
                    sources.append(item['Compliance Activity'])
                    break
        
        return {
            "question": question,
            "answer": answer,
            "sources": sources
        }

# Usage
if __name__ == "__main__":
    rag = ComplianceRAG("output.json", ollama_model="llama2")
    
    questions = [
        "What is the penalty under Section 88?"
        
    ]
    
    for q in questions:
        result = rag.query(q)
        print(f"\nQ: {result['question']}")
        print(f"A: {result['answer']}")
        print(f"Sources: {', '.join(result['sources'])}\n")
        print("-" * 80)