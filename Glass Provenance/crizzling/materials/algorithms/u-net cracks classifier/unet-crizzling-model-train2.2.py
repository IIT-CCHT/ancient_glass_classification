import tkinter as tk
from tkinter import filedialog, messagebox
import os
import numpy as np
from PIL import Image
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
from sklearn.model_selection import train_test_split

# Constants
IMAGE_SIZE = (224, 224)  # Ensure this is divisible by 16 for typical U-Net architectures

# Dataset Definition
class CrackDataset(Dataset):
    def __init__(self, images, masks, transform=None):
        self.images = images
        self.masks = masks
        self.transform = transform

    def __len__(self):
        return len(self.images)

    def __getitem__(self, idx):
        image = self.images[idx]
        mask = self.masks[idx]
        
        if self.transform:
            image = self.transform(image)
            mask = self.transform(mask)
        
        return image, mask

# Load images from directory
def load_images_from_directory(directory, size=IMAGE_SIZE):
    images = []
    for filename in os.listdir(directory):
        img = Image.open(os.path.join(directory, filename)).convert('L')
        img = img.resize(size)
        images.append(np.array(img))
    return images

# Definizione del modello U-Net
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
        self.bilinear = bilinear
        if bilinear:
            self.up = nn.Upsample(scale_factor=2, mode='bilinear', align_corners=True)
        else:
            self.up = nn.ConvTranspose2d(in_channels, in_channels // 2, kernel_size=2, stride=2)

        self.conv = DoubleConv(in_channels, out_channels)

    def forward(self, x1, x2):
        x1 = self.up(x1)
        # Ensure x1 has the same number of channels as x2
        if not self.bilinear:
            x1 = F.pad(x1, [0, 1, 0, 1])  # Adjusting number of channels

        # Concatenate along channel dimension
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


# GUI for Folder Picker
class FolderPickerUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Image and Mask Folder Picker")
        
        self.folder_pairs = []
        self.no_crizzling_folder = None

        # Button to add folder pairs
        self.btn_add_pair = tk.Button(self.root, text="Add Image and Mask Folder Pair", command=self.add_folder_pair)
        self.btn_add_pair.pack(pady=20)

        # Button to set no crizzling folder
        self.btn_set_no_crizzling = tk.Button(self.root, text="Set No Crizzling Folder", command=self.set_no_crizzling_folder)
        self.btn_set_no_crizzling.pack(pady=10)

        # Button to start processing datasets
        self.btn_process = tk.Button(self.root, text="Start Processing", command=self.start_processing)
        self.btn_process.pack(pady=20)

        # List to display folder pairs and no crizzling folder
        self.listbox = tk.Listbox(self.root, width=100, height=10)
        self.listbox.pack(pady=20)

    def add_folder_pair(self):
        image_folder = filedialog.askdirectory(title="Select the Image Folder")
        if not image_folder:
            return
        
        mask_folder = filedialog.askdirectory(title="Select the Corresponding Mask Folder")
        if not mask_folder:
            return

        pair = (image_folder, mask_folder)
        self.folder_pairs.append(pair)
        self.listbox.insert(tk.END, f"Images: {image_folder}, Masks: {mask_folder}")

    def set_no_crizzling_folder(self):
        folder = filedialog.askdirectory(title="Select the No Crizzling Folder")
        if not folder:
            return

        self.no_crizzling_folder = folder
        self.listbox.insert(tk.END, f"No Crizzling: {folder}")

    def start_processing(self):
        if not self.folder_pairs and not self.no_crizzling_folder:
            messagebox.showerror("Error", "No data folders added.")
            return
        
        # Collect all images and masks from selected folders
        all_images = []
        all_masks = []
        for image_folder, mask_folder in self.folder_pairs:
            images = load_images_from_directory(image_folder)
            masks = load_images_from_directory(mask_folder)
            all_images.extend(images)
            all_masks.extend(masks)

        if self.no_crizzling_folder:
            no_crizzling_images = load_images_from_directory(self.no_crizzling_folder)
            no_crizzling_masks = [np.zeros_like(img) for img in no_crizzling_images]
            all_images.extend(no_crizzling_images)
            all_masks.extend(no_crizzling_masks)

        # Normalize images and masks
        all_images = np.array(all_images, dtype=np.float32) / 255.0
        all_masks = np.array(all_masks, dtype=np.float32) / 255.0

        # Split the dataset
        X_train, X_val, y_train, y_val = train_test_split(all_images, all_masks, test_size=0.2, random_state=42)

        # Setup transformations and DataLoader
        transform = transforms.Compose([transforms.ToTensor()])
        train_dataset = CrackDataset(X_train, y_train, transform=transform)
        val_dataset = CrackDataset(X_val, y_val, transform=transform)
        train_loader = DataLoader(train_dataset, batch_size=16, shuffle=True)
        val_loader = DataLoader(val_dataset, batch_size=16, shuffle=False)

        # Initialize and train the model
        model = UNet(n_channels=1, n_classes=1)
        criterion = nn.BCEWithLogitsLoss()
        optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, 'min', factor=0.1, patience=10)

        train_model(model, train_loader, val_loader, criterion, optimizer, scheduler, num_epochs=100)
        messagebox.showinfo("Training Complete", "Model training has completed successfully.")

        # Save the model and generate markdown results
        model_save_path = "unet_crizzling_model_2.2.pth"
        torch.save(model.state_dict(), model_save_path)
        print(f"Model saved to {model_save_path}")
        # create_markdown_results('../data/unet-dataset/images/', '../data/unet-dataset/masks/', '../data/real/binary-dataset/no-crizzling/', model, transform, torch.device("cuda" if torch.cuda.is_available() else "cpu"))

