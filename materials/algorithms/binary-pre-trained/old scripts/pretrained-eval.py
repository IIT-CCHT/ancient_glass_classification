import torch
from torchvision import datasets, transforms
from torch.utils.data import DataLoader, random_split
import os
from PIL import Image
import time 
import copy

from torchvision import models
import torch.nn as nn
import torch.optim as optim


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
        # Definisci le trasformazioni per le immagini
    data_transforms = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])

    # Carica l'intero dataset
    data_dir = '../fake-binary-dataset/sure'
    full_dataset = datasets.ImageFolder(data_dir, transform=data_transforms)

    # Definisci la percentuale di divisione tra training e validation set
    train_percentage = 0.8
    train_size = int(train_percentage * len(full_dataset))
    val_size = len(full_dataset) - train_size

    # Dividi il dataset
    train_dataset, val_dataset = random_split(full_dataset, [train_size, val_size])

    # Crea DataLoader per training e validation set
    batch_size = 32
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=4)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=4)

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
    class_names = full_dataset.classes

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
    model = train_model(model, criterion, optimizer,dataloaders, device,dataset_sizes, num_epochs=7)

    # Salva il modello addestrato
    torch.save(model.state_dict(), 'model_crizzling_detection-fakedataset.pth')

    input_folder='../fake-data/'
    # Carica il modello salvato
    model = models.resnet18(pretrained=False)
    num_ftrs = model.fc.in_features
    model.fc = nn.Linear(num_ftrs, 2)  # 2 classi: crizzling e no-crizzling
    model.load_state_dict(torch.load('model_crizzling_detection-fakedataset.pth'))
    model = model.to(device)
    model.eval()

    # Initialize results list
    results = []

    # Iterate over images in the folder
    for filename in os.listdir(input_folder):
        print (filename)
        if filename.endswith('.jpg') or filename.endswith('.jpeg') or filename.endswith('.png'):
            image_path = os.path.join(input_folder, filename)
            prediction = predict(image_path,data_transforms,device,model,class_names)
            #print(f'La predizione per l\'immagine {image_path} è: {prediction}')
            results.append((image_path, prediction))

    # Format results into a markdown table
    markdown_table = "| Image | Class |\n"
    markdown_table += "|------|----|\n"
    for image_path,  prediction in results:
        markdown_table += f"| ![[{image_path}]] | {prediction} |\n"
    # Print markdown table
    #print("\nMarkdown Table:")
    #print(markdown_table)

    # Define the file path
    markdown_file = 'pretrained-binary-classifier-fakemodel-fakedata.md'

    # Write the markdown table to the file
    with open(markdown_file, 'w') as f:
        f.write(markdown_table)

    print(f"Markdown table saved to '{markdown_file}'")

if __name__ == '__main__':
    main()