from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any
from uuid import UUID

from app.platform.knowledge.domain import DocumentChunk
from app.platform.knowledge.exceptions import VectorStoreError
from app.platform.knowledge.retrieval import RetrievalResult


class VectorStore(ABC):
    """Platform-level abstraction for a local vector store.

    Keeps vector-store-specific logic (e.g. ChromaDB) behind this boundary
    so that callers interact only through the abstract contract.
    """

    @abstractmethod
    def add_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        """Index a batch of document chunks with their pre-computed embeddings."""
        ...

    @abstractmethod
    def query(
        self,
        query_embedding: list[float],
        workspace_id: UUID | str,
        top_k: int = 5,
    ) -> list[RetrievalResult]:
        """Perform semantic similarity search within a single workspace."""
        ...

    @abstractmethod
    def delete_document(self, document_id: UUID | str, workspace_id: UUID | str) -> int:
        """Remove all indexed chunks belonging to a document from a workspace."""
        ...

    @abstractmethod
    def delete_chunk(self, chunk_id: UUID | str, workspace_id: UUID | str) -> bool:
        """Remove a single indexed chunk by chunk_id from a workspace."""
        ...

    @abstractmethod
    def count(self, workspace_id: UUID | str) -> int:
        """Return the number of indexed vectors for a workspace."""
        ...

    @abstractmethod
    def delete_workspace(self, workspace_id: UUID | str) -> bool:
        """Remove all indexed chunks / collection for a workspace."""
        ...


class ChromaVectorStore(VectorStore):
    """ChromaDB implementation of VectorStore.

    Uses one ChromaDB collection per workspace to enforce workspace isolation.
    The collection name is derived deterministically from the workspace_id,
    so it is stable across restarts.
    """

    _COLLECTION_PREFIX = "ws_"

    def __init__(self, persist_directory: str | Path) -> None:
        self._persist_directory = str(persist_directory)
        self._client: Any | None = None

    def _get_client(self) -> Any:
        if self._client is None:
            try:
                import chromadb

                self._client = chromadb.PersistentClient(path=self._persist_directory)
            except Exception as exc:
                raise VectorStoreError(
                    f"Failed to initialise ChromaDB client at '{self._persist_directory}': {exc}"
                ) from exc
        return self._client

    def _collection_name(self, workspace_id: UUID | str) -> str:
        """Derive a stable ChromaDB collection name from workspace_id.

        ChromaDB collection names must match [a-zA-Z0-9_-]{3,63}.
        We use a prefix + hex-encoded workspace id to satisfy this constraint.
        """
        safe = str(workspace_id).replace("-", "")
        # Ensure max 63 chars: prefix (3) + up to 60 chars of uuid hex
        return f"{self._COLLECTION_PREFIX}{safe[:60]}"

    def _get_collection(self, workspace_id: UUID | str) -> Any:
        client = self._get_client()
        name = self._collection_name(workspace_id)
        try:
            return client.get_or_create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"},
            )
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to get/create ChromaDB collection '{name}': {exc}"
            ) from exc

    def add_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        """Index document chunks with pre-computed embeddings, grouped by workspace."""
        if not chunks:
            return
        if len(chunks) != len(embeddings):
            raise VectorStoreError(
                f"chunks and embeddings length mismatch: {len(chunks)} vs {len(embeddings)}"
            )

        # Group by workspace_id so we only touch each collection once
        workspace_groups: dict[
            str, tuple[list[str], list[list[float]], list[str], list[dict[str, Any]]]
        ] = {}
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            ws_key = str(chunk.workspace_id) if chunk.workspace_id else "__global__"
            if ws_key not in workspace_groups:
                workspace_groups[ws_key] = ([], [], [], [])
            vector_id = str(chunk.chunk_id)
            meta: dict[str, Any] = {
                "chunk_id": str(chunk.chunk_id),
                "document_id": str(chunk.document_id),
                "workspace_id": ws_key,
                "chunk_index": chunk.chunk_index,
                "page_number": (
                    chunk.page_number if chunk.page_number is not None else -1
                ),
                "start_char": chunk.start_char,
                "end_char": chunk.end_char,
                "word_count": chunk.word_count,
                **{k: str(v) for k, v in chunk.metadata.items()},
            }
            ids, vecs, docs, metas = workspace_groups[ws_key]
            ids.append(vector_id)
            vecs.append(embedding)
            docs.append(chunk.text)
            metas.append(meta)

        for ws_key, (ids, vecs, docs, metas) in workspace_groups.items():
            try:
                collection = self._get_collection(ws_key)
                collection.upsert(
                    ids=ids, embeddings=vecs, documents=docs, metadatas=metas
                )
            except VectorStoreError:
                raise
            except Exception as exc:
                raise VectorStoreError(
                    f"Failed to upsert chunks into workspace '{ws_key}': {exc}"
                ) from exc

    def query(
        self,
        query_embedding: list[float],
        workspace_id: UUID | str,
        top_k: int = 5,
    ) -> list[RetrievalResult]:
        """Perform cosine-similarity search within a single workspace collection."""
        if not query_embedding:
            return []

        ws_key = str(workspace_id)
        try:
            collection = self._get_collection(ws_key)
            n_results = max(1, top_k)
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                include=["documents", "metadatas", "distances"],
            )
        except VectorStoreError:
            raise
        except Exception as exc:
            raise VectorStoreError(
                f"ChromaDB query failed for workspace '{ws_key}': {exc}"
            ) from exc

        retrieval_results: list[RetrievalResult] = []
        ids_list = results.get("ids", [[]])[0]
        docs_list = results.get("documents", [[]])[0]
        metas_list = results.get("metadatas", [[]])[0]
        dists_list = results.get("distances", [[]])[0]

        for vector_id, doc, meta, dist in zip(
            ids_list, docs_list, metas_list, dists_list, strict=False
        ):
            retrieval_results.append(
                RetrievalResult(
                    chunk_id=meta.get("chunk_id", vector_id),
                    document_id=meta.get("document_id", ""),
                    workspace_id=meta.get("workspace_id", ws_key),
                    content=doc or "",
                    metadata=meta,
                    distance=float(dist) if dist is not None else None,
                    vector_id=vector_id,
                )
            )
        return retrieval_results

    def delete_document(self, document_id: UUID | str, workspace_id: UUID | str) -> int:
        """Remove all chunks belonging to document_id from the workspace collection."""
        ws_key = str(workspace_id)
        doc_id_str = str(document_id)
        try:
            collection = self._get_collection(ws_key)
            existing = collection.get(where={"document_id": doc_id_str}, include=[])
            ids_to_delete = existing.get("ids", [])
            if ids_to_delete:
                collection.delete(ids=ids_to_delete)
            return len(ids_to_delete)
        except VectorStoreError:
            raise
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to delete document '{doc_id_str}' from workspace '{ws_key}': {exc}"
            ) from exc

    def delete_chunk(self, chunk_id: UUID | str, workspace_id: UUID | str) -> bool:
        """Remove a single chunk by chunk_id (used as vector ID) from the workspace."""
        ws_key = str(workspace_id)
        chunk_id_str = str(chunk_id)
        try:
            collection = self._get_collection(ws_key)
            collection.delete(ids=[chunk_id_str])
            return True
        except VectorStoreError:
            raise
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to delete chunk '{chunk_id_str}' from workspace '{ws_key}': {exc}"
            ) from exc

    def count(self, workspace_id: UUID | str) -> int:
        """Return the total number of indexed vectors for a workspace."""
        ws_key = str(workspace_id)
        try:
            collection = self._get_collection(ws_key)
            return collection.count()
        except VectorStoreError:
            raise
        except Exception as exc:
            raise VectorStoreError(
                f"Failed to count vectors in workspace '{ws_key}': {exc}"
            ) from exc

    def delete_workspace(self, workspace_id: UUID | str) -> bool:
        """Remove all indexed chunks / collection for a workspace."""
        ws_key = str(workspace_id)
        name = self._collection_name(ws_key)
        client = self._get_client()
        try:
            client.delete_collection(name=name)
            return True
        except VectorStoreError:
            raise
        except Exception as exc:
            err_msg = str(exc).lower()
            if "does not exist" in err_msg or "not found" in err_msg:
                return False
            raise VectorStoreError(
                f"Failed to delete vector collection for workspace '{ws_key}': {exc}"
            ) from exc


