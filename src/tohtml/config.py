import os

# LLM model used by all agents — override via TOHTML_MODEL env var
OPENAI_MODEL: str = os.getenv("TOHTML_MODEL", "gpt-4o")
