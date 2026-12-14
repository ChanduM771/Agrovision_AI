"""Semantic search over the curated disease-advice data using ChromaDB."""

import hashlib
import json
import os
import threading
from typing import Optional

from config import ADVICE_PATH, CHROMA_DB_PATH

_collection = None
_client = None
_index_lock = threading.Lock()
_INDEX_SCHEMA_VERSION = "2"
_SECTIONS = {
    "diagnosis": ("symptoms", "aliases"),
    "treatment": ("treatment_steps", "products", "organic_options"),
    "prevention": ("prevention",),
    "safety": ("safety",),
}


def _canonical_crop(crop: Optional[str]) -> str:
    normalized = (crop or "").strip().lower()
    return "corn" if normalized in {"corn", "maize"} else normalized


def _format_value(value: object) -> str:
    if isinstance(value, list):
        return "\n".join(
            "- " + (item if isinstance(item, str) else json.dumps(item, ensure_ascii=False))
            for item in value
        )
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _build_documents(advice_data: dict) -> tuple[list[str], list[str], list[dict]]:
    ids = []
    documents = []
    metadatas = []

    for disease_name, advice in advice_data.items():
        display_name = advice.get("display_name", disease_name.replace("_", " "))
        crop = _canonical_crop(advice.get("crop", disease_name.split("_", 1)[0]))
        for section, fields in _SECTIONS.items():
            lines = []
            for field in fields:
                value = advice.get(field)
                if value:
                    lines.append(f"{field.replace('_', ' ').title()}:\n{_format_value(value)}")
            if not lines:
                continue

            ids.append(f"{disease_name}:{section}")
            documents.append(
                f"Disease: {display_name}\nCrop: {crop}\n"
                f"Section: {section}\n" + "\n".join(lines)
            )
            metadatas.append(
                {
                    "disease": disease_name,
                    "display_name": str(display_name),
                    "crop": crop,
                    "section": section,
                    "section_data": json.dumps(
                        {
                            field: advice[field]
                            for field in fields
                            if advice.get(field)
                        },
                        ensure_ascii=False,
                    ),
                    "severity": str(advice.get("severity", "Medium")),
                }
            )

    return ids, documents, metadatas


def _get_collection():
    global _client, _collection
    if _collection is None:
        import chromadb

        _client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
        _collection = _client.get_or_create_collection(
            name="disease_advice",
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def _ensure_index(collection) -> None:
    with open(ADVICE_PATH, encoding="utf-8") as advice_file:
        source_text = advice_file.read()
    versioned_source = f"{_INDEX_SCHEMA_VERSION}\0{source_text}"
    source_version = hashlib.sha256(versioned_source.encode("utf-8")).hexdigest()
    version_path = os.path.join(CHROMA_DB_PATH, ".disease_advice_source")
    if os.path.isfile(version_path):
        with open(version_path, encoding="utf-8") as version_file:
            if version_file.read().strip() == source_version:
                return

    advice_data = json.loads(source_text)
    ids, documents, metadatas = _build_documents(advice_data)
    if not ids:
        raise ValueError("No disease advice entries are available to index.")

    current = collection.get(include=["metadatas"])
    stale_ids = sorted(set(current["ids"]) - set(ids))
    if stale_ids:
        collection.delete(ids=stale_ids)
    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)

    with open(version_path, "w", encoding="utf-8") as version_file:
        version_file.write(source_version)


def _resolve_disease_key(disease: Optional[str]) -> Optional[str]:
    if not disease:
        return None

    normalized = (
        disease.lower()
        .replace("_", "")
        .replace("(", "")
        .replace(")", "")
        .replace(" ", "")
    )
    with open(ADVICE_PATH, encoding="utf-8") as advice_file:
        advice_data = json.load(advice_file)
    for disease_name, advice in advice_data.items():
        candidates = (disease_name, advice.get("display_name", ""))
        for candidate in candidates:
            candidate_normalized = (
                candidate.lower()
                .replace("_", "")
                .replace("(", "")
                .replace(")", "")
                .replace(" ", "")
            )
            if candidate_normalized == normalized:
                return disease_name
    return None


def search_knowledge(
    query: str,
    crop: Optional[str] = None,
    disease: Optional[str] = None,
    limit: int = 5,
) -> list[dict]:
    """Return semantically similar advice sections; lower distance is closer."""
    query = query.strip()
    if not query:
        raise ValueError("Search query cannot be empty.")
    if not 1 <= limit <= 10:
        raise ValueError("Search limit must be between 1 and 10.")

    with _index_lock:
        collection = _get_collection()
        _ensure_index(collection)

    filters = []
    canonical_crop = _canonical_crop(crop) if crop else ""
    disease_key = _resolve_disease_key(disease) if disease else None
    if disease and not disease_key:
        return []
    if canonical_crop:
        filters.append({"crop": canonical_crop})
    if disease_key:
        filters.append({"disease": disease_key})
    where = (
        {"$and": filters}
        if len(filters) > 1
        else filters[0] if filters else None
    )

    result = collection.query(
        query_texts=[query],
        n_results=min(limit, collection.count()),
        where=where,
        include=["documents", "metadatas", "distances"],
    )
    matches = []
    for document, metadata, distance in zip(
        result["documents"][0],
        result["metadatas"][0],
        result["distances"][0],
    ):
        matches.append(
            {
                "disease": metadata["disease"],
                "display_name": metadata["display_name"],
                "crop": metadata["crop"],
                "section": metadata["section"],
                "text": document,
                "data": json.loads(metadata["section_data"]),
                "severity": metadata["severity"],
                "distance": float(distance),
            }
        )
    return matches


def retrieve_disease_advice(
    disease: str, crop: Optional[str] = None
) -> Optional[dict]:
    """Reconstruct structured advice from ChromaDB sections for one diagnosis."""
    query = (
        f"{disease.replace('_', ' ')} symptoms treatment products "
        "prevention and safety precautions"
    )
    matches = search_knowledge(query, crop=crop, disease=disease, limit=10)
    if not matches:
        return None

    sections = {match["section"]: match["data"] for match in matches}
    diagnosis = sections.get("diagnosis", {})
    treatment = sections.get("treatment", {})
    prevention = sections.get("prevention", {})
    safety = sections.get("safety", {})
    return {
        "symptoms": diagnosis.get("symptoms", ["Symptoms data not available"]),
        "treatment_steps": treatment.get(
            "treatment_steps",
            [{"step": 1, "text": "Consult local agricultural officer"}],
        ),
        "products": treatment.get(
            "products",
            [{"name": "Consult agrovet", "type": "N/A", "availability": "Local agrovet"}],
        ),
        "organic_options": treatment.get("organic_options", []),
        "severity": matches[0]["severity"],
        "prevention": prevention.get("prevention", ["Practice good field hygiene"]),
        "safety": safety.get("safety", []),
        "knowledge_sources": [
            {
                "disease": match["disease"],
                "section": match["section"],
                "distance": match["distance"],
            }
            for match in matches
        ],
    }