class KnowledgeIndexer:
    """Indexing and retrieval service connecting DocumentChunks, EmbeddingEngine, and VectorStore.

    Responsibility: accept chunks/queries, generate embeddings, and delegate to the
    VectorStore for persistence and semantic retrieval.
    """

    def __init__(
        self,
        vector_store: VectorStore,
        embedding_engine: Any | None = None,
    ) -> None:
        self.vector_store = vector_store
        self.embedding_engine = embedding_engine

    async def index_chunks(
        self,
        chunks: list[DocumentChunk],
        embedding_engine: Any | None = None,
    ) -> int:
        """Embed and index a list of DocumentChunks.

        Returns the count of successfully indexed chunks.
        """
        if not chunks:
            return 0

        engine = embedding_engine or self.embedding_engine
        if engine is None:
            raise ValueError(
                "Embedding engine must be provided to index_chunks or KnowledgeIndexer"
            )

        texts = [c.text for c in chunks]
        embeddings = await engine.embed_batch(texts)

        self.vector_store.add_chunks(chunks, embeddings)
        return len(chunks)

    async def query(
        self,
        query_text: str,
        workspace_id: UUID | str,
        embedding_engine: Any | None = None,
        top_k: int = 5,
    ) -> list[RetrievalResult]:
        """Embed a query string and perform semantic retrieval from the vector store."""
        if not query_text or not query_text.strip():
            return []

        engine = embedding_engine or self.embedding_engine
        if engine is None:
            raise ValueError(
                "Embedding engine must be provided to query or KnowledgeIndexer"
            )

        query_embedding = await engine.embed(query_text)
        if not query_embedding:
            return []
        return self.vector_store.query(
            query_embedding=query_embedding,
            workspace_id=workspace_id,
            top_k=top_k,
        )

    def remove_document(
        self, document_id: UUID | str, workspace_id: UUID | str
    ) -> int:
        """Remove all indexed chunks for a document from the vector store."""
        return self.vector_store.delete_document(document_id, workspace_id)

    def remove_workspace(self, workspace_id: UUID | str) -> bool:
        """Remove the entire vector collection for a workspace."""
        return self.vector_store.delete_workspace(workspace_id)

    def remove_document(self, document_id: UUID | str, workspace_id: UUID | str) -> int:
        """Remove all indexed chunks for a document from the workspace."""
        return self.vector_store.delete_document(document_id, workspace_id)

    def remove_chunk(self, chunk_id: UUID | str, workspace_id: UUID | str) -> bool:
        """Remove a single indexed chunk from the workspace."""
        return self.vector_store.delete_chunk(chunk_id, workspace_id)

    def remove_workspace(self, workspace_id: UUID | str) -> bool:
        """Remove all indexed chunks / collection for a workspace."""
        return self.vector_store.delete_workspace(workspace_id)

    def count(self, workspace_id: UUID | str) -> int:
        """Return the number of indexed vectors for a workspace."""
        return self.vector_store.count(workspace_id)
