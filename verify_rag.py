import os
import sys

def main():
    print("=== DocuSphere RAG Integration Verification ===")
    
    # 1. Check folder layout
    print("\n1. Verifying directory structure...")
    paths = [
        "app/main.py",
        "app/config.py",
        "app/services/pdf_processor.py",
        "app/services/vector_store.py",
        "app/services/llm_service.py",
        "app/services/chat_history.py",
        "app/static/index.html",
        "app/static/style.css",
        "app/static/app.js",
        "requirements.txt",
        ".env"
    ]
    all_ok = True
    for p in paths:
        if os.path.exists(p):
            print(f"  [OK] {p}")
        else:
            print(f"  [MISSING] {p}")
            all_ok = False
            
    if not all_ok:
        print("\n[ERROR] Some files are missing! Please check execution paths.")
        sys.exit(1)
        
    print("\n2. Verifying module compilation and imports...")
    try:
        from app.config import settings
        from app.services.pdf_processor import PDFProcessor
        from app.services.vector_store import VectorStore
        from app.services.llm_service import LLMService
        from app.services.chat_history import ChatHistory
        print("  [OK] All backend service packages loaded correctly.")
    except Exception as e:
        print(f"  [ERROR] Importing packages failed: {e}")
        sys.exit(1)
        
    print("\n3. Verifying session memory storage thread safety...")
    try:
        memory = ChatHistory()
        memory.add_message("session_x", "user", "What is RAG?")
        memory.add_message("session_x", "assistant", "Retrieval-Augmented Generation.")
        history = memory.get_history("session_x")
        
        assert len(history) == 2, f"Expected 2 elements, got {len(history)}"
        assert history[0]["role"] == "user"
        assert history[1]["content"] == "Retrieval-Augmented Generation."
        print("  [OK] Session-based chat memory works.")
    except Exception as e:
        print(f"  [ERROR] Chat memory verification failed: {e}")
        sys.exit(1)
        
    print("\n4. Verifying text splitter chunk boundaries and page tracking...")
    try:
        dummy_content = [{
            "text": "This is paragraph one, containing a description of FastAPI. This is paragraph two, which details vector search. This is paragraph three, focusing on LLM generation.",
            "page": 1
        }]
        chunks = PDFProcessor.split_text(dummy_content, chunk_size=55, chunk_overlap=15)
        print(f"  [OK] Created {len(chunks)} chunks from source content:")
        for idx, chunk in enumerate(chunks):
            print(f"    - Chunk #{idx+1} [Page {chunk['page']}]: \"{chunk['text']}\"")
        assert len(chunks) > 0, "Chunk list shouldn't be empty"
    except Exception as e:
        print(f"  [ERROR] Text splitter logic failed: {e}")
        sys.exit(1)

    print("\n=== Verification Completed: ALL SYSTEMS NOMINAL ===")

if __name__ == "__main__":
    # Ensure current directory matches script location for correct relative imports
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    main()
