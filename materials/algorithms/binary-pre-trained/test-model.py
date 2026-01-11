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


def get_model_info(option):
    if option == 1:
        model_name = "RealGlasses.pth"
    elif option == 2:
        model_name = "FakeGlasses.pth"
    elif option == 3:
        model_name = "HybridGlasses.pth"
    else:
        raise ValueError("Invalid input!")
    
    return model_name

def get_test_info(model,option):
    if option == 1:
        test_dir = "../binary-dataset/crizzling"
        output_file = "output/real_crizzling_"+model+".md"
        expected_class="crizzling"
    elif option == 2:
        test_dir = "../binary-dataset/no-crizzling"
        output_file = "output/real_no_crizzling_"+model+".md"
        expected_class="no-crizzling"
    elif option == 3:
        test_dir = "../fake-binary-dataset/sure/crizzling"
        output_file = "output/fake_crizzling_"+model+".md"
        expected_class="crizzling"
    elif option == 4:
        test_dir = "../fake-binary-dataset/sure/no-crizzling"
        output_file = "output/fake_no_crizzling_"+model+".md"
        expected_class="no-crizzling"
    else:
        raise ValueError("Invalid input!"+str(option))
    
    return test_dir, output_file, expected_class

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

    print ("1: real - 2: fake - 3: hybrid")
    model_input = int(input("Model: "))

    model_name = get_model_info(model_input)

    print ("1: real crizzling - 2: real no crizzling - 3: fake crizzling - 4: fake no crizzling")
    test_input = int(input("Test: "))

    test_dir, output_file, expected_class = get_test_info(model_name, test_input)


    # Definisci il dispositivo (GPU o CPU)
    if torch.cuda.is_available():
        device = torch.device("cuda:0")
        print ("------CUDA-----")
    else:
        device = torch.device("cpu")
        print ("------CPU-----")

    # Carica il modello salvato
    model = models.resnet18(pretrained=False)
    num_ftrs = model.fc.in_features
    model.fc = nn.Linear(num_ftrs, 2)  # 2 classi: crizzling e no-crizzling
    model.load_state_dict(torch.load("models/"+model_name))
    model = model.to(device)
    model.eval()

    # Initialize results list
    results = []
    countSuccess= 0
    # Iterate over images in the folder
    for filename in os.listdir(test_dir):
        print (filename)
        if filename.endswith('.jpg') or filename.endswith('.jpeg') or filename.endswith('.png'):
            image_path = os.path.join(test_dir, filename)
            prediction = predict(image_path,data_transforms,device,model,["crizzling","no-crizzling"])
            if prediction == expected_class:
                countSuccess=countSuccess+1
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
    countDir = len(os.listdir(test_dir))
    reliability = countSuccess / countDir

    print("Affidabilità :"+ str(reliability))
    # Define the file path
    markdown_file = output_file

    # Write the markdown table to the file
    with open(markdown_file, 'w') as f:
        f.write(markdown_table)

    print(f"Markdown table saved to '{markdown_file}'")

if __name__ == '__main__':
    main()