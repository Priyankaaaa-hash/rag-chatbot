import google.generativeai as genai
from openai import OpenAI
from app.config import settings
from typing import List, Dict, Any, Generator

class LLMService:
    def __init__(self):
        if settings.llm_provider == "gemini":
            genai.configure(api_key=settings.gemini_api_key)
        elif settings.llm_provider == "openai":
            self.openai_client = OpenAI(api_key=settings.openai_api_key)
            
    def generate_response(
        self, 
        query: str, 
        context_chunks: List[Dict[str, Any]], 
        chat_history: List[Dict[str, str]],
        detail_mode: bool = False,
        system_prompt: str | None = None
    ) -> Generator[str, None, None]:
        """
        Assembles context and chat history, then streams the answer from the chosen LLM.
        """
        # Formulate context block
        if context_chunks:
            context_text = "\n\n".join([
                f"--- Source: {chunk['metadata'].get('filename', 'Unknown')} (Page {chunk['metadata'].get('page', 'Unknown')}) ---\n{chunk['text']}"
                for chunk in context_chunks
            ])
        else:
            context_text = "No document context available. The database is empty."
        
        # Base system prompt
        if system_prompt is None:
            base_prompt = (
                "You are a helpful, professional, and precise RAG chatbot. "
                "You answer questions using only the provided context blocks. "
                "If the context does not contain the answer, say: 'I cannot find the answer in the uploaded documents.' "
                "Do not try to make up information. Use Markdown formatting for your responses. "
                "For each claim, mention the source filename and page numbers if available in the context."
            )
            # Adjust tone based on detail_mode and difficulty (if any embedded in query)
            if detail_mode:
                system_prompt = base_prompt + " Provide a thorough, step‑by‑step explanation with citations for each point."
            else:
                system_prompt = base_prompt
        # else: use provided system_prompt directly
        
        # User query wrapped with context
        user_prompt = f"Retrieved Context:\n{context_text}\n\nUser Question: {query}"
        
        if settings.llm_provider == "gemini":
            # Instantiate Gemini model with custom system instruction
            model = genai.GenerativeModel(
                model_name=settings.llm_model,
                system_instruction=system_prompt
            )
            
            # Map roles: FastAPI chat_history uses 'user' & 'assistant'
            # Gemini chat uses 'user' & 'model'
            gemini_history = []
            for turn in chat_history:
                role = "user" if turn["role"] == "user" else "model"
                gemini_history.append({"role": role, "parts": [turn["content"]]})
                
            # Append current query
            gemini_history.append({"role": "user", "parts": [user_prompt]})
            
            try:
                response = model.generate_content(gemini_history, stream=True)
                for chunk in response:
                    try:
                        text = chunk.text
                        if text:
                            yield text
                    except (ValueError, AttributeError):
                        # Handle potential safety block exceptions
                        continue
            except Exception as e:
                yield f"\n[Gemini Error: {str(e)}]"
                    
        elif settings.llm_provider == "openai":
            # Map messages for OpenAI format
            openai_messages = [{"role": "system", "content": system_prompt}]
            for turn in chat_history:
                openai_messages.append({"role": turn["role"], "content": turn["content"]})
            openai_messages.append({"role": "user", "content": user_prompt})
            
            try:
                response = self.openai_client.chat.completions.create(
                    model=settings.llm_model,
                    messages=openai_messages,
                    stream=True
                )
                for chunk in response:
                    if chunk.choices and chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
            except Exception as e:
                yield f"\n[OpenAI Error: {str(e)}]"
        else:
            raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")
