import cv2
import numpy as np
from matplotlib import pyplot as plt
from tkinter import Tk, filedialog

def select_image():
    # Open file picker dialog
    Tk().withdraw()  # Hide root window
    file_path = filedialog.askopenfilename(title='Select an image', filetypes=[('Image Files', '*.png;*.jpg;*.jpeg;*.bmp')])
    return file_path

def equalize_green_channel(image_path, output_path=None):
    # Load the image
    img = cv2.imread(image_path)
    
    # Extract the green channel
    green_channel = img[:, :, 1]
    
    # Convert to grayscale (already grayscale since it's a single channel)
    gray_green = green_channel.copy()
    
    # Equalize the grayscale green channel
    equalized_green = cv2.equalizeHist(gray_green)
    
    # Show results
    plt.figure(figsize=(10,5))
    plt.subplot(1,2,1), plt.imshow(gray_green, cmap='gray'), plt.title('Original Green Channel')
    plt.subplot(1,2,2), plt.imshow(equalized_green, cmap='gray'), plt.title('Equalized Green Channel')
    plt.show()
    
    # Save if output path is provided
    if output_path:
        cv2.imwrite(output_path, equalized_green)

# Example usage
image_path = select_image()
if image_path:
    equalize_green_channel(image_path)
