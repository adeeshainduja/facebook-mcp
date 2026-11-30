"""Deterministic bilingual promotional copy generation."""
from __future__ import annotations


def generate_content(product: str, offer: str, call_to_action: str = "Contact us today", language: str = "both") -> dict:
    product, offer, call_to_action = (v.strip() for v in (product, offer, call_to_action))
    if not product or not offer:
        raise ValueError("product and offer are required")
    english = f"Make every moment special with {product}. {offer}. {call_to_action}! #MaliCreation #SriLanka"
    sinhala = f"{product} සමඟ ඔබේ සෑම මොහොතක්ම විශේෂ කරගන්න. {offer}. අදම අප අමතන්න! #MaliCreation #SriLanka"
    language = language.lower()
    if language not in {"english", "sinhala", "both"}:
        raise ValueError("language must be english, sinhala, or both")
    return {"language": language, "english": english if language in {"english", "both"} else None,
            "sinhala": sinhala if language in {"sinhala", "both"} else None,
            "combined": f"{english}\n\n{sinhala}" if language == "both" else (english if language == "english" else sinhala)}
