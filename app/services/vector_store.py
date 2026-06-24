import uuid
from typing import List, Dict, Any
import chromadb
import google.generativeai as genai
from openai import OpenAI
from app.config import settings

class VectorStore:
    def __init__(self):
        persist_dir = settings.chromadb_persist_dir
        if persist_dir:
            self.client = chromadb.PersistentClient(path=persist_dir)
        else:
            self.client = chromadb.EphemeralClient()
            
        # Initialize collection
        self.collection = self.client.get_or_create_collection(
            name="rag_documents",
            metadata={"hnsw:space": "cosine"}
        )
        
        # Configure APIs
        if settings.llm_provider == "gemini":
            genai.configure(api_key=settings.gemini_api_key)
        elif settings.llm_provider == "openai":
            self.openai_client = OpenAI(api_key=settings.openai_api_key)

    def _get_embeddings(self, texts: List[str], is_query: bool = False) -> List[List[float]]:
        if not texts:
            return []
            
        if settings.llm_provider == "gemini":
            task_type = "retrieval_query" if is_query else "retrieval_document"
            model_name = settings.embedding_model
            if not model_name.startswith("models/"):
                model_name = f"models/{model_name}"
            
            try:
                result = genai.embed_content(
                    model=model_name,
                    content=texts,
                    task_type=task_type
                )
                embeddings = result.get("embedding", [])
                # Handle single vs batch result consistency
                if len(texts) == 1 and embeddings and not isinstance(embeddings[0], list):
                    return [embeddings]
                return embeddings
            except Exception as e:
                raise RuntimeError(f"Gemini embedding generation failed: {str(e)}")
            
        elif settings.llm_provider == "openai":
            try:
                response = self.openai_client.embeddings.create(
                    input=texts,
                    model=settings.embedding_model
                )
                return [data.embedding for data in response.data]
            except Exception as e:
                raise RuntimeError(f"OpenAI embedding generation failed: {str(e)}")
            
        else:
            raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")

    def add_documents(self, chunks: List[Dict[str, Any]], filename: str):
        """
        Embeds and stores text chunks along with metadata.
        """
        if not chunks:
            return
            
        texts = [c["text"] for c in chunks]
        embeddings = self._get_embeddings(texts, is_query=False)
        
        ids = [str(uuid.uuid4()) for _ in range(len(chunks))]
        metadatas = [{"filename": filename, "page": c["page"]} for c in chunks]
        
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )

    def search(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        """
        Searches ChromaDB for the closest matching text chunks.
        """
        query_embeddings = self._get_embeddings([query], is_query=True)
        if not query_embeddings:
            return []
            
        results = self.collection.query(
            query_embeddings=query_embeddings,
            n_results=top_k
        )
        
        formatted_results = []
        if results and results["documents"] and len(results["documents"]) > 0:
            documents = results["documents"][0]
            metadatas = results["metadatas"][0] if results["metadatas"] else []
            distances = results["distances"][0] if results["distances"] else []
            
            for i in range(len(documents)):
                formatted_results.append({
                    "text": documents[i],
                    "metadata": metadatas[i] if i < len(metadatas) else {},
                    "distance": distances[i] if i < len(distances) else 0.0
                })
        return formatted_results

    def list_documents(self) -> List[str]:
        """
        Returns a sorted list of unique filenames indexed in the database.
        """
        data = self.collection.get(include=["metadatas"])
        metadatas = data.get("metadatas", [])
        if not metadatas:
            return []
        
        filenames = {m.get("filename") for m in metadatas if m and "filename" in m}
        return sorted(list(filenames))

    def reset(self):
        """
        Deletes and recreates the collection, effectively wiping all data.
        """
        try:
            self.client.delete_collection("rag_documents")
        except Exception:
            pass  # Collection might not exist or already be deleted
            
        self.collection = self.client.get_or_create_collection(
            name="rag_documents",
            metadata={"hnsw:space": "cosine"}
        )
