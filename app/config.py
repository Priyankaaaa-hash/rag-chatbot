import os
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    llm_provider: str = Field(default="gemini", description="gemini or openai")
    gemini_api_key: str = Field(default="", description="Google Gemini API key")
    openai_api_key: str = Field(default="", description="OpenAI API key")
    
    chromadb_persist_dir: str = Field(default="./chroma_db", description="ChromaDB local storage directory")
    
    llm_model: str = Field(default="gemini-2.5-flash", description="Model name for generating responses")
    embedding_model: str = Field(default="gemini-embedding-2", description="Model name for embeddings")
    
    chunk_size: int = Field(default=1000, description="Size of chunked text")
    chunk_overlap: int = Field(default=200, description="Overlap of chunked text")
    top_k: int = Field(default=4, description="Number of context chunks to retrieve")
    
    # Check key presence based on provider
    @property
    def api_key(self) -> str:
        if self.llm_provider == "gemini":
            return self.gemini_api_key
        elif self.llm_provider == "openai":
            return self.openai_api_key
        return ""

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

# Instantiate settings
settings = Settings()
