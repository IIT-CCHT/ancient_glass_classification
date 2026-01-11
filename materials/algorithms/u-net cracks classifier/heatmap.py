import numpy as np
import torch
import torch.nn as nn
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
        logits = self.outc(x)
        return logits

# Function to find common divisors of two numbers
def find_common_divisors(a, b):
    gcd_ab = gcd(a, b)
    return [i for i in range(1, gcd_ab + 1) if a % i == 0 and b % i == 0]

# File picker to select an image
def select_image():
    root = tk.Tk()
    root.withdraw()  # Hide the main Tkinter window
    file_path = filedialog.askopenfilename(
        title="Select an Input Image",
        filetypes=[("Image Files", "*.png;*.jpg;*.jpeg")]
    )
    return file_path

# Generate heatmap
def generate_heatmap(input_image_path, model, stride, transform, device):
    # Load input image
    input_image = Image.open(input_image_path).convert('L')
    input_width, input_height = input_image.size
    image_np = np.array(input_image, dtype=np.float32) / 255.0

    # Prepare heatmap and weight matrices
    heatmap = np.zeros((input_height, input_width), dtype=np.float32)
    weight_map = np.zeros((input_height, input_width), dtype=np.float32)

    # Sliding window
    window_size = 256
    for y in tqdm(range(0, input_height, stride), desc="Processing rows"):
        for x in range(0, input_width, stride):
            # Handle partial windows at edges
            x_end = min(x + window_size, input_width)
            y_end = min(y + window_size, input_height)
            x_start = x_end - window_size
            y_start = y_end - window_size

            if x_start < 0 or y_start < 0:
                continue  # Skip invalid regions

            # Extract window
            window = image_np[y_start:y_end, x_start:x_end]
            window_tensor = transform(Image.fromarray((window * 255).astype(np.uint8))).unsqueeze(0).to(device)

            # Predict mask
            with torch.no_grad():
                predicted_mask = model(window_tensor).squeeze().cpu().numpy()

            # Add to heatmap and weight map
            heatmap[y_start:y_end, x_start:x_end] += predicted_mask
            weight_map[y_start:y_end, x_start:x_end] += 1.0

    # Normalize heatmap
    heatmap /= np.maximum(weight_map, 1)  # Avoid division by zero
    heatmap = np.nan_to_num(heatmap)  # Ensure no NaN values

    # Invert heatmap to make red represent the highest probability
    inverted_heatmap = 1 - heatmap  # Invert values to reverse colormap

    # Apply colormap
    colormap = plt.get_cmap("RdYlGn")
    heatmap_color = colormap(inverted_heatmap)[:, :, :3]  # Ignore alpha channel

    # Create alpha channel (opacity)
    alpha_channel = np.clip(heatmap, 0, 1)  # Fully opaque for high probabilities (red), transparent for low (green)
    heatmap_color = np.dstack((heatmap_color, alpha_channel))  # Add alpha channel to color map

    # Save heatmap
    base_name, ext = os.path.splitext(input_image_path)
    output_path = f"{base_name}_heatmap2.0.png"
    heatmap_image = Image.fromarray((heatmap_color * 255).astype(np.uint8))
    heatmap_image.save(output_path)
    print(f"Heatmap saved to {output_path}")

    # Overlay input image and heatmap
    input_image = input_image.convert('RGBA')
    heatmap_image = heatmap_image.convert('RGBA')
    heatmap_overlay = Image.alpha_composite(input_image, heatmap_image)
    overlay_path = f"{base_name}_overlay2.0.png"
    heatmap_overlay.save(overlay_path)  # Save the overlay
    print(f"Overlay saved to {overlay_path}")

# Main function to select image and generate heatmap
def main():
    # Select input image
    input_image_path = select_image()
    if not input_image_path:
        print("No image selected. Exiting.")
        return
    
    # Load trained model
    model = UNet(n_channels=1, n_classes=1)
    model.load_state_dict(torch.load("unet_crizzling_model2.0.pth"))
    model.eval()
    
    # Set device
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    
    # Define transform
    transform = transforms.Compose([
        transforms.ToTensor()
    ])
    
    # Get input dimensions and compute strides
    input_image = Image.open(input_image_path)
    width, height = input_image.size
    valid_strides = find_common_divisors(width, height)
    print(f"Valid strides: {valid_strides}")
    
    # Prompt user to select a stride
    stride = None
    while stride not in valid_strides:
        try:
            stride = int(input(f"Select a stride from the valid options {valid_strides}: "))
        except ValueError:
            print("Invalid input. Please enter a valid stride.")
    
    # Generate heatmap
    generate_heatmap(input_image_path, model, stride, transform, device)

if __name__ == "__main__":
    main()
