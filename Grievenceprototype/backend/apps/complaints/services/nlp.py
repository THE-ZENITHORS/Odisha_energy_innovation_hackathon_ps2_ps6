"""Replaceable adapter contract for the AI team's complaint intelligence model."""

from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Any, Protocol

from django.conf import settings
from django.utils.module_loading import import_string
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline

from .dataset_intelligence import get_dataset_recommendation


@dataclass(frozen=True)
class ClassificationResult:
    category: str | None = None
    subcategory: str | None = None
    confidence: float | None = None
    model_version: str = ""
    safety_critical: bool = False
    urgency: str = "unknown"
    suggested_office: str = ""
    predicted_resolution_hours: float | None = None
    historical_sample_count: int = 0
    response_target_hours: float | None = None
    response_target_basis: str = ""
    needs_officer_review: bool = True


class NLPProvider(Protocol):
    def classify(self, complaint_data: dict[str, Any]) -> ClassificationResult:
        """Return model predictions for a complaint without consumer identifiers."""
        ...


class ManualReviewProvider:
    """Safe default while the trained model and validated thresholds are pending."""

    def classify(self, complaint_data: dict[str, Any]) -> ClassificationResult:
        return ClassificationResult()


_TRAINING_EXAMPLES = (
    ("There is no electricity in my house", "outage", "No Power Supply-Individual"),
    ("Power supply has been disconnected", "outage", "No Power Supply-Individual"),
    ("Frequent power cuts in my area", "outage", "No Power Supply-Area"),
    ("Electricity is not available since morning", "outage", "No Power Supply-Individual"),
    ("Voltage is very low", "power_quality", "Low Voltage"),
    ("Lights are glowing very dimly", "power_quality", "Low Voltage"),
    ("Low voltage is damaging my appliances", "power_quality", "Low Voltage"),
    ("Power supply voltage is insufficient", "power_quality", "Low Voltage"),
    ("Electricity voltage keeps increasing and decreasing", "power_quality", "Voltage Fluctuation"),
    ("Lights are flickering continuously", "power_quality", "Voltage Fluctuation"),
    ("Voltage fluctuates throughout the day", "power_quality", "Voltage Fluctuation"),
    ("Sudden changes in electricity voltage", "power_quality", "Voltage Fluctuation"),
    ("Voltage is too high and damaging my appliances", "power_quality", "High Voltage"),
    ("There is a high voltage supply in my house", "power_quality", "High Voltage"),
    ("My electricity bill is incorrect", "billing", "Bill Revision"),
    ("I received an unusually high bill", "billing", "Bill Revision"),
    ("Wrong electricity charges in my bill", "billing", "Bill Revision"),
    ("Bill amount is higher than actual consumption", "billing", "Bill Revision"),
    ("Wrong arrears are shown on my electricity bill", "billing", "Arrears wrong"),
    ("Electricity meter is not working", "meter", "Meter Faulty"),
    ("Meter reading is not changing", "meter", "Wrong Reading"),
    ("My electricity meter is damaged", "meter", "Meter Faulty"),
    ("The digital meter display is blank", "meter", "Meter Faulty"),
    ("My electricity meter is burnt", "meter", "Meter Burnt"),
    ("The meter has burned out", "meter", "Meter Burnt"),
    ("Transformer is damaged", "outage", "Transformer Fault"),
    ("Transformer is making strange noises", "outage", "Transformer Fault"),
    ("Power supply failed due to transformer problem", "outage", "Transformer Fault"),
    ("Transformer is overheating", "outage", "Transformer Fault"),
    ("Electric wire has fallen on the road", "safety", "Power Line Fault"),
    ("Electric pole wire is broken", "safety", "Power Line Fault"),
    ("Sparking from an electricity cable", "safety", "Power Line Fault"),
    ("Damaged power lines in my street", "safety", "Power Line Fault"),
)
_SAFETY_TERMS = (
    "electric wire",
    "power line",
    "electric cable",
    "live wire",
    "electric pole",
    "sparking",
    "electric shock",
    "electrical shock",
    "electrocution",
    "transformer overheating",
    "transformer is overheating",
)
_MINIMUM_SIMILARITY = 0.30


