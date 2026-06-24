import re
from typing import List, Dict, Any
from pypdf import PdfReader

class PDFProcessor:
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> List[Dict[str, Any]]:
        """
        Extracts text from PDF page by page.
        Returns a list of dicts: [{"text": str, "page": int}]
        """
        pages_content = []
        try:
            reader = PdfReader(file_path)
            for idx, page in enumerate(reader.pages):
                text = page.extract_text()
                if text:
                    # Clean up double spaces, strange characters, etc.
                    text = re.sub(r'[ \t]+', ' ', text)
                    text = re.sub(r'\n+', '\n', text).strip()
                    if text:
                        pages_content.append({
                            "text": text,
                            "page": idx + 1
                        })
        except Exception as e:
            raise RuntimeError(f"Failed to read PDF file: {str(e)}")
        return pages_content

    @staticmethod
    def split_text(pages_content: List[Dict[str, Any]], chunk_size: int = 1000, chunk_overlap: int = 200) -> List[Dict[str, Any]]:
        """
        Splits page text into overlapping chunks, maintaining page references.
        """
        chunks = []
        for page_data in pages_content:
            text = page_data["text"]
            page_num = page_data["page"]
            
            start = 0
            text_len = len(text)
            
            # If page text is smaller than chunk size, save it as is
            if text_len <= chunk_size:
                chunks.append({
                    "text": text,
                    "page": page_num
                })
                continue

            while start < text_len:
                end = min(start + chunk_size, text_len)
                
                # If we're not at the end, attempt to split cleanly at sentence or space
                if end < text_len:
                    # Search back for natural splitting points within the overlap region
                    search_start = max(start, end - chunk_overlap)
                    found_split = False
                    
                    # Try splitting on sentence boundaries, then paragraph boundary, then space
                    for separator in [". ", "\n", " "]:
                        pos = text.rfind(separator, search_start, end)
                        if pos != -1:
                            end = pos + len(separator)
                            found_split = True
                            break
                
                chunk_text = text[start:end].strip()
                if chunk_text:
                    chunks.append({
                        "text": chunk_text,
                        "page": page_num
                    })
                
                # If we reached the end of the text, we are done with this page
                if end >= text_len:
                    break

                # Advance starting window
                start = end - chunk_overlap
                
                # Safety guard against infinite loops if chunk_overlap >= chunk_size
                if start >= end:
                    start = end + 1
        return chunks
