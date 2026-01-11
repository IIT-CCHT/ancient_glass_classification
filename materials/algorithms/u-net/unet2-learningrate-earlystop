import os
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
from sklearn.model_selection import train_test_split
from PIL import Image

# Constants
IMAGE_SIZE = (256, 256)  # Ensure this is divisible by 16 for typical U-Net architectures

# Definizione del dataset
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

# Funzione per caricare le immagini
def load_images_from_directory(directory, size=IMAGE_SIZE):
    images = []
    for filename in os.listdir(directory):
        img = Image.open(os.path.join(directory, filename)).convert('L')
        img = img.resize(size)
        images.append(np.array(img))
    return images

# Carica immagini e maschere
image_dir = '../data/unet-dataset/images/'
mask_dir = '../data/unet-dataset/masks/'
no_crizzling_folder = '../data/real/binary-dataset/no-crizzling/'

images = load_images_from_directory(image_dir)
masks = load_images_from_directory(mask_dir)

no_crizzling_images = load_images_from_directory(no_crizzling_folder)
no_crizzling_masks = [np.zeros_like(img) for img in no_crizzling_images]  # Create black masks

# Normalizza le immagini e convertili a float32
images = np.array(images, dtype=np.float32) / 255.0
masks = np.array(masks, dtype=np.float32) / 255.0
no_crizzling_images = np.array(no_crizzling_images, dtype=np.float32) / 255.0
no_crizzling_masks = np.array(no_crizzling_masks, dtype=np.float32) / 255.0

# Combine crizzling and no-crizzling images and masks
all_images = np.concatenate((images, no_crizzling_images), axis=0)
all_masks = np.concatenate((masks, no_crizzling_masks), axis=0)

# Dividi il dataset in training e validation
X_train, X_val, y_train, y_val = train_test_split(all_images, all_masks, test_size=0.2, random_state=42)

# Trasformazioni per PyTorch
transform = transforms.Compose([
    transforms.ToTensor()
])

# Crea i dataloader
train_dataset = CrackDataset(X_train, y_train, transform=transform)
val_dataset = CrackDataset(X_val, y_val, transform=transform)

train_loader = DataLoader(train_dataset, batch_size=16, shuffle=True)
val_loader = DataLoader(val_dataset, batch_size=16, shuffle=False)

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

# Crea il modello, definisci la perdita e l'ottimizzatore
model = UNet(n_channels=1, n_classes=1)
criterion = nn.BCEWithLogitsLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.1, patience=10, verbose=True)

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

# Addestra il modello e salvalo
train_model(model, train_loader, val_loader, criterion, optimizer, scheduler, num_epochs=100)
model_save_path = "unet_model2.pth"
torch.save(model.state_dict(), model_save_path)
print(f"Model saved to {model_save_path}")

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

# Define the image and mask folders
image_folder = '../data/unet-dataset/images/'
mask_folder = '../data/unet-dataset/masks/'
no_crizzling_folder = '../data/real/binary-dataset/no-crizzling/'

# Set up the model and transform
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)
model.eval()
transform = transforms.Compose([transforms.ToTensor()])


'''
# Load the model for inference
model_load_path = "unet_model.pth"
load_model(model, model_load_path, device)

# Create the markdown results
results = create_markdown_results(image_folder, mask_folder, no_crizzling_folder, model, transform, device)
'''