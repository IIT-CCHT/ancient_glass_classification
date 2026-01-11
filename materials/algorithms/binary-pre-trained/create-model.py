import torch
from torchvision import datasets, transforms
from torch.utils.data import DataLoader, random_split, ConcatDataset
import os
from PIL import Image
import time 
import copy

from torchvision import models
import torch.nn as nn
import torch.optim as optim


def get_model_info(option):
    if option == 1:
        model_name = "RealGlasses.pth"
        input_folders = ["../binary-dataset/"]
    elif option == 2:
        model_name = "FakeGlasses.pth"
        input_folders = ["../fake-binary-dataset/"]
    elif option == 3:
        model_name = "HybridGlasses.pth"
        input_folders = ["../binary-dataset/","../fake-binary-dataset/"]
    else:
        raise ValueError("Invalid input!")
    
    return model_name, input_folders

# Funzione di addestramento del modello
def train_model(model, criterion, optimizer, dataloaders, device, dataset_sizes, num_epochs=25 ):
    since = time.time()

    best_model_wts = copy.deepcopy(model.state_dict())
    best_acc = 0.0

    for epoch in range(num_epochs):
        print(f'Epoch {epoch}/{num_epochs - 1}')
        print('-' * 10)

        for phase in ['train', 'val']:
            if phase == 'train':
                model.train()
            else:
                model.eval()

            running_loss = 0.0
            running_corrects = 0

            for inputs, labels in dataloaders[phase]:
                inputs = inputs.to(device)
                labels = labels.to(device)

                optimizer.zero_grad()

                with torch.set_grad_enabled(phase == 'train'):
                    outputs = model(inputs)
                    _, preds = torch.max(outputs, 1)
                    loss = criterion(outputs, labels)

                    if phase == 'train':
                        loss.backward()
                        optimizer.step()

                running_loss += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == labels.data)

            epoch_loss = running_loss / dataset_sizes[phase]
            epoch_acc = running_corrects.double() / dataset_sizes[phase]

            print(f'{phase} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')

            if phase == 'val' and epoch_acc > best_acc:
                best_acc = epoch_acc
                best_model_wts = copy.deepcopy(model.state_dict())

        print()

    time_elapsed = time.time() - since
    print(f'Training complete in {time_elapsed // 60:.0f}m {time_elapsed % 60:.0f}s')
    print(f'Best val Acc: {best_acc:.4f}')

    model.load_state_dict(best_model_wts)
    return model

# Definisci la funzione per caricare e preprocessare un'immagine
def load_image(image_path, data_transforms):
    image = Image.open(image_path).convert('RGB')
    image = data_transforms(image).unsqueeze(0)  # Aggiungi una dimensione batch
    return image

# Funzione per fare predizioni su una nuova immagine
def predict(image_path,data_transforms,device,model,class_names):
    image = load_image(image_path,data_transforms).to(device)
    with torch.no_grad():
        outputs = model(image)
        _, preds = torch.max(outputs, 1)
    return class_names[preds[0]]




def main():
    print ("1: real - 2: fake - 3: hybrid")
    model_input = int(input("Model: "))

    model_name, data_dirs = get_model_info(model_input)

    num_epochs = int(input("Epochs: "))
    

    # Definisci le trasformazioni per le immagini
    data_transforms = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])


    # Create an ImageFolder dataset for each directory
    datasets_list = [datasets.ImageFolder(data_folder, transform=data_transforms) for data_folder in data_dirs]

    # Carica l'intero dataset
    #full_dataset = datasets.ImageFolder(data_dir, transform=data_transforms)
    # Combine the datasets
    full_dataset = ConcatDataset(datasets_list)

    # Definisci la percentuale di divisione tra training e validation set
    train_percentage = 0.8
    train_size = int(train_percentage * len(full_dataset))
    val_size = len(full_dataset) - train_size

    # Dividi il dataset
    train_dataset, val_dataset = random_split(full_dataset, [train_size, val_size])

    # Crea DataLoader per training e validation set
    batch_size = 32
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=4)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=True, num_workers=4)

    # Per comodità, crea un dizionario con i DataLoader
    dataloaders = {
        'train': train_loader,
        'val': val_loader
    }

    # Ottieni le dimensioni dei dataset
    dataset_sizes = {
        'train': len(train_dataset),
        'val': len(val_dataset)
    }

    # Ottenere i nomi delle classi
    class_names = datasets_list[0].classes

    # Definisci il dispositivo (GPU o CPU)
    if torch.cuda.is_available():
        device = torch.device("cuda:0")
        print ("------CUDA-----")
    else:
        device = torch.device("cpu")
        print ("------CPU-----")

    # Carica un modello preaddestrato e modifica l'ultimo strato per il tuo problema
    model = models.resnet18(pretrained=True)
    num_ftrs = model.fc.in_features
    model.fc = nn.Linear(num_ftrs, 2)  # 2 classi: crizzling e no-crizzling

    # Sposta il modello sul dispositivo scelto
    model = model.to(device)

    # Definisci la funzione di perdita e l'ottimizzatore
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.SGD(model.parameters(), lr=0.001, momentum=0.9)

    # Addestra il modello
    model = train_model(model, criterion, optimizer,dataloaders, device,dataset_sizes, num_epochs)

    # Salva il modello addestrato
    torch.save(model.state_dict(), "models/"+model_name)

if __name__ == '__main__':
    main()