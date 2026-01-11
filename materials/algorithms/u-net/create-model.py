import torch
import torch.optim as optim
from torch.utils.data import DataLoader
from crackdataset import CrackDataset
from torchvision import transforms
from unet import UNet
import torch.nn as nn
import json
from tkinter import filedialog, messagebox


def load_list():
        file_path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json"), ("All files", "*.*")])
        if file_path:
            try:
                with open(file_path, 'r') as file:
                    return json.load(file)
                    
            except Exception as e:
                messagebox.showerror("Load Error", f"An error occurred while loading the folder list: {e}")



    
image_dirs = load_list()

# Generate mask directories list by replacing the prefix and suffix
mask_dirs = [dir.replace("../data/", "../integrative-data/masks/") for dir in image_dirs]
print ("image dirs:")
print (image_dirs)
print ("mask dirs");
print (mask_dirs)
# Trasformazione delle immagini
transform = transforms.Compose([
    transforms.Resize((256, 256)),
    transforms.ToTensor()
])

train_dataset = CrackDataset(image_dirs, mask_dirs, transform=transform)
train_loader = DataLoader(train_dataset, batch_size=8, shuffle=True)

model = UNet(n_channels=3, n_classes=1).cuda()  # Usa cuda() se hai una GPU
criterion = nn.BCEWithLogitsLoss()
optimizer = optim.Adam(model.parameters(), lr=0.001)

# Ciclo di addestramento
for epoch in range(10):  # Numero di epoche
    model.train()
    running_loss = 0.0

    for inputs, masks in train_loader:
        print ("inputs.shape =" +str(inputs.shape))
        inputs, masks = inputs.cuda(), masks.cuda()  # Usa cuda() se hai una GPU
        optimizer.zero_grad()
        outputs = model(inputs)
        print ("outputs.shape =" +str(outputs.shape))
        loss = criterion(outputs, masks)
        loss.backward()
        optimizer.step()
        running_loss += loss.item()
    print(f'Epoch [{epoch + 1}], Loss: {running_loss / len(train_loader)}')

# Salva il modello addestrato
torch.save(model.state_dict(), 'u-net-model.pth')
