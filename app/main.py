import os
import shutil
import json
from typing import List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.services.pdf_processor import PDFProcessor
from app.services.vector_store import VectorStore
from app.services.llm_service import LLMService
from app.services.chat_history import ChatHistory

# Validate API keys before server startup
if settings.llm_provider == "gemini" and not settings.gemini_api_key:
    print("\n[WARNING] GEMINI_API_KEY is not set in environment variables!\n")
elif settings.llm_provider == "openai" and not settings.openai_api_key:
    print("\n[WARNING] OPENAI_API_KEY is not set in environment variables!\n")

app = FastAPI(
    title="RAG Chatbot API",
    description="Backend for PDF Retrieval-Augmented Generation Chatbot"
)

# Enable CORS for local development flexibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize singleton services
vector_store = VectorStore()
llm_service = LLMService()
chat_history = ChatHistory()

# Setup temporary upload directory
TEMP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "temp_uploads")
os.makedirs(TEMP_DIR, exist_ok=True)

@app.post("/api/upload")
async def upload_documents(files: List[UploadFile] = File(...)):
    """
    Accepts one or more PDF files, extracts content, chunks it,
    and inserts it into ChromaDB vector store.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
        
    uploaded_files = []
    errors = []
    
    for file in files:
        if not file.filename.lower().endswith('.pdf'):
            errors.append(f"{file.filename} is not a PDF file")
            continue
            
        temp_path = os.path.join(TEMP_DIR, file.filename)
        try:
            # Write stream to a temporary local file
            with open(temp_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            # Extract and chunk
            pages_content = PDFProcessor.extract_text_from_pdf(temp_path)
            if not pages_content:
                errors.append(f"{file.filename} contains no extractable text")
                continue
                
            chunks = PDFProcessor.split_text(
                pages_content, 
                chunk_size=settings.chunk_size, 
                chunk_overlap=settings.chunk_overlap
            )
            
            # Index text chunks in ChromaDB
            vector_store.add_documents(chunks, filename=file.filename)
            uploaded_files.append(file.filename)
            
        except Exception as e:
            errors.append(f"Failed to process {file.filename}: {str(e)}")
        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)
                
    if errors and not uploaded_files:
        raise HTTPException(status_code=500, detail="; ".join(errors))
        
    return {
        "message": f"Successfully indexed {len(uploaded_files)} PDF(s).",
        "files": uploaded_files,
        "errors": errors
    }

@app.get("/api/documents")
async def get_documents():
    """
    Returns lists of all indexed filenames.
    """
    try:
        docs = vector_store.list_documents()
        return {"documents": docs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat")
async def chat_endpoint(
    message: str = Form(...),
    session_id: str = Form("default"),
    detail: bool = Form(False),
    mode: str = Form("standard"),
    difficulty: str = Form("beginner"),
    quiz: bool = Form(True)
):
    """
    Streams conversational RAG outputs utilizing SSE.
    """
    if not message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
        
    try:
        # Retrieve context from database
        context_chunks = vector_store.search(message, top_k=settings.top_k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Similarity search failed: {str(e)}")
        
    # Get conversational memory logs
    history = chat_history.get_history(session_id)
    
    # Store user query in memory history
    chat_history.add_message(session_id, "user", message)
    
    # Route based on mode
    from app.services import advanced_features
    if mode == "study":
        chunks = advanced_features.study_mode(message, context_chunks, history, difficulty, include_quiz=quiz)
    elif mode == "flashcard":
        chunks = advanced_features.generate_flashcards(message, context_chunks, history, difficulty)
    elif mode == "mindmap":
        chunks = advanced_features.generate_mind_map(message, context_chunks, history, difficulty)
    elif mode == "compare":
        chunks = advanced_features.compare_topics(message, context_chunks, history, difficulty)
    else:
        # Standard or detailed mode
        chunks = llm_service.generate_response(message, context_chunks, history, detail_mode=detail)
    
    def response_generator():
        full_response = ""
        # Stream the selected chunks
        for chunk in chunks:
            full_response += chunk
            yield f"data: {json.dumps({'content': chunk})}\n\n"
        # Write LLM outcome to memory logs
        chat_history.add_message(session_id, "assistant", full_response)
        yield "data: [DONE]\n\n"
        
    return StreamingResponse(response_generator(), media_type="text/event-stream")

@app.post("/api/reset")
async def reset_endpoint(session_id: str = Form("default")):
    """
    Resets the database collection and clears session memory.
    """
    try:
        vector_store.reset()
        chat_history.clear_history(session_id)
        return {"message": "Successfully cleared vector database and conversation logs"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Mount static asset directory
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(STATIC_DIR, exist_ok=True)

@app.get("/")
async def read_index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
