import tkinter as tk
from tkinter import filedialog, Scale, Label
import cv2
import numpy as np
import matplotlib.pyplot as plt

def apply_curve(image, a, b):
    # Create a lookup table
    lut = np.zeros((256, 1, 3), dtype=np.uint8)  # Corrected LUT shape for color images
    x = np.arange(256)
    s = 255 * (1 / (1 + np.exp(-a * (x - 255 * b))))
    for i in range(3):
        lut[:, 0, i] = np.clip(s, 0, 255).astype(np.uint8)
    return cv2.LUT(image, lut)

def open_image():
    root = tk.Tk()
    root.title("Image Curves Adjuster")

    def update_image(a, b):
        if 'image' in locals() or 'image' in globals():
            a_val = float(a_scale.get())
            b_val = float(b_scale.get())
            curved_image = apply_curve(image, a_val, b_val)
            plt.imshow(cv2.cvtColor(curved_image, cv2.COLOR_BGR2RGB))
            plt.axis('off')
            plt.draw()

    # File selection
    def load_image():
        file_path = filedialog.askopenfilename()
        if file_path:
            global image
            image = cv2.imread(file_path)
            if image is not None:
                update_image(a_scale.get(), b_scale.get())
            else:
                print("Error: Image could not be read.")
        else:
            print("No file selected.")

    # Sliders
    a_scale = Scale(root, from_=0.01, to=1.0, resolution=0.01, orient=tk.HORIZONTAL, label="Steepness")
    a_scale.set(0.05)  # default value
    a_scale.pack(fill=tk.X, expand=True)
    b_scale = Scale(root, from_=0.0, to=1.0, resolution=0.01, orient=tk.HORIZONTAL, label="Midpoint")
    b_scale.set(0.33)  # default value
    b_scale.pack(fill=tk.X, expand=True)

    # Buttons
    file_button = tk.Button(root, text="Load Image", command=load_image)
    file_button.pack(fill=tk.X, expand=True)
    update_button = tk.Button(root, text="Update Image", command=lambda: update_image(a_scale.get(), b_scale.get()))
    update_button.pack(fill=tk.X, expand=True)

    plt.figure(figsize=(6, 4))
    plt.show(block=False)

    root.mainloop()

if __name__ == "__main__":
    open_image()
