"""
AgroVision AI - Disease Advice Module
Retrieves disease advice from ChromaDB and returns structured guidance.
"""

import json

from ai.knowledge import retrieve_disease_advice
from config import ADVICE_PATH

# Cache for advice data
_advice_cache = None


def _load_advice() -> dict:
    """Load and cache disease advice data."""
    global _advice_cache
    if _advice_cache is None:
        try:
            with open(ADVICE_PATH, encoding="utf-8", mode="r") as f:
                _advice_cache = json.load(f)
        except FileNotFoundError:
            print("[AI] Warning: disease_advice.json not found.")
            _advice_cache = {}
    return _advice_cache


def get_advice(disease_name: str, gemini_meta: dict = None) -> dict:
    """
    Retrieve advice for a given disease from the ChromaDB knowledge index.

    Args:
        disease_name: The internal disease name (e.g., "Maize_Lethal_Necrosis")
        gemini_meta: Optional dict from gemini_vision result containing display,
                     severity, cause_type, brief_explanation for unknown diseases.

    Returns:
        Dict with retrieved symptoms, treatments, products, prevention, and safety.
    """
    meta = gemini_meta or {}
    advice = retrieve_disease_advice(disease_name, crop=meta.get("crop"))
    if advice:
        return advice

    # Disease not in database — build generic advice from Gemini metadata
    cause_type = meta.get("cause_type", "unknown")
    display = meta.get("display", disease_name.replace("_", " "))
    explanation = meta.get("brief_explanation", "")
    severity = meta.get("severity", "Medium")

    cause_advice = {
        "fungal": {
            "treatment_steps": [
                {"step": 1, "text": "Remove and destroy affected plant parts"},
                {
                    "step": 2,
                    "text": "Apply a broad-spectrum fungicide (e.g. Mancozeb or Copper-based)",
                },
                {"step": 3, "text": "Improve air circulation around plants"},
                {"step": 4, "text": "Avoid overhead watering"},
            ],
            "prevention": [
                "Use disease-resistant varieties",
                "Rotate crops each season",
                "Apply preventive fungicide sprays during wet weather",
            ],
            "products": [
                {
                    "name": "Mancozeb 80WP",
                    "type": "Fungicide",
                    "availability": "Local agrovet",
                },
                {
                    "name": "Copper Oxychloride",
                    "type": "Contact Fungicide",
                    "availability": "Local agrovet",
                },
            ],
        },
        "bacterial": {
            "treatment_steps": [
                {"step": 1, "text": "Remove and destroy infected plant material"},
                {"step": 2, "text": "Apply copper-based bactericide"},
                {"step": 3, "text": "Avoid working with plants when wet"},
                {"step": 4, "text": "Disinfect tools between plants"},
            ],
            "prevention": [
                "Use certified disease-free seeds",
                "Avoid overhead irrigation",
                "Practice crop rotation",
            ],
            "products": [
                {
                    "name": "Copper Oxychloride",
                    "type": "Bactericide",
                    "availability": "Local agrovet",
                },
                {
                    "name": "Kocide (Copper Hydroxide)",
                    "type": "Bactericide",
                    "availability": "Certified agrovet",
                },
            ],
        },
        "physiological": {
            "treatment_steps": [
                {
                    "step": 1,
                    "text": "Identify and correct the underlying stress factor (water, nutrients, temperature)",
                },
                {
                    "step": 2,
                    "text": "Ensure consistent irrigation — avoid wet/dry cycles",
                },
                {
                    "step": 3,
                    "text": "Apply foliar calcium spray if calcium deficiency is suspected",
                },
                {"step": 4, "text": "Mulch around plants to retain soil moisture"},
            ],
            "prevention": [
                "Maintain consistent watering schedule",
                "Test soil and correct nutrient deficiencies before planting",
                "Avoid excessive nitrogen fertilisation",
            ],
            "products": [
                {
                    "name": "Calcium Nitrate",
                    "type": "Foliar Feed",
                    "availability": "Agrovet",
                },
                {
                    "name": "Calmax",
                    "type": "Calcium Supplement",
                    "availability": "Local agrovet",
                },
            ],
        },
        "pest": {
            "treatment_steps": [
                {"step": 1, "text": "Scout field and identify pest species"},
                {"step": 2, "text": "Apply appropriate insecticide or pesticide"},
                {"step": 3, "text": "Remove heavily infested plant parts"},
                {"step": 4, "text": "Monitor regularly for re-infestation"},
            ],
            "prevention": [
                "Use integrated pest management (IPM)",
                "Introduce natural predators where possible",
                "Use pheromone traps for monitoring",
            ],
            "products": [
                {
                    "name": "Consult agrovet for pest ID",
                    "type": "Insecticide",
                    "availability": "Local agrovet",
                }
            ],
        },
    }

    defaults = cause_advice.get(
        cause_type,
        {
            "treatment_steps": [
                {
                    "step": 1,
                    "text": "Consult your local agricultural extension officer for diagnosis confirmation",
                }
            ],
            "prevention": ["Practice good field hygiene", "Monitor crops regularly"],
            "products": [
                {
                    "name": "Consult agrovet",
                    "type": "N/A",
                    "availability": "Local agrovet",
                }
            ],
        },
    )

    symptoms = (
        [explanation]
        if explanation
        else [f"{display} detected — specific symptom data not yet in database"]
    )
    symptoms.append("Consult a local agronomist to confirm diagnosis")

    return {
        "symptoms": symptoms,
        "treatment_steps": defaults["treatment_steps"],
        "products": defaults["products"],
        "severity": severity,
        "prevention": defaults["prevention"],
        "safety": [],
        "knowledge_sources": [],
    }


def get_all_advice() -> dict:
    """Return all advice data."""
    return _load_advice()
