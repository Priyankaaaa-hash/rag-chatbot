import threading
from typing import List, Dict

class ChatHistory:
    def __init__(self):
        self._histories: Dict[str, List[Dict[str, str]]] = {}
        self._lock = threading.Lock()

    def get_history(self, session_id: str) -> List[Dict[str, str]]:
        """
        Retrieves a copy of the message history for a given session.
        """
        with self._lock:
            if session_id not in self._histories:
                self._histories[session_id] = []
            return list(self._histories[session_id])

    def add_message(self, session_id: str, role: str, content: str):
        """
        Appends a new message ('user' or 'assistant') to the session's history.
        """
        with self._lock:
            if session_id not in self._histories:
                self._histories[session_id] = []
            self._histories[session_id].append({"role": role, "content": content})
            
            # Limit history to the last 20 messages to keep contexts reasonable
            if len(self._histories[session_id]) > 20:
                self._histories[session_id] = self._histories[session_id][-20:]

    def clear_history(self, session_id: str):
        """
        Wipes chat history for a session.
        """
        with self._lock:
            if session_id in self._histories:
                self._histories[session_id] = []
