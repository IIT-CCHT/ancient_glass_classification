import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk
import torch.nn as nn
import numpy as np
from math import gcd
from torchvision import transforms
from tqdm import tqdm
import torch
import matplotlib.pyplot as plt
from heatmap import UNet
import time

def generate_heatmap(input_image, model, stride, transform, device):
    """Generate a heatmap overlay for the given input image, updating the progress bar."""
    input_image = input_image.convert('L')
    input_width, input_height = input_image.size
    image_np = np.array(input_image, dtype=np.float32) / 255.0

    heatmap = np.zeros((input_height, input_width), dtype=np.float32)
    weight_map = np.zeros((input_height, input_width), dtype=np.float32)

    window_size = 256
    total_steps = (input_height // stride) * (input_width // stride)
    progress_step = 100 / total_steps if total_steps > 0 else 0  # Per aggiornare la barra

    current_progress = 0
    progress_label.config(text="Detecting... 0%")  # Inizializza la barra
    app.update_idletasks()

    for y in tqdm(range(0, input_height, stride), desc="Processing rows"):
        for x in range(0, input_width, stride):
            x_end = min(x + window_size, input_width)
            y_end = min(y + window_size, input_height)
            x_start = x_end - window_size
            y_start = y_end - window_size

            if x_start < 0 or y_start < 0:
                continue  # Skip invalid regions

            window = image_np[y_start:y_end, x_start:x_end]
            window_tensor = transform(Image.fromarray((window * 255).astype(np.uint8))).unsqueeze(0).to(device)

            with torch.no_grad():
                predicted_mask = model(window_tensor).squeeze().cpu().numpy()

            heatmap[y_start:y_end, x_start:x_end] += predicted_mask
            weight_map[y_start:y_end, x_start:x_end] += 1.0

            # Update progress
            current_progress += progress_step
            progress_label.config(text=f"Detecting... {min(int(current_progress), 100)}%")
            app.update_idletasks()

    heatmap /= np.maximum(weight_map, 1)
    heatmap = np.nan_to_num(heatmap)

    inverted_heatmap = 1 - heatmap
    colormap = plt.get_cmap("RdYlGn")
    heatmap_color = colormap(inverted_heatmap)[:, :, :3]

    alpha_channel = np.clip(heatmap, 0, 1)
    heatmap_color = np.dstack((heatmap_color, alpha_channel))

    heatmap_color = np.uint8(heatmap_color * 255)
    final_image = Image.fromarray(heatmap_color, 'RGBA')

    progress_label.config(text="Done!")  # Messaggio finale
    return final_image

def load_and_resize_image():
    """Load an image and resize it to fit the left column, clearing previous selections."""
    file_path = filedialog.askopenfilename()
    if file_path:
        global original_image, displayed_image, photo_image, crizzling_values

        original_image = Image.open(file_path)

        # Resize to fit the left column while maintaining aspect ratio
        max_width = int(app.winfo_width() * 0.7)
        max_height = app.winfo_height()
        displayed_image = original_image.copy()
        displayed_image.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)

        # **Pulire completamente il canvas**
        canvas.delete("all")  # Rimuove tutto, inclusi rettangoli e vecchie immagini

        # **Aggiungere un background bianco per evitare residui**
        canvas.create_rectangle(0, 0, canvas.winfo_width(), canvas.winfo_height(), fill="white", outline="", tags="bg")

        # Convert and display the new image
        photo_image = ImageTk.PhotoImage(displayed_image)
        canvas.create_image(0, 0, image=photo_image, anchor='nw', tags="image")

        # **Azzerare la lista delle percentuali di crizzling**
        crizzling_values = []
        update_average_crizzling()  # Aggiornare la media per visualizzare "0.00%"

        # Aggiornare le etichette di stato
        status_label.config(text="Image loaded")
        instructions_label.config(text="Drag on the image to select an area.")

