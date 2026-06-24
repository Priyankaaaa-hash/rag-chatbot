import json
from typing import List, Dict, Any, Generator

from app.services.llm_service import LLMService

# Single shared LLM service instance
_llm_service = LLMService()


def _prepare_prompt(task: str, topic: str, difficulty: str, extra: str = "") -> str:
    """Utility to compose a concise instruction prompt for the LLM.
    Args:
        task: The high‑level task name (e.g., "study", "flashcard").
        topic: The user supplied topic or query.
        difficulty: "beginner", "intermediate", or "expert".
        extra: Additional instructions (e.g., include quiz).
    Returns:
        A formatted string that can be used as the user query.
    """
    base = f"[TASK: {task.upper()}] Difficulty: {difficulty}. Topic: {topic}."
    if extra:
        base += f" {extra}"
    return base


def study_mode(
    query: str,
    context_chunks: List[Dict[str, Any]],
    chat_history: List[Dict[str, str]],
    difficulty: str = "beginner",
    include_quiz: bool = True,
) -> Generator[str, None, None]:
    """Teach the user step‑by‑step and optionally add a short MCQ quiz.
    The LLM receives a crafted prompt that includes the task identifier,
    difficulty, and a flag to generate a quiz.
    """
    extra = "Include a 2‑3 multiple‑choice quiz after the explanation." if include_quiz else ""
    task_prompt = _prepare_prompt("study", query, difficulty, extra)
    return _llm_service.generate_response(query, context_chunks, chat_history, system_prompt=task_prompt)


def generate_flashcards(
    query: str,
    context_chunks: List[Dict[str, Any]],
    chat_history: List[Dict[str, str]],
    difficulty: str = "beginner",
) -> Generator[str, None, None]:
    """Create a set of flashcard Q/A pairs for the requested topic."""
    task_prompt = _prepare_prompt("flashcard", query, difficulty)
    return _llm_service.generate_response(query, context_chunks, chat_history, system_prompt=task_prompt)


def generate_mind_map(
    query: str,
    context_chunks: List[Dict[str, Any]],
    chat_history: List[Dict[str, str]],
    difficulty: str = "beginner",
) -> Generator[str, None, None]:
    """Return a hierarchical tree-style mind-map for the topic using ├── / └── notation."""
    task_prompt = (
        "[TASK: MINDMAP] "
        f"Difficulty: {difficulty}. "
        f"Create a structured mind map tree for the topic: \"{query}\". "
        "Use ONLY the information from the provided context documents. "
        "Format the output EXACTLY as a tree using ASCII tree notation (├──, └──, │) with indentation levels. "
        "The root node should be the topic name. "
        "Level 1 branches should be the main concepts/sections. "
        "Level 2 sub-branches should be key details under each concept. "
        "Do NOT produce a plain bullet list or summary. "
        "The output must look like a real mind map tree. "
        "Example format:\n"
        "📌 [Topic Name]\n"
        "├── 🔷 Main Concept 1\n"
        "│   ├── Sub-point A\n"
        "│   └── Sub-point B\n"
        "├── 🔷 Main Concept 2\n"
        "│   ├── Sub-point A\n"
        "│   └── Sub-point B\n"
        "└── 🔷 Main Concept 3\n"
        "    └── Sub-point A\n"
    )
    return _llm_service.generate_response(query, context_chunks, chat_history, system_prompt=task_prompt)


def compare_topics(
    query: str,
    context_chunks: List[Dict[str, Any]],
    chat_history: List[Dict[str, str]],
    difficulty: str = "beginner",
) -> Generator[str, None, None]:
    """Compare two topics side‑by‑side. Expected query format: "compare X and Y".
    The LLM will produce a markdown table with columns for each topic.
    """
    task_prompt = _prepare_prompt("compare", query, difficulty)
    return _llm_service.generate_response(query, context_chunks, chat_history, system_prompt=task_prompt)