def _add_dataset_intelligence(
    result: ClassificationResult, complaint_data: dict[str, Any]
) -> ClassificationResult:
    category = result.category or str(complaint_data.get("category", ""))
    recommendation = get_dataset_recommendation(
        category,
        result.subcategory or "",
        str(complaint_data.get("locality", "")),
    )
    if recommendation is None:
        return result
    model_version = result.model_version
    if "statement-6-train-val-v1" not in model_version:
        model_version = f"{model_version}+statement-6-train-val-v1"
    return replace(
        result,
        suggested_office=recommendation.suggested_office,
        predicted_resolution_hours=recommendation.predicted_resolution_hours,
        historical_sample_count=recommendation.historical_sample_count,
        response_target_hours=recommendation.response_target_hours,
        response_target_basis=recommendation.response_target_basis,
        model_version=model_version,
    )


@lru_cache(maxsize=1)
def _get_classifier() -> Pipeline:
    examples, categories, _ = zip(*_TRAINING_EXAMPLES)
    classifier = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2))),
            (
                "knn",
                KNeighborsClassifier(
                    n_neighbors=3,
                    metric="cosine",
                    algorithm="brute",
                    weights="distance",
                ),
            ),
        ]
    )
    classifier.fit(examples, categories)
    return classifier


class TfidfKnnProvider:
    """Classify complaint text using the supplied examples; keep officer review on."""

    def classify(self, complaint_data: dict[str, Any]) -> ClassificationResult:
        title = complaint_data.get("title", "")
        description = complaint_data.get("description", "")
        text = " ".join(
            value.strip()
            for value in (title, description)
            if isinstance(value, str) and value.strip()
        )
        if not text:
            return _add_dataset_intelligence(
                ClassificationResult(model_version="tfidf-knn-seed-v1"),
                complaint_data,
            )

        lowered_text = text.casefold()
        if any(term in lowered_text for term in _SAFETY_TERMS):
            return _add_dataset_intelligence(
                ClassificationResult(
                    category="safety",
                    subcategory="Power Line Fault",
                    model_version="tfidf-knn-seed-v1+hazard-rules",
                    safety_critical=True,
                    urgency="critical",
                    needs_officer_review=True,
                ),
                complaint_data,
            )

        model = _get_classifier()
        vector = model.named_steps["tfidf"].transform([text])
        knn = model.named_steps["knn"]
        distances, indices = knn.kneighbors(
            vector, n_neighbors=len(_TRAINING_EXAMPLES)
        )
        similarity = 1.0 - float(distances[0][0])
        if similarity < _MINIMUM_SIMILARITY:
            return _add_dataset_intelligence(
                ClassificationResult(model_version="tfidf-knn-seed-v1"),
                complaint_data,
            )

        probabilities = knn.predict_proba(vector)[0]
        predicted_index = int(probabilities.argmax())
        predicted_category = str(knn.classes_[predicted_index])
        nearest_example_index = next(
            int(index)
            for index in indices[0]
            if _TRAINING_EXAMPLES[int(index)][1] == predicted_category
        )
        subcategory = _TRAINING_EXAMPLES[nearest_example_index][2]
        return _add_dataset_intelligence(
            ClassificationResult(
                category=predicted_category,
                subcategory=subcategory,
                confidence=float(probabilities[predicted_index]),
                model_version="tfidf-knn-seed-v1",
                needs_officer_review=True,
            ),
            complaint_data,
        )


@lru_cache(maxsize=4)
def _load_provider(provider_path: str) -> NLPProvider:
    if not provider_path:
        return ManualReviewProvider()
    provider_class = import_string(provider_path)
    return provider_class()


def get_nlp_provider() -> NLPProvider:
    return _load_provider(settings.NLP_PROVIDER)
