# captcha_model_template.py
import torch
import torch.nn as nn

class CaptchaModel(nn.Module):
    def __init__(self, num_classes=62, captcha_length=4, image_height=60, image_width=160):
        super(CaptchaModel, self).__init__()
        self.num_classes = num_classes
        self.captcha_length = captcha_length

        self.conv1 = nn.Sequential(
            nn.Conv2d(3, 48, kernel_size=3, padding=1),
            nn.BatchNorm2d(48),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2)
        )
        self.conv2 = nn.Sequential(
            nn.Conv2d(48, 96, kernel_size=3, padding=1),
            nn.BatchNorm2d(96),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2)
        )
        self.conv3 = nn.Sequential(
            nn.Conv2d(96, 192, kernel_size=3, padding=1),
            nn.BatchNorm2d(192),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2)
        )
        self.conv4 = nn.Sequential(
            nn.Conv2d(192, 384, kernel_size=3, padding=1),
            nn.BatchNorm2d(384),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2)
        )

        # 计算全连接层输入尺寸
        with torch.no_grad():
            dummy = torch.zeros(1, 3, image_height, image_width)
            feats = self._forward_features(dummy)
            fc_input_size = feats.view(1, -1).size(1)

        self.fc = nn.Sequential(
            nn.Linear(fc_input_size, 768),
            nn.Dropout(0.6),
            nn.ReLU(inplace=True),
            nn.Linear(768, 384),
            nn.Dropout(0.5),
            nn.ReLU(inplace=True)
        )

        self.classifiers = nn.ModuleList([
            nn.Linear(384, num_classes) for _ in range(captcha_length)
        ])

    def _forward_features(self, x):
        x = self.conv1(x)
        x = self.conv2(x)
        x = self.conv3(x)
        x = self.conv4(x)
        return x

    def forward(self, x):
        x = self._forward_features(x)
        x = x.view(x.size(0), -1)
        x = self.fc(x)
        outputs = [classifier(x) for classifier in self.classifiers]
        return outputs