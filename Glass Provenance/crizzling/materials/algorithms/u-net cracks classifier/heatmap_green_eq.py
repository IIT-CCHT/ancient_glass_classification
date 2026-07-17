import numpy as np
import torch
import torch.nn as nn
import cv2
from PIL import Image
from matplotlib import cm
import matplotlib.pyplot as plt
from math import gcd
from functools import reduce
from tqdm import tqdm
import tkinter as tk
from tkinter import filedialog
from torchvision import transforms
import os

# UNet Model Definition (unchanged)
class DoubleConv(nn.Module):
    def __init__(self, in_channels, out_channels):
        super(DoubleConv, self).__init__()
        self.double_conv = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1),
            nn.ReLU(inplace=True)
        )
    def forward(self, x):
        return self.double_conv(x)

class Down(nn.Module):
    def __init__(self, in_channels, out_channels):
        super(Down, self).__init__()
        self.maxpool_conv = nn.Sequential(
            nn.MaxPool2d(2),
            DoubleConv(in_channels, out_channels)
        )
    def forward(self, x):
        return self.maxpool_conv(x)

class Up(nn.Module):
    def __init__(self, in_channels, out_channels, bilinear=True):
        super(Up, self).__init__()
        if bilinear:
            self.up = nn.Upsample(scale_factor=2, mode='bilinear', align_corners=True)
        else:
            self.up = nn.ConvTranspose2d(in_channels, in_channels // 2, kernel_size=2, stride=2)
        self.conv = DoubleConv(in_channels, out_channels)
    def forward(self, x1, x2):
        x1 = self.up(x1)
        diffY = x2.size()[2] - x1.size()[2]
        diffX = x2.size()[3] - x1.size()[3]
        x1 = nn.functional.pad(x1, [diffX // 2, diffX - diffX // 2, diffY // 2, diffY - diffY // 2])
        x = torch.cat([x2, x1], dim=1)
        return self.conv(x)

class OutConv(nn.Module):
    def __init__(self, in_channels, out_channels):
        super(OutConv, self).__init__()
        self.conv = nn.Conv2d(in_channels, out_channels, kernel_size=1)
    def forward(self, x):
        return self.conv(x)

class UNet(nn.Module):
    def __init__(self, n_channels, n_classes):
        super(UNet, self).__init__()
        self.inc = DoubleConv(n_channels, 64)
        self.down1 = Down(64, 128)
        self.down2 = Down(128, 256)
        self.down3 = Down(256, 512)
        self.down4 = Down(512, 512)
        self.up1 = Up(1024, 256)
        self.up2 = Up(512, 128)
        self.up3 = Up(256, 64)
        self.up4 = Up(128, 64)
        self.outc = OutConv(64, n_classes)
    def forward(self, x):
        x1 = self.inc(x)
        x2 = self.down1(x1)
        x3 = self.down2(x2)
        x4 = self.down3(x3)
        x5 = self.down4(x4)
        x = self.up1(x5, x4)
        x = self.up2(x, x3)
        x = self.up3(x, x2)
        x = self.up4(x, x1)
        logits = self.outc(x)
        return logits

# Find the maximum common divisor (GCD) for stride
def max_common_divisor(a, b):
    return gcd(a, b)

# Green channel equalization for a given window
def equalize_green_channel(window):
    green_channel = window[:, :, 1]
    return cv2.equalizeHist(green_channel)

# Generate heatmap
def generate_heatmap(input_image_path, model, stride, transform, device):
    input_image = cv2.imread(input_image_path)
    input_width, input_height = input_image.shape[1], input_image.shape[0]
    heatmap = np.zeros((input_height, input_width), dtype=np.float32)
    weight_map = np.zeros((input_height, input_width), dtype=np.float32)
    
    for y in tqdm(range(0, input_height, stride), desc="Processing rows"):
        for x in range(0, input_width, stride):
            x_end = min(x + stride, input_width)
            y_end = min(y + stride, input_height)
            x_start = x_end - stride
            y_start = y_end - stride
            if x_start < 0 or y_start < 0:
                continue
            
            # Extract and equalize window
            window = input_image[y_start:y_end, x_start:x_end]
            processed_window = equalize_green_channel(window)
            window_tensor = transform(Image.fromarray(processed_window)).unsqueeze(0).to(device)
            
            with torch.no_grad():
                predicted_mask = model(window_tensor).squeeze().cpu().numpy()
            
            heatmap[y_start:y_end, x_start:x_end] += predicted_mask[:stride, :stride]
            weight_map[y_start:y_end, x_start:x_end] += 1.0
    
    heatmap /= np.maximum(weight_map, 1)
    heatmap = np.nan_to_num(heatmap)
    inverted_heatmap = 1 - heatmap
    colormap = plt.get_cmap("RdYlGn")
    heatmap_color = colormap(inverted_heatmap)[:, :, :3]
    heatmap_image = Image.fromarray((heatmap_color * 255).astype(np.uint8))
    output_path = f"{os.path.splitext(input_image_path)[0]}_heatmap.png"
    heatmap_image.save(output_path)
    print(f"Heatmap saved to {output_path}")

# Main function
def main():
    input_image_path = filedialog.askopenfilename(title="Select an Image", filetypes=[("Image Files", "*.png;*.jpg;*.jpeg")])
    if not input_image_path:
        print("No image selected. Exiting.")
        return
    
    model = UNet(n_channels=1, n_classes=1)
    model.load_state_dict(torch.load("unet_crizzling_model2.0.pth"))
    model.eval()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    
    transform = transforms.Compose([transforms.ToTensor()])
    input_image = cv2.imread(input_image_path)
    width, height = input_image.shape[1], input_image.shape[0]
    stride = max_common_divisor(width, height)
    print(f"Using stride: {stride}")
    generate_heatmap(input_image_path, model, stride, transform, device)

if __name__ == "__main__":
    main()
