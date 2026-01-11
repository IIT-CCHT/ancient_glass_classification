import numpy as np
import torch
import torch.nn as nn
import cv2
from PIL import Image
from matplotlib import cm
import matplotlib.pyplot as plt
from torchvision import transforms
import tkinter as tk
from tkinter import filedialog
from pathlib import Path
import os

# UNet Model Definition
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
        x1 = nn.functional.pad(x1, [diffX // 2, diffX - diffX // 2,
                                    diffY // 2, diffY - diffY // 2])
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
        return self.outc(x)

def equalize_green_channel(window):
    green_channel = window[:, :, 1]
    return cv2.equalizeHist(green_channel)

def generate_heatmap(input_image_path, model, stride, transform, device, output_folder):
    input_image = cv2.imread(input_image_path)
    input_width, input_height = input_image.shape[1], input_image.shape[0]
    heatmap = np.zeros((input_height, input_width), dtype=np.float32)
    weight_map = np.zeros((input_height, input_width), dtype=np.float32)

    # Define the window size (assumes square input for the model)
    window_size = 256  # Adjust according to your model's expected input size

    # Sliding window approach with overlapping windows
    for y in range(0, input_height - window_size + 1, stride):
        for x in range(0, input_width - window_size + 1, stride):
            # Extract window
            window = input_image[y:y+window_size, x:x+window_size]
            processed_window = equalize_green_channel(window)
            window_tensor = transform(Image.fromarray(processed_window)).unsqueeze(0).to(device)

            # Predict mask using the model
            with torch.no_grad():
                predicted_mask = model(window_tensor).squeeze().cpu().numpy()

            # Update the heatmap and the weight map
            heatmap[y:y+window_size, x:x+window_size] += predicted_mask
            weight_map[y:y+window_size, x:x+window_size] += 1.0

    # Normalize the heatmap
    heatmap /= np.maximum(weight_map, 1)  # Avoid division by zero

    # Apply a colormap to the normalized heatmap
    colormap = plt.get_cmap("hot")
    heatmap_normalized = np.clip(heatmap, 0, 1)
    heatmap_colored = colormap(heatmap_normalized)

    # Convert the heatmap to an image and save it
    heatmap_image = Image.fromarray((heatmap_colored * 255).astype(np.uint8))
    output_path = os.path.join(output_folder, os.path.splitext(os.path.basename(input_image_path))[0] + '_heatmap.png')
    heatmap_image.save(output_path)
    print(f"Heatmap saved to {output_path}")

def process_directory(directory_path, output_base):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = UNet(n_channels=1, n_classes=1)
    model.load_state_dict(torch.load("unet_crizzling_model2.0.pth"))
    model.to(device)
    model.eval()

    transform = transforms.Compose([transforms.ToTensor()])

    for img_path in Path(directory_path).rglob('*.jpg'):
        print(f"Processing {img_path}")
        stride = 54
        output_folder = Path(output_base, img_path.relative_to(directory_path).parent)
        output_folder.mkdir(parents=True, exist_ok=True)
        generate_heatmap(str(img_path), model, stride, transform, device, output_folder)

def main():
    root = tk.Tk()
    root.withdraw()
    directory_path = filedialog.askdirectory(title="Select a Folder Containing Images")
    if not directory_path:
        print("No directory selected. Exiting.")
        return

    output_base = Path(directory_path).parent / (Path(directory_path).name + '_heatmap')
    process_directory(directory_path, output_base)

if __name__ == "__main__":
    main()
