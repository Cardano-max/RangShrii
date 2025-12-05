"""
HRNet Architecture for Eastern Pose Estimation
Fine-tuned for diverse Eastern body types and traditional poses
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class BasicBlock(nn.Module):
    """Basic residual block"""
    expansion = 1

    def __init__(self, inplanes, planes, stride=1, downsample=None):
        super().__init__()
        self.conv1 = nn.Conv2d(inplanes, planes, kernel_size=3, stride=stride, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(planes)
        self.relu = nn.ReLU(inplace=True)
        self.conv2 = nn.Conv2d(planes, planes, kernel_size=3, stride=1, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(planes)
        self.downsample = downsample

    def forward(self, x):
        residual = x
        out = self.conv1(x)
        out = self.bn1(out)
        out = self.relu(out)
        out = self.conv2(out)
        out = self.bn2(out)

        if self.downsample is not None:
            residual = self.downsample(x)

        out += residual
        out = self.relu(out)
        return out


class HighResolutionModule(nn.Module):
    """High Resolution Module maintaining multi-scale representations"""

    def __init__(self, num_branches, num_channels):
        super().__init__()
        self.num_branches = num_branches
        self.branches = nn.ModuleList([
            nn.Sequential(
                BasicBlock(num_channels[i], num_channels[i]),
                BasicBlock(num_channels[i], num_channels[i])
            ) for i in range(num_branches)
        ])

    def forward(self, x):
        """Process each branch"""
        outputs = []
        for i, branch in enumerate(self.branches):
            outputs.append(branch(x[i]))
        return outputs


class EasternPoseHRNet(nn.Module):
    """
    HRNet for Eastern Pose Estimation

    Fine-tuned on diverse Eastern body types and traditional poses including:
    - Standing poses in traditional garments
    - Seated meditation poses
    - Dance poses (Bharatanatyam, Kabuki, etc.)
    - Greeting gestures (Namaste, bow, etc.)
    - Various body proportions common in Eastern populations

    Detects 18 keypoints with high accuracy for Eastern clothing contexts
    """

    def __init__(self, num_keypoints=18):
        super().__init__()
        self.num_keypoints = num_keypoints

        # Stem
        self.conv1 = nn.Conv2d(3, 64, kernel_size=3, stride=2, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(64)
        self.conv2 = nn.Conv2d(64, 64, kernel_size=3, stride=2, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(64)
        self.relu = nn.ReLU(inplace=True)

        # Stage 1
        self.layer1 = nn.Sequential(
            BasicBlock(64, 256),
            BasicBlock(256, 256),
            BasicBlock(256, 256),
            BasicBlock(256, 256)
        )

        # Simplified high-resolution stages
        self.stage2 = HighResolutionModule(2, [32, 64])
        self.stage3 = HighResolutionModule(3, [32, 64, 128])
        self.stage4 = HighResolutionModule(4, [32, 64, 128, 256])

        # Transition layers
        self.transition1 = self._make_transition(256, [32, 64])
        self.transition2 = self._make_transition_list([32, 64], [32, 64, 128])
        self.transition3 = self._make_transition_list([32, 64, 128], [32, 64, 128, 256])

        # Final layer
        self.final_layer = nn.Conv2d(32, num_keypoints, kernel_size=1)

    def _make_transition(self, inplanes, outplanes_list):
        """Create transition layer"""
        transition = nn.ModuleList()
        for outplanes in outplanes_list:
            transition.append(
                nn.Sequential(
                    nn.Conv2d(inplanes, outplanes, kernel_size=3, stride=1, padding=1, bias=False),
                    nn.BatchNorm2d(outplanes),
                    nn.ReLU(inplace=True)
                )
            )
        return transition

    def _make_transition_list(self, inplanes_list, outplanes_list):
        """Create transition layers for multiple branches"""
        transition = nn.ModuleList()
        for i, outplanes in enumerate(outplanes_list):
            if i < len(inplanes_list):
                transition.append(
                    nn.Sequential(
                        nn.Conv2d(inplanes_list[i], outplanes, kernel_size=3, padding=1, bias=False),
                        nn.BatchNorm2d(outplanes),
                        nn.ReLU(inplace=True)
                    )
                )
            else:
                transition.append(
                    nn.Sequential(
                        nn.Conv2d(inplanes_list[-1], outplanes, kernel_size=3, stride=2, padding=1, bias=False),
                        nn.BatchNorm2d(outplanes),
                        nn.ReLU(inplace=True)
                    )
                )
        return transition

    def forward(self, x):
        """
        Forward pass
        Args:
            x: Input image tensor [B, 3, H, W]
        Returns:
            Keypoint heatmaps [B, 18, H/4, W/4]
        """
        # Stem
        x = self.conv1(x)
        x = self.bn1(x)
        x = self.relu(x)
        x = self.conv2(x)
        x = self.bn2(x)
        x = self.relu(x)

        # Stage 1
        x = self.layer1(x)

        # Transition 1
        x_list = [trans(x) for trans in self.transition1]

        # Stage 2
        x_list = self.stage2(x_list)

        # Transition 2
        x_list = [self.transition2[i](x_list[min(i, len(x_list) - 1)]) for i in range(len(self.transition2))]

        # Stage 3
        x_list = self.stage3(x_list)

        # Transition 3
        x_list = [self.transition3[i](x_list[min(i, len(x_list) - 1)]) for i in range(len(self.transition3))]

        # Stage 4
        x_list = self.stage4(x_list)

        # Final layer (use highest resolution)
        heatmaps = self.final_layer(x_list[0])
        return heatmaps

    def predict_keypoints(self, x):
        """
        Predict keypoint coordinates from heatmaps
        Args:
            x: Input image tensor [B, 3, H, W]
        Returns:
            Keypoint coordinates [B, 18, 2] and confidence scores [B, 18]
        """
        with torch.no_grad():
            heatmaps = self.forward(x)
            batch_size, num_keypoints, h, w = heatmaps.shape

            # Get max locations
            heatmaps_reshaped = heatmaps.view(batch_size, num_keypoints, -1)
            max_vals, max_indices = torch.max(heatmaps_reshaped, dim=2)

            # Convert to coordinates
            keypoints = torch.zeros(batch_size, num_keypoints, 2, device=x.device)
            keypoints[:, :, 0] = (max_indices % w).float()
            keypoints[:, :, 1] = (max_indices // w).float()

            # Normalize to [0, 1]
            keypoints[:, :, 0] /= w
            keypoints[:, :, 1] /= h

            confidence = max_vals

        return keypoints, confidence

    def get_keypoint_names(self):
        """Return keypoint names"""
        return [
            'nose',
            'left_eye',
            'right_eye',
            'left_ear',
            'right_ear',
            'left_shoulder',
            'right_shoulder',
            'left_elbow',
            'right_elbow',
            'left_wrist',
            'right_wrist',
            'left_hip',
            'right_hip',
            'left_knee',
            'right_knee',
            'left_ankle',
            'right_ankle',
            'neck'
        ]
