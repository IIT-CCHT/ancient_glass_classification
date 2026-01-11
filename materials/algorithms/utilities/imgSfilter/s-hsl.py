import tkinter as tk
from tkinter import filedialog, Scale, Label
import cv2
import numpy as np
import matplotlib.pyplot as plt

def apply_curve(image, a, b):
    # Create a lookup table for curve adjustment
    lut = np.zeros((256, 1, 3), dtype=np.uint8)
    x = np.arange(256)
    s = 255 * (1 / (1 + np.exp(-a * (x - 255 * b))))
    for i in range(3):
        lut[:, 0, i] = np.clip(s, 0, 255).astype(np.uint8)
    return cv2.LUT(image, lut)

def adjust_saturation(image, saturation_factor):
    hsv_image = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    hsv_image[:, :, 1] = cv2.multiply(hsv_image[:, :, 1], saturation_factor)
    return cv2.cvtColor(hsv_image, cv2.COLOR_HSV2BGR)

def adjust_lightness(image, lightness_factor):
    hsv_image = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    hsv_image[:, :, 2] = cv2.multiply(hsv_image[:, :, 2], lightness_factor)
    return cv2.cvtColor(hsv_image, cv2.COLOR_HSV2BGR)

def open_image():
    root = tk.Tk()
    root.title("Image Curves Adjuster")
    global original_image
    original_image = None

    def update_image():
        if original_image is not None:
            processed_image = original_image.copy()
            a_val = float(a_scale.get())
            b_val = float(b_scale.get())
            s_val = float(s_scale.get())
            l_val = float(l_scale.get())
            processed_image = apply_curve(processed_image, a_val, b_val)
            processed_image = adjust_saturation(processed_image, s_val)
            processed_image = adjust_lightness(processed_image, l_val)
            plt.imshow(cv2.cvtColor(processed_image, cv2.COLOR_BGR2RGB))
            plt.axis('off')
            plt.draw()

    # File selection
    def load_image():
        file_path = filedialog.askopenfilename()
        if file_path:
            global original_image
            original_image = cv2.imread(file_path)
            if original_image is not None:
                update_image()
            else:
                print("Error: Image could not be read.")
        else:
            print("No file selected.")

    # Sliders
    a_scale = Scale(root, from_=0.01, to=1.0, resolution=0.01, orient=tk.HORIZONTAL, label="Steepness")
    a_scale.set(0.8)  # default value
    a_scale.pack(fill=tk.X, expand=True)
    b_scale = Scale(root, from_=0.0, to=1.0, resolution=0.01, orient=tk.HORIZONTAL, label="Midpoint")
    b_scale.set(0.34)  # default value
    b_scale.pack(fill=tk.X, expand=True)
    s_scale = Scale(root, from_=0.1, to=2.0, resolution=0.1, orient=tk.HORIZONTAL, label="Saturation Factor")
    s_scale.set(0.4)  # default value
    s_scale.pack(fill=tk.X, expand=True)
    l_scale = Scale(root, from_=0.1, to=2.0, resolution=0.1, orient=tk.HORIZONTAL, label="Lightness Factor")
    l_scale.set(1.0)  # default value
    l_scale.pack(fill=tk.X, expand=True)

    # Buttons
    file_button = tk.Button(root, text="Load Image", command=load_image)
    file_button.pack(fill=tk.X, expand=True)
    update_button = tk.Button(root, text="Update Image", command=update_image)
    update_button.pack(fill=tk.X, expand=True)

    plt.figure(figsize=(6, 4))
    plt.show(block=False)

    root.mainloop()

if __name__ == "__main__":
    open_image()
