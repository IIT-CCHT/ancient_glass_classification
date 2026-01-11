import os
import shutil
from tkinter import Tk, filedialog
from PIL import Image, ImageOps

def select_folder():
    # Set up the root Tkinter window
    root = Tk()
    root.withdraw()  # Hide the main window
    folder_selected = filedialog.askdirectory()  # Open dialog to select folder
    return folder_selected

def process_images(source_folder):
    # Create a new folder for the processed images
    dest_folder = os.path.join(source_folder, "processed_images")
    if not os.path.exists(dest_folder):
        os.makedirs(dest_folder)
    
    # Iterate over all files in the source folder
    for filename in os.listdir(source_folder):
        if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif')):
            full_file_path = os.path.join(source_folder, filename)
            # Open the image
            with Image.open(full_file_path) as img:
                # Extract the green channel
                green_channel = img.getchannel('G')
                # Equalize the image
                equalized_image = ImageOps.equalize(green_channel)
                # Save the new image in the destination folder
                equalized_image.save(os.path.join(dest_folder, filename))
    
    print(f"Processed images are saved in {dest_folder}")

if __name__ == "__main__":
    folder_path = select_folder()
    if folder_path:
        process_images(folder_path)
