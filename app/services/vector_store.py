"""Vector store management for framework controls using FAISS."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from langchain.docstore.document import Document
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.vectorstores import FAISS

from app.core.config import settings

ControlDoc = Dict[str, str]


class FrameworkVectorStore:
    """Lazy loader around FAISS indices per compliance framework."""

    def __init__(self, data_path: Path | None = None) -> None:
        self.data_path = data_path or settings.data_dir / "framework_controls.json"
        self.embedding = SentenceTransformerEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        self.framework_controls = self._load_controls()
        self.vectorstores: Dict[str, FAISS] = self._build_indexes()

    def _load_controls(self) -> Dict[str, List[ControlDoc]]:
        if not self.data_path.exists():
            raise FileNotFoundError(f"Framework data not found: {self.data_path}")
        data = json.loads(self.data_path.read_text())
        return {name.upper(): controls for name, controls in data.items()}

    def _build_indexes(self) -> Dict[str, FAISS]:
        stores: Dict[str, FAISS] = {}
        for framework, controls in self.framework_controls.items():
            documents: List[Document] = []
            for control in controls:
                text = self._control_to_text(control)
                documents.append(
                    Document(
                        page_content=text,
                        metadata={
                            "control_id": control["control_id"],
                            "title": control["title"],
                            "description": control["description"],
                            "keywords": control.get("keywords", []),
                            "framework": framework,
                        },
                    )
                )
            stores[framework] = FAISS.from_documents(documents, self.embedding)
        return stores

    @staticmethod
    def _control_to_text(control: ControlDoc) -> str:
        return f"{control['control_id']}: {control['title']}. {control['description']}"

    def list_frameworks(self) -> List[str]:
        return list(self.framework_controls.keys())

    def get_controls(self, framework: str) -> List[ControlDoc]:
        key = framework.upper()
        if key not in self.framework_controls:
            raise ValueError(f"Unknown framework: {framework}")
        return self.framework_controls[key]

    def similarity_scores(
        self, framework: str, query: str, limit: int | None = None
    ) -> List[Tuple[ControlDoc, float]]:
        key = framework.upper()
        if key not in self.vectorstores:
            raise ValueError(f"Unknown framework: {framework}")
        store = self.vectorstores[key]
        k = limit or len(self.framework_controls[key])
        docs = store.similarity_search_with_relevance_scores(query, k=k)
        scores: List[Tuple[ControlDoc, float]] = []
        for doc, score in docs:
            metadata = doc.metadata
            control = {
                "control_id": metadata["control_id"],
                "title": metadata["title"],
                "description": metadata["description"],
                "keywords": metadata.get("keywords", []),
                "framework": metadata.get("framework", key),
            }
            scores.append((control, score))
        return scores

    def find_best_control(self, query: str) -> Optional[Tuple[ControlDoc, float]]:
        """Return the highest scoring control across all frameworks."""

        best: Optional[Tuple[ControlDoc, float]] = None
        for framework, store in self.vectorstores.items():
            docs = store.similarity_search_with_relevance_scores(query, k=1)
            if not docs:
                continue
            doc, score = docs[0]
            metadata = doc.metadata
            control = {
                "control_id": metadata["control_id"],
                "title": metadata["title"],
                "description": metadata["description"],
                "keywords": metadata.get("keywords", []),
                "framework": metadata.get("framework", framework),
            }
            if best is None or score > best[1]:
                best = (control, score)
        return best


@lru_cache(maxsize=1)
def get_vector_store() -> FrameworkVectorStore:
    """Return a cached vector store instance."""

    return FrameworkVectorStore()
