import torch

from torchvision import transforms
from PIL import Image
import numpy as np
import cv2
import os
from unet import UNet
from folder_selector import select_folders


def create_markdown_file(markdown_file,results_sorted):
    # Format results into a markdown table
    markdown_table = "| Image | Mask | Cracks |\n"
    markdown_table += "|-------|----|----|\n"
    for image_path,  mask_filename, cracks_count in results_sorted:
        markdown_table += f"| ![[{image_path} ]] | ![[{mask_filename} ]] | {cracks_count} |\n"

    # Print markdown table
    print("\nMarkdown Table:")
    print(markdown_table)

    # Write the markdown table to the file
    with open(markdown_file, 'w') as f:
        f.write(markdown_table)

    print(f"Markdown table saved to '{markdown_file}'")

def count_cracks(output, threshold=0.5):
    output = torch.sigmoid(output)
    output = output.squeeze().cpu().numpy()
    output = (output > threshold).astype(np.uint8)
    num_labels, labels_im = cv2.connectedComponents(output)
    return num_labels - 1  # Sottrai 1 per escludere il background

def load_image(image_path, transform):
    image = Image.open(image_path).convert("RGB")
    image_tensor = transform(image).unsqueeze(0)  # Add a batch dimension
    # Move the tensor to the same device as the model
    device = next(model.parameters()).device
    return image_tensor.to(device)

def analyze_images(image_folder, model, transform, output_file):
    model.eval()
    with open(output_file, 'w') as f:
        for image_name in os.listdir(image_folder):
            if image_name.endswith(('.png', '.jpg', '.jpeg')):
                image_path = os.path.join(image_folder, image_name)
                image = load_image(image_path, transform)
                with torch.no_grad():
                    output = model(image)
                    num_cracks = count_cracks(output)
                    f.write(f'{image_path}, {num_cracks}\n')

# Parametri di configurazione
image_folder = "../data/"
# Define the file path
markdown_file = 'results-real-images.md'


# Trasformazione delle immagini
transform = transforms.Compose([
    transforms.Resize((256, 256)),
    transforms.ToTensor()
])

def convert_to_relative(base_path, absolute_paths):
    relative_paths = []
    for path in absolute_paths:
        relative_path = os.path.relpath(path, base_path)
        relative_path = relative_path.replace('\\', '/')
        relative_paths.append(relative_path)
    return relative_paths

# Caricamento del modello pre-addestrato
model = UNet(n_channels=3, n_classes=1)
model.load_state_dict(torch.load('u-net-model.pth'))
model = model.cuda()  # Se usi una GPU


input_folder = "../data/"
mask_dir = "../integrative-data/masks/"

# List of folders to iterate over
folders = []
print("Starting folder selection...")
folders = select_folders(default_folder=input_folder)
print("Folder selection completed.")
print("Selected folders:", folders)

script_dir = os.path.dirname(os.path.abspath(__file__))
relative_paths = convert_to_relative(script_dir, folders)

# Initialize results list
results = []

# Iterate over each folder in the list
for folder in relative_paths:
    print (folder)
    for root, dirs, files in os.walk(folder):
        
        for filename in files:
            if filename.endswith('.jpg') or filename.endswith('.jpeg') or filename.endswith('.png'):
                image_path = root+"/"+ filename
                image = load_image(image_path, transform)
                relative_path = os.path.relpath(image_path, input_folder)
                relative_path = relative_path.replace('\\', '/')
                mask_path = mask_dir+ relative_path
                with torch.no_grad():
                    output = model(image)
                    num_cracks = count_cracks(output)
                    results.append((image_path,  mask_path, num_cracks))

# Sort results by intersection count in descending order
results_sorted = sorted(results, key=lambda x: x[2], reverse=False)

create_markdown_file(markdown_file,results_sorted)