# Funzione per quantificare i cracks
def quantify_cracks(predicted_mask):
    return torch.sum(predicted_mask > 0.5).item()

# Funzione per processare un'immagine singola
def process_single_image(image, model, transform, device):
    image_tensor = transform(image).unsqueeze(0).to(device)
    with torch.no_grad():
        predicted_mask = model(image_tensor)
    return predicted_mask

# Funzione per creare i risultati in markdown
def create_markdown_results(image_folder, mask_folder, no_crizzling_folder, model, transform, device):
    results = []
    total_images = 0

    # Process images with corresponding masks
    for image_filename, mask_filename in zip(sorted(os.listdir(image_folder)), sorted(os.listdir(mask_folder))):
        total_images += 1
        image_path = os.path.join(image_folder, image_filename).replace("\\", "/")
        mask_path = os.path.join(mask_folder, mask_filename).replace("\\", "/")
        try:
            original_image = Image.open(image_path).convert('L')
            original_image_np = np.array(original_image)
            
            predicted_mask = process_single_image(original_image, model, transform, device)
            crack_pixels = quantify_cracks(predicted_mask)

            results.append((image_path, mask_path, crack_pixels))
        except Exception as e:
            print(f"Failed to process {image_path}: {e}")

    # Process images without corresponding masks (no crizzling)
    for image_filename in sorted(os.listdir(no_crizzling_folder)):
        total_images += 1
        image_path = os.path.join(no_crizzling_folder, image_filename).replace("\\", "/")
        try:
            original_image = Image.open(image_path).convert('L')
            original_image_np = np.array(original_image)
            
            predicted_mask = process_single_image(original_image, model, transform, device)
            crack_pixels = quantify_cracks(predicted_mask)

            results.append((image_path, "black", crack_pixels))
        except Exception as e:
            print(f"Failed to process {image_path}: {e}")

    print(f"Processed {total_images} images.")

    # Sort results by crack pixels
    results.sort(key=lambda x: x[2])

    # Format results into a markdown table
    markdown_table = "| Image | Mask | Crack Pixels |\n"
    markdown_table += "|-------|------|--------------|\n"

    for image_path, mask_path, crack_pixels in results:
        if mask_path == "black":
            markdown_table += f"| ![image]({image_path}) | black | {crack_pixels} |\n"
        else:
            markdown_table += f"| ![image]({image_path}) | ![mask]({mask_path}) | {crack_pixels} |\n"

    # Print markdown table
    print("\nMarkdown Table:")
    print(markdown_table)

    markdown_file = 'mask_results.md'

    # Write the markdown table to the file
    with open(markdown_file, 'w') as f:
        f.write(markdown_table)

    print(f"Markdown table saved to '{markdown_file}'")
    return results


def train_model(model, train_loader, val_loader, criterion, optimizer, scheduler, num_epochs=100, patience=10):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    
    best_val_loss = float('inf')
    epochs_no_improve = 0
    early_stop = False

    for epoch in range(num_epochs):
        if early_stop:
            print("Early stopping")
            break
        
        model.train()
        train_loss = 0.0
        for images, masks in train_loader:
            images, masks = images.to(device), masks.to(device)

            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, masks)
            loss.backward()
            optimizer.step()

            train_loss += loss.item() * images.size(0)

        val_loss = 0.0
        model.eval()
        with torch.no_grad():
            for images, masks in val_loader:
                images, masks = images.to(device), masks.to(device)
                outputs = model(images)
                loss = criterion(outputs, masks)
                val_loss += loss.item() * images.size(0)

        train_loss /= len(train_loader.dataset)
        val_loss /= len(val_loader.dataset)

        print(f'Epoch {epoch+1}/{num_epochs}, Train Loss: {train_loss:.4f}, Val Loss: {val_loss:.4f}')

        # Step del scheduler
        scheduler.step(val_loss)

        # Check if early stopping should be applied
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            epochs_no_improve = 0
        else:
            epochs_no_improve += 1
            if epochs_no_improve == patience:
                early_stop = True


def main():
    root = tk.Tk()
    app = FolderPickerUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