def start_selection(event):
    """Start rectangle selection from the nearest 70px multiple."""
    global start_x, start_y, rect

    # Convert screen coordinates to image coordinates
    scale_x = original_image.width / displayed_image.width
    scale_y = original_image.height / displayed_image.height
    img_x = int(event.x * scale_x)
    img_y = int(event.y * scale_y)

    # Snap selection start to the nearest multiple of 70
    start_x = round(img_x / 70) * 70
    start_y = round(img_y / 70) * 70

    # Convert back to canvas coordinates
    start_x_canvas = start_x / scale_x
    start_y_canvas = start_y / scale_y

    rect = canvas.create_rectangle(start_x_canvas, start_y_canvas, start_x_canvas, start_y_canvas, outline='red', width=2)


def expand_selection(event):
    """Expand the rectangle as the user drags the mouse, snapping to the nearest multiple of 70."""
    if rect:
        # Convert screen coordinates to image coordinates
        scale_x = original_image.width / displayed_image.width
        scale_y = original_image.height / displayed_image.height
        img_x = int(event.x * scale_x)
        img_y = int(event.y * scale_y)

        # Snap selection end to the nearest multiple of 70
        end_x = round(img_x / 70) * 70
        end_y = round(img_y / 70) * 70

        # Convert back to canvas coordinates
        end_x_canvas = end_x / scale_x
        end_y_canvas = end_y / scale_y

        canvas.coords(rect, start_x / scale_x, start_y / scale_y, end_x_canvas, end_y_canvas)

def finalize_selection(event):
    """Finalize the selection ensuring width and height are multiples of 70."""
    global cropped_image, cropped_photo

    if rect:
        x0, y0, x1, y1 = canvas.coords(rect)
        x0, x1 = sorted([x0, x1])
        y0, y1 = sorted([y0, y1])

        # Ensure minimum selection size
        if abs(x1 - x0) < 70 or abs(y1 - y0) < 70:
            status_label.config(text="Selection too small. Minimum size is 70x70 pixels.")
            canvas.delete(rect)  # Remove the rectangle if too small
            return

        # Convert coordinates to the original image scale
        scale_x = original_image.width / displayed_image.width
        scale_y = original_image.height / displayed_image.height
        x0, y0, x1, y1 = int(x0 * scale_x), int(y0 * scale_y), int(x1 * scale_x), int(y1 * scale_y)

        cropped_image = original_image.crop((x0, y0, x1, y1))

        stride = 70
        heatmap_image = generate_heatmap(cropped_image, model, stride, transform, device)

        # Overlay heatmap while preserving colors
        overlayed_image = overlay_heatmap_preserving_colors(cropped_image, heatmap_image)

        crizzling_percentage = compute_crizzling_percentage(heatmap_image)
        crizzling_values.append(crizzling_percentage)

        right_column_width = int(app.winfo_width() * 0.3) - 20
        overlayed_image.thumbnail((right_column_width, right_column_width), Image.Resampling.LANCZOS)

        cropped_photo = ImageTk.PhotoImage(overlayed_image)
        cropped_image_label.config(image=cropped_photo)
        cropped_image_label.image = cropped_photo

        status_label.config(text=f"Selection adjusted to {x1 - x0}x{y1 - y0}, stride={stride}")
        crizzling_label.config(text=f"Crizzling detected: {crizzling_percentage:.2f}%")

        # Display crizzling percentage inside the rectangle
        rect_center_x = (x0 + x1) / 2 / scale_x
        rect_center_y = (y0 + y1) / 2 / scale_y

        # **Creare un rettangolo semi-trasparente bianco**
        overlay_rect = canvas.create_rectangle(x0 / scale_x, y0 / scale_y, x1 / scale_x, y1 / scale_y,
                                               fill="white", outline="", stipple="gray25", tags="text_bg")

        # **Creare il testo con contorno nero**
        canvas.create_text(rect_center_x, rect_center_y, text=f"{crizzling_percentage:.2f}%",
                           fill="black", font=("Arial", 14, "bold"), tags="crizzling_text")
        canvas.create_text(rect_center_x - 1, rect_center_y - 1, text=f"{crizzling_percentage:.2f}%",
                           fill="red", font=("Arial", 14, "bold"), tags="crizzling_text")

        # Assicura che il testo sia sopra il rettangolo semi-trasparente
        
        canvas.tag_raise(overlay_rect)
        canvas.tag_raise("crizzling_text")
        # Update the average crizzling value
        update_average_crizzling()


