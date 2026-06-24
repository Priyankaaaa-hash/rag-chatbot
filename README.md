# DocuSphere: RAG-based PDF Chatbot

A premium, modern Retrieval-Augmented Generation (RAG) chatbot using **FastAPI**, **ChromaDB**, and **Google Gemini** (or OpenAI) to index and search your local PDF documents.

## Project Structure

```
rag-chatbot/
├── app/
│   ├── main.py             # FastAPI router, endpoints & CORS
│   ├── config.py           # Configuration management (Pydantic Settings)
│   ├── services/
│   │   ├── pdf_processor.py # PDF text extraction and recursive chunking
│   │   ├── vector_store.py  # ChromaDB embeddings & similarity queries
│   │   ├── llm_service.py   # Gemini & OpenAI streaming response generator
│   │   └── chat_history.py  # Thread-safe session chat history memory
│   └── static/              # Glassmorphic frontend web assets
│       ├── index.html
│       ├── style.css
│       └── app.js
├── requirements.txt         # Dependencies
├── .env                     # Your active configuration
└── verify_rag.py            # Diagnostic tool
```

## Running the Chatbot

### 1. Ensure Dependencies are Installed
Dependencies have already been installed, but if you need to run this on another machine, run:
```bash
pip install -r requirements.txt
```

### 2. Set Up Your API Key
Open the `.env` file in the root directory and ensure your Google Gemini API key is pasted:
```ini
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_actual_key_here
```

### 3. Run the Development Server
Execute the following command in your terminal inside the `rag-chatbot` directory:
```bash
python -m uvicorn app.main:app --reload
```

This will launch the uvicorn server.
* Open your browser and navigate to: **`http://127.0.0.1:8000`**

## Using the Interface
1. **Upload PDFs**: Drag and drop one or more PDF files into the upload area on the left sidebar. They will be read, split into overlapping chunks, embedded, and indexed into the ChromaDB vector database.
2. **Chat**: Enter questions related to the document contents in the chat bar. The system retrieves relevant chunks of text from ChromaDB and passes them to Gemini to stream an accurate answer.
3. **Reset**: Click the **Reset Database** button to clear all indexed files and start fresh.
