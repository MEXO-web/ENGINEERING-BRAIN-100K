"""محرك المعرفة والاستدلال على الأدلة (المرحلة الرابعة)."""
from .engine import KnowledgeEngine
from .store import KnowledgeStore, KnowledgeAccessError

__all__ = ["KnowledgeEngine", "KnowledgeStore", "KnowledgeAccessError"]
