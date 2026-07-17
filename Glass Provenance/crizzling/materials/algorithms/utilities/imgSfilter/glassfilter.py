import cv2
import numpy as np
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk

# Variabili globali
image = None
original_image = None
adjusted_image = None
brightness1, contrast1 = 12, 102  # Primo filtro
brightness2, contrast2 = 0, 100   # Secondo filtro (default neutro)
zoom_factor = 1.0  # Zoom iniziale

# Funzione per caricare un'immagine
def load_image():
    global image, original_image, adjusted_image, zoom_factor
    file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png;*.jpg;*.jpeg")])
    if not file_path:
        return

    # Carica e converte in RGB
    image = cv2.imread(file_path)
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    original_image = image.copy()
    adjusted_image = image.copy()
    
    zoom_factor = 1.0  # Reset zoom quando si carica una nuova immagine
    apply_filters()

# Funzione per applicare i filtri
def apply_filters():
    global image, adjusted_image, brightness1, contrast1, brightness2, contrast2
    
    if image is None:
        return
    
    modified = original_image.copy()

    # Applica primo filtro se attivo
    if toggle_filter1.get():
        alpha1 = contrast1 / 127.0 + 1
        beta1 = brightness1 - 50
        modified = cv2.convertScaleAbs(modified, alpha=alpha1, beta=beta1)

    # Applica secondo filtro se attivo
    if toggle_filter2.get():
        alpha2 = contrast2 / 127.0 + 1
        beta2 = brightness2 - 50
        modified = cv2.convertScaleAbs(modified, alpha=alpha2, beta=beta2)

    # Applica terzo filtro (solo canale verde in scala di grigi) se attivo
    if toggle_filter3.get():
        green_channel = modified[:, :, 1]  # Estrai solo il canale verde
        modified = np.stack([green_channel] * 3, axis=-1)  # Converti in scala di grigi RGB

    adjusted_image = modified.copy()
    update_display()

# Funzione per aggiornare la visualizzazione
def update_display():
    global adjusted_image, zoom_factor
    
    if image is None:
        return

    # Scegli se mostrare immagine originale o modificata
    display_image = adjusted_image if toggle_var.get() else original_image

    # Applica lo zoom
    height, width = display_image.shape[:2]
    new_size = (int(width * zoom_factor), int(height * zoom_factor))
    resized_image = cv2.resize(display_image, new_size, interpolation=cv2.INTER_LINEAR)

    # Converti in formato compatibile con Tkinter
    img = Image.fromarray(resized_image)
    img = ImageTk.PhotoImage(img)

    # Aggiorna la label con l'immagine
    image_label.config(image=img)
    image_label.image = img

# Funzione per gestire lo zoom con la rotellina del mouse
def zoom(event):
    global zoom_factor
    if event.delta > 0:
        zoom_factor *= 1.1  # Zoom in
    else:
        zoom_factor /= 1.1  # Zoom out
    update_display()

# Funzioni per aggiornare i parametri dagli slider
def update_brightness1(val):
    global brightness1
    brightness1 = int(val)
    apply_filters()

def update_contrast1(val):
    global contrast1
    contrast1 = int(val)
    apply_filters()

def update_brightness2(val):
    global brightness2
    brightness2 = int(val)
    apply_filters()

def update_contrast2(val):
    global contrast2
    contrast2 = int(val)
    apply_filters()

# Funzioni per i toggle dei filtri
def toggle_filter1_func():
    apply_filters()

def toggle_filter2_func():
    apply_filters()

def toggle_filter3_func():
    apply_filters()

def toggle_display():
    update_display()

# Creazione della GUI con Tkinter
root = tk.Tk()
root.title("Editor Brightness & Contrast")

# Bottone per caricare immagine
load_button = tk.Button(root, text="Carica Immagine", command=load_image)
load_button.pack()

# Label per visualizzare l'immagine
image_label = tk.Label(root)
image_label.pack()
image_label.bind("<MouseWheel>", zoom)  # Associa lo zoom alla rotellina del mouse

# **PRIMO FILTRO**
tk.Label(root, text="Filtro 1: Brightness & Contrast").pack()
brightness_slider1 = tk.Scale(root, from_=0, to=100, label="Brightness", orient="horizontal", command=update_brightness1)
brightness_slider1.set(brightness1)
brightness_slider1.pack()

contrast_slider1 = tk.Scale(root, from_=50, to=150, label="Contrast", orient="horizontal", command=update_contrast1)
contrast_slider1.set(contrast1)
contrast_slider1.pack()

toggle_filter1 = tk.BooleanVar(value=True)
toggle_button1 = tk.Checkbutton(root, text="Attiva Filtro 1", variable=toggle_filter1, command=toggle_filter1_func)
toggle_button1.pack()

# **SECONDO FILTRO**
tk.Label(root, text="Filtro 2: Brightness & Contrast").pack()
brightness_slider2 = tk.Scale(root, from_=0, to=100, label="Brightness", orient="horizontal", command=update_brightness2)
brightness_slider2.set(brightness2)
brightness_slider2.pack()

contrast_slider2 = tk.Scale(root, from_=50, to=150, label="Contrast", orient="horizontal", command=update_contrast2)
contrast_slider2.set(contrast2)
contrast_slider2.pack()

toggle_filter2 = tk.BooleanVar(value=True)
toggle_button2 = tk.Checkbutton(root, text="Attiva Filtro 2", variable=toggle_filter2, command=toggle_filter2_func)
toggle_button2.pack()

# **TERZO FILTRO (Solo Canale Verde in Grayscale)**
tk.Label(root, text="Filtro 3: Mostra solo il Canale Verde (G) in Grayscale").pack()
toggle_filter3 = tk.BooleanVar(value=False)
toggle_button3 = tk.Checkbutton(root, text="Attiva Filtro Verde in Scala di Grigi", variable=toggle_filter3, command=toggle_filter3_func)
toggle_button3.pack()

# Toggle per mostrare/nascondere il filtro finale
toggle_var = tk.BooleanVar(value=True)
toggle_display_button = tk.Checkbutton(root, text="Mostra Filtro", variable=toggle_var, command=toggle_display)
toggle_display_button.pack()

# Avvia la GUI
root.mainloop()