def update_average_crizzling():
    """Aggiorna la media di tutti i crizzling rilevati finora."""
    if crizzling_values:
        avg_crizzling = sum(crizzling_values) / len(crizzling_values)
        average_crizzling_label.config(text=f"Average Crizzling: {avg_crizzling:.2f}%")


def overlay_heatmap_preserving_colors(original, heatmap):
    """Sovrappone la heatmap mantenendo i colori originali della selezione."""
    original = original.convert("RGBA")
    heatmap = heatmap.resize(original.size).convert("RGBA")

    original_np = np.array(original)
    heatmap_np = np.array(heatmap)

    alpha = heatmap_np[:, :, 3] / 255.0
    blended_np = (1 - alpha[..., None]) * original_np + alpha[..., None] * heatmap_np

    blended_np = blended_np.astype(np.uint8)
    blended = Image.fromarray(blended_np, "RGBA")
    return blended


def compute_crizzling_percentage(heatmap_image):
    """Compute the percentage of pixels affected by crizzling in the heatmap."""
    heatmap_np = np.array(heatmap_image.convert('L'))
    total_pixels = heatmap_np.size
    crizzling_pixels = np.sum(heatmap_np > 128)
    return (crizzling_pixels / total_pixels) * 100 if total_pixels > 0 else 0




def progress_bar(seconds):
    """Simulate an ASCII progress bar for a given number of seconds."""
    bar_length = 20  # Length of the ASCII progress bar
    for i in range(bar_length + 1):
        percent = int((i / bar_length) * 100)
        progress = "#" * i + "-" * (bar_length - i)
        status_label.config(text=f"Elaborazione in corso... [{progress}] {percent}%")
        app.update_idletasks()  # Force UI update
        time.sleep(seconds / bar_length)  # Delay per step

crizzling_values = []
# Create main application window
app = tk.Tk()
app.title("Image Viewer")
app.state('zoomed')  # Maximize but keep top bar

# Configure grid layout
app.columnconfigure(0, weight=7)  # 70% width for left column
app.columnconfigure(1, weight=3)  # 30% width for right column
app.rowconfigure(0, weight=1)

# Create canvas for image display and selection
canvas = tk.Canvas(app, cursor="cross")
canvas.grid(column=0, row=0, sticky='nsew', padx=20, pady=20)

# Bind mouse events for selection
canvas.bind("<ButtonPress-1>", start_selection)
canvas.bind("<B1-Motion>", expand_selection)
canvas.bind("<ButtonRelease-1>", finalize_selection)

# UI elements in the right column
right_column_frame = tk.Frame(app)
right_column_frame.grid(column=1, row=0, sticky='nsew', padx=10, pady=10)

load_button = tk.Button(right_column_frame, text="Load Image", command=load_and_resize_image)
load_button.pack(anchor="nw", pady=5)

status_label = tk.Label(right_column_frame, text="")
status_label.pack(anchor="nw", pady=5)

instructions_label = tk.Label(right_column_frame, text="")
instructions_label.pack(anchor="nw", pady=5)

cropped_image_label = tk.Label(right_column_frame)
cropped_image_label.pack(anchor="nw", pady=10)

crizzling_label = tk.Label(right_column_frame, text="", font=("Arial", 12))
crizzling_label.pack(anchor="nw", pady=5)

progress_label = tk.Label(right_column_frame, text="", font=("Arial", 12))
progress_label.pack(anchor="nw", pady=5)

average_crizzling_label = tk.Label(right_column_frame, text="Average Crizzling: 0.00%", font=("Arial", 18))
average_crizzling_label.pack(anchor="nw", pady=5)
# Load trained model
model = UNet(n_channels=1, n_classes=1)
model.load_state_dict(torch.load("unet_crizzling_model2.0.pth", map_location=torch.device('cpu')))  # Ensure CPU compatibility if no GPU
model.eval()

# Set device
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)

transform = transforms.Compose([
    transforms.ToTensor()
    ])
app.mainloop()
