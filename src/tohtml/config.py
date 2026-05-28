import os
from typing import Optional

# LLM model used by all agents — override via TOHTML_MODEL env var
OPENAI_MODEL: str = os.getenv("TOHTML_MODEL", "gpt-4o")

# Optional base URL — set TOHTML_BASE_URL to use a custom/compatible endpoint
# e.g. https://api.deepseek.com/v1  or  http://localhost:11434/v1 (Ollama)
OPENAI_BASE_URL: Optional[str] = os.getenv("TOHTML_BASE_URL") or None
