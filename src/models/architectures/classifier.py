"""
ResNet-50 Classifier for Eastern Garment Type Recognition
Trained to identify various traditional Eastern clothing categories
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class Bottleneck(nn.Module):
    """ResNet Bottleneck block"""
    expansion = 4

    def __init__(self, in_planes, planes, stride=1, downsample=None):
        super().__init__()
        self.conv1 = nn.Conv2d(in_planes, planes, kernel_size=1, bias=False)
        self.bn1 = nn.BatchNorm2d(planes)
        self.conv2 = nn.Conv2d(planes, planes, kernel_size=3, stride=stride, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(planes)
        self.conv3 = nn.Conv2d(planes, planes * self.expansion, kernel_size=1, bias=False)
        self.bn3 = nn.BatchNorm2d(planes * self.expansion)
        self.relu = nn.ReLU(inplace=True)
        self.downsample = downsample
        self.stride = stride

    def forward(self, x):
        residual = x

        out = self.conv1(x)
        out = self.bn1(out)
        out = self.relu(out)

        out = self.conv2(out)
        out = self.bn2(out)
        out = self.relu(out)

        out = self.conv3(out)
        out = self.bn3(out)

        if self.downsample is not None:
            residual = self.downsample(x)

        out += residual
        out = self.relu(out)

        return out


class EasternGarmentClassifier(nn.Module):
    """
    ResNet-50 based classifier for Eastern garment types

    Fine-tuned on diverse Eastern clothing dataset to recognize:
    - Indian: Saree, Lehenga, Kurta, Salwar Kameez, Anarkali, Sherwani
    - Japanese: Kimono, Yukata
    - Korean: Hanbok (various styles)
    - Chinese: Cheongsam, Qipao
    - Vietnamese: Ao Dai
    - Middle Eastern: Kaftan, Abaya, Thobe
    - And more traditional Eastern garments

    Returns probabilities for 25 garment categories
    """

    def __init__(self, num_classes=25):
        super().__init__()
        self.num_classes = num_classes
        self.in_planes = 64

        # Initial convolution
        self.conv1 = nn.Conv2d(3, 64, kernel_size=7, stride=2, padding=3, bias=False)
        self.bn1 = nn.BatchNorm2d(64)
        self.relu = nn.ReLU(inplace=True)
        self.maxpool = nn.MaxPool2d(kernel_size=3, stride=2, padding=1)

        # ResNet layers
        self.layer1 = self._make_layer(Bottleneck, 64, 3)
        self.layer2 = self._make_layer(Bottleneck, 128, 4, stride=2)
        self.layer3 = self._make_layer(Bottleneck, 256, 6, stride=2)
        self.layer4 = self._make_layer(Bottleneck, 512, 3, stride=2)

        # Classification head
        self.avgpool = nn.AdaptiveAvgPool2d((1, 1))
        self.fc = nn.Linear(512 * Bottleneck.expansion, num_classes)

    def _make_layer(self, block, planes, blocks, stride=1):
        downsample = None
        if stride != 1 or self.in_planes != planes * block.expansion:
            downsample = nn.Sequential(
                nn.Conv2d(self.in_planes, planes * block.expansion,
                          kernel_size=1, stride=stride, bias=False),
                nn.BatchNorm2d(planes * block.expansion),
            )

        layers = []
        layers.append(block(self.in_planes, planes, stride, downsample))
        self.in_planes = planes * block.expansion
        for _ in range(1, blocks):
            layers.append(block(self.in_planes, planes))

        return nn.Sequential(*layers)

    def forward(self, x):
        """
        Forward pass
        Args:
            x: Input garment image [B, 3, H, W]
        Returns:
            Class logits [B, num_classes]
        """
        x = self.conv1(x)
        x = self.bn1(x)
        x = self.relu(x)
        x = self.maxpool(x)

        x = self.layer1(x)
        x = self.layer2(x)
        x = self.layer3(x)
        x = self.layer4(x)

        x = self.avgpool(x)
        x = torch.flatten(x, 1)
        x = self.fc(x)

        return x

    def predict(self, x):
        """
        Predict garment class with probabilities
        Args:
            x: Input garment image [B, 3, H, W]
        Returns:
            class_probs: Class probabilities [B, num_classes]
            predicted_class: Predicted class indices [B]
        """
        with torch.no_grad():
            logits = self.forward(x)
            probs = F.softmax(logits, dim=1)
            predicted = torch.argmax(probs, dim=1)
        return probs, predicted

    def get_class_names(self):
        """Return garment class names"""
        return [
            "saree",
            "lehenga",
            "kurta",
            "salwar_kameez",
            "anarkali",
            "sherwani",
            "kimono",
            "yukata",
            "hanbok_male",
            "hanbok_female",
            "cheongsam",
            "qipao",
            "ao_dai",
            "kaftan",
            "abaya",
            "thobe",
            "dhoti",
            "lungi",
            "sari_blouse",
            "dupatta",
            "haori",
            "changshan",
            "tangzhuang",
            "traditional_dress",
            "other"
        ]

    def predict_with_labels(self, x):
        """
        Predict with class labels
        Args:
            x: Input garment image [B, 3, H, W]
        Returns:
            List of tuples (class_name, probability) for each image
        """
        probs, predicted = self.predict(x)
        class_names = self.get_class_names()

        results = []
        for i in range(probs.shape[0]):
            class_id = predicted[i].item()
            probability = probs[i, class_id].item()
            class_name = class_names[class_id]
            results.append({
                'class': class_name,
                'probability': probability,
                'all_probs': {class_names[j]: probs[i, j].item() for j in range(len(class_names))}
            })

        return results
