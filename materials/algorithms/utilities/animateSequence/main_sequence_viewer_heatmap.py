import os
import cv2
import torch
import numpy as np
from tkinter import Tk, Frame, Canvas, Scrollbar, filedialog, Label, Button
from tkinter.ttk import Notebook
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from sequenceSelection import get_oldest_images
from display_sequence_tab import display_sequence_grid
from utils import resize_with_aspect_ratio
from animation_controls import AnimationControls
from heatmap import generate_heatmap, UNet  # Import heatmap-related functions
from torchvision import transforms

def equalize_green_channel(image_path):
    img = cv2.imread(image_path)
    green_channel = img[:, :, 1]  # Extract green channel
    equalized_green = cv2.equalizeHist(green_channel)  # Equalize histogram
    return equalized_green

# Initialize main window
root = Tk()
root.title("Sequence Viewer")
root.geometry("1366x732")

# Folder selection dialog
parent_folder_path = filedialog.askdirectory(title="Select Parent Folder")

# Set up left panel for sequence selection
left_frame = Frame(root, width=310, bg="lightblue")
left_frame.pack_propagate(False)
left_frame.pack(side="left", fill="y")

# Canvas for scrollable sequence grid in left panel
canvas_left = Canvas(left_frame, bg="white")
scrollbar_left = Scrollbar(left_frame, orient="vertical", command=canvas_left.yview)
canvas_left.configure(yscrollcommand=scrollbar_left.set)
scrollbar_left.pack(side="right", fill="y")
canvas_left.pack(side="left", fill="both", expand=True)
scroll_frame = Frame(canvas_left)
canvas_left.create_window((0, 0), window=scroll_frame, anchor="nw")

folders = sorted([os.path.join(parent_folder_path, d) for d in os.listdir(parent_folder_path) if os.path.isdir(os.path.join(parent_folder_path, d))])
folder_sequences = [get_oldest_images(folder) for folder in folders]

def show_folder_grid():
    for widget in scroll_frame.winfo_children():
        widget.destroy()
    
    for folder_idx, folder in enumerate(folders):
        sequences = folder_sequences[folder_idx]
        if not sequences:
            continue
        first_images = [sequence[0] for sequence in sequences]
        row_frame = Frame(scroll_frame)
        row_frame.pack(fill="x", pady=10)
        folder_name_label = Label(row_frame, text=os.path.basename(folder), font=("Arial", 12))
        folder_name_label.pack(side="left", padx=5)

        for image_path in first_images:
            img = Image.open(image_path)
            img = resize_with_aspect_ratio(img, 50)
            img_tk = ImageTk.PhotoImage(img)
            label = Label(row_frame, image=img_tk)
            label.image = img_tk
            label.pack(side="left", padx=5, pady=5)
            label.bind("<Button-1>", lambda e, idx=folder_idx, path=image_path: load_sequence(idx, path))

    scroll_frame.update_idletasks()
    canvas_left.config(scrollregion=canvas_left.bbox("all"))

# Function to load sequence and display heatmap
def load_sequence(folder_idx, img_path):
    sequence = next(seq for seq in folder_sequences[folder_idx] if seq[0] == img_path)
    display_sequence_grid(sequence, tab1)
    animation_controls.load_sequence(sequence)
    
    # Process image for heatmap
    generate_crack_heatmap(img_path)

# Setup right panel with tabs
right_frame = Frame(root)
right_frame.pack(side="right", fill="both", expand=True)
notebook = Notebook(right_frame)
notebook.pack(fill="both", expand=True)

tab1 = Frame(notebook)
notebook.add(tab1, text="Sequence Display")

tab2 = Frame(notebook)
notebook.add(tab2, text="Sequence Animation")

# New tab for heatmap visualization
tab3 = Frame(notebook)
notebook.add(tab3, text="Crack Heatmap")
heatmap_label = Label(tab3, text="Select an image to generate the heatmap")
heatmap_label.pack()

animation_controls = AnimationControls(tab2)

# Load trained model
model = UNet(n_channels=1, n_classes=1)
model.load_state_dict(torch.load("unet_crizzling_model2.0.pth", map_location=torch.device("cpu")))
model.eval()
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)
transform = transforms.Compose([transforms.ToTensor()])

def generate_crack_heatmap(image_path):
    equalized_img = equalize_green_channel(image_path)  # Apply green channel equalization
    temp_path = "temp_equalized.png"
    cv2.imwrite(temp_path, equalized_img)
    
    # Generate heatmap from the processed image
    generate_heatmap(temp_path, model, 32, transform, device)
    heatmap_path = temp_path.replace(".png", "_heatmap2.0.png")
    
    if os.path.exists(heatmap_path):
        img = Image.open(heatmap_path)
        img_tk = ImageTk.PhotoImage(img)
        heatmap_label.configure(image=img_tk, text="")
        heatmap_label.image = img_tk  # Keep reference to avoid garbage collection
    else:
        heatmap_label.configure(text="Failed to generate heatmap")

show_folder_grid()
root.mainloop()
