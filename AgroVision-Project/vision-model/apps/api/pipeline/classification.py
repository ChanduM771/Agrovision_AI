"""Disease classification — diagram stage: 'Disease classification
(EfficientNetV2 Swin Transformer)'.

Defines the exact interface the trained models must satisfy. Drop
weights into apps/api/models/efficientnetv2.pt and
apps/api/models/swin_transformer.pt to activate — until then this
raises ModelNotTrainedError so the rest of the pipeline stays
testable.
"""
from dataclasses import dataclass
import json
from pathlib import Path
from PIL import Image
import torch
from torchvision import transforms
from torchvision.models import efficientnet_b0

from .errors import ModelNotTrainedError

MODELS_DIR = Path(__file__).parent.parent / "models"
V1_MODELS_DIR = MODELS_DIR / "v1"
DEVICE = torch.device("cpu")
_crop_model: torch.nn.Module | None = None
_disease_model: torch.nn.Module | None = None
_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)),
])


class CropConditionedDiseaseModel(torch.nn.Module):
    def __init__(self, crop_count: int, disease_counts: dict[str, int], crop_names: list[str]):
        super().__init__()
        backbone = efficientnet_b0(weights=None)
        self.backbone = torch.nn.Module()
        self.backbone.features = backbone.features
        self.pool = torch.nn.AdaptiveAvgPool2d(1)
        self.crop_embedding = torch.nn.Embedding(crop_count, 32)
        self.fusion = torch.nn.Sequential(
            torch.nn.Linear(1280 + 32, 256),
            torch.nn.ReLU(),
        )
        self.disease_heads = torch.nn.ModuleDict({
            name: torch.nn.Linear(256, count) for name, count in disease_counts.items()
        })
        self.crop_names = crop_names

    def forward(self, image: torch.Tensor, crop_ids: torch.Tensor) -> torch.Tensor:
        features = self.pool(self.backbone.features(image)).flatten(1)
        fused = self.fusion(torch.cat([features, self.crop_embedding(crop_ids)], dim=1))
        return torch.stack([
            torch.nn.functional.pad(
                self.disease_heads[self.crop_names[int(crop_id)]].forward(row.unsqueeze(0)).squeeze(0),
                (0, 9 - self.disease_heads[self.crop_names[int(crop_id)]].out_features),
            )
            for row, crop_id in zip(fused, crop_ids)
        ])


def _load_v1_models() -> tuple[torch.nn.Module, torch.nn.Module, list[str], dict[str, list[str]]]:
    global _crop_model, _disease_model
    crop_mapping = json.loads((V1_MODELS_DIR / "crop_mapping.json").read_text())
    disease_mapping = json.loads((V1_MODELS_DIR / "disease_mapping.json").read_text())
    crop_names = [crop_mapping[str(index)] for index in range(len(crop_mapping))]
    if _crop_model is None:
        _crop_model = efficientnet_b0(weights=None, num_classes=len(crop_names)).to(DEVICE)
        checkpoint = torch.load(V1_MODELS_DIR / "crop_model.pt", map_location=DEVICE, weights_only=False)
        _crop_model.load_state_dict(checkpoint["model_state"])
        _crop_model.eval()
    if _disease_model is None:
        counts = {name: len(labels) for name, labels in disease_mapping.items()}
        _disease_model = CropConditionedDiseaseModel(len(crop_names), counts, crop_names).to(DEVICE)
        checkpoint = torch.load(V1_MODELS_DIR / "disease_model.pt", map_location=DEVICE, weights_only=False)
        state = {key: value for key, value in checkpoint["model_state"].items() if not key.startswith("backbone.classifier")}
        _disease_model.load_state_dict(state)
        _disease_model.eval()
    return _crop_model, _disease_model, crop_names, disease_mapping


@dataclass
class ClassificationResult:
    crop: str
    disease: str
    confidence: float


def _weights_present(filename: str) -> bool:
    return (MODELS_DIR / filename).exists()


def classify_efficientnetv2(img: Image.Image) -> ClassificationResult:
    if not (V1_MODELS_DIR / "crop_model.pt").exists():
        raise ModelNotTrainedError("AgroVision V1 crop classifier")
    crop_model, disease_model, crop_names, disease_mapping = _load_v1_models()
    tensor = _transform(img).unsqueeze(0).to(DEVICE)
    with torch.no_grad():
        crop_probs = torch.softmax(crop_model(tensor), dim=1)[0]
        crop_id = int(crop_probs.argmax())
        crop = crop_names[crop_id]
        disease_logits = disease_model(tensor, torch.tensor([crop_id]))[0]
        disease_probs = torch.softmax(disease_logits[: len(disease_mapping[crop])], dim=0)
        disease = disease_mapping[crop][int(disease_probs.argmax())]
    return ClassificationResult(crop, disease, float(disease_probs.max()))


def classify_swin_transformer(img: Image.Image) -> ClassificationResult:
    raise ModelNotTrainedError("Swin Transformer classifier")
