"""The agent. It chooses tests and explains them; the engine decides the verdict."""
import os

# The library otherwise prints a banner and checks online for updates.
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
os.environ.setdefault("PYDANTIC_AI_NO_VERSION_CHECK", "1")
