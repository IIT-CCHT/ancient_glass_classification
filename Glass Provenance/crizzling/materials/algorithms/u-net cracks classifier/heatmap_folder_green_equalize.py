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
from pathlib import Path  
import os

import cv2

def equalize_green_channel(image_path):
    """ Equalizza il canale verde dell'immagine e restituisce il risultato. """
    img = cv2.imread(image_path)

    if img is None:
        raise ValueError(f"Errore nel caricamento dell'immagine: {image_path}")

    # Estrai il canale verde
    green_channel = img[:, :, 1]

    # Equalizza il canale verde
    equalized_green = cv2.equalizeHist(green_channel)

    return equalized_green  # Restituisce direttamente l'immagine elaborata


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

# New function to select a directory
def select_directory():
    root = tk.Tk()
    root.withdraw()  # Hide the main Tkinter window
    folder_path = filedialog.askdirectory(title="Select a Folder Containing Images")
    return folder_path

def generate_heatmap(input_image_path, model, stride, transform, device, output_folder):
    # Pre-processamento: equalizza il canale verde
    equalized_image = equalize_green_channel(input_image_path)

    # Converti l'immagine equalizzata in formato PIL per compatibilità con torchvision
    input_image = Image.fromarray(equalized_image)

    # Ottieni le dimensioni
    input_width, input_height = input_image.size
    image_np = np.array(input_image, dtype=np.float32) / 255.0

    # Prepara le mappe di calore e peso
    heatmap = np.zeros((input_height, input_width), dtype=np.float32)
    weight_map = np.zeros((input_height, input_width), dtype=np.float32)

    # Dimensione della finestra per lo sliding window
    window_size = 256

    for y in range(0, input_height - window_size + 1, stride):
        for x in range(0, input_width - window_size + 1, stride):
            # Estrai la finestra
            window = image_np[y:y+window_size, x:x+window_size]
            window_tensor = transform(Image.fromarray((window * 255).astype(np.uint8))).unsqueeze(0).to(device)

            # Predici la maschera con il modello
            with torch.no_grad():
                predicted_mask = model(window_tensor).squeeze().cpu().numpy()

            # Aggiorna heatmap e weight map
            heatmap[y:y+window_size, x:x+window_size] += predicted_mask
            weight_map[y:y+window_size, x:x+window_size] += 1.0

    # Normalizza la heatmap
    heatmap /= np.maximum(weight_map, 1)

    # Applica una colormap
    colormap = plt.get_cmap("hot")
    heatmap_normalized = np.clip(heatmap, 0, 1)
    heatmap_colored = colormap(heatmap_normalized)

    # Salva l'immagine della heatmap
    heatmap_image = Image.fromarray((heatmap_colored * 255).astype(np.uint8))
    base_name = os.path.basename(input_image_path)
    name_without_ext = os.path.splitext(base_name)[0]
    heatmap_file_path = os.path.join(output_folder, name_without_ext + '_heatmap.png')
    heatmap_image.save(heatmap_file_path, 'PNG')

    print(f"Saved heatmap to {heatmap_file_path}")


def process_directory(directory_path, output_base):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = UNet(n_channels=1, n_classes=1)
    model.load_state_dict(torch.load("unet_crizzling_model2.0.pth"))
    model.to(device)
    model.eval()

    transform = transforms.Compose([transforms.ToTensor()])

    for img_path in Path(directory_path).rglob('*.jpg'):
        print(f"Processing {img_path}")
        stride = 54  # The common divisors between width= 2592 and height=1944 are: 1, 2, 3, 4, 6, 8, 9, 12, 18, 24, 27, 36, 54, 72, 81, 108, 162, 216, 324, and 648. ​
        output_folder = Path(output_base, img_path.relative_to(directory_path).parent)
        output_folder.mkdir(parents=True, exist_ok=True)
        generate_heatmap(str(img_path), model, stride, transform, device, output_folder)

# Main function to orchestrate the batch processing
def main():
    directory_path = select_directory()
    if not directory_path:
        print("No directory selected. Exiting.")
        return

    output_base = Path(directory_path).parent / (Path(directory_path).name + '_heatmap')
    process_directory(directory_path, output_base)

if __name__ == "__main__":
    main()