from folder_selector import select_folders
import os

def get_files():
    input_folder = "../data"
    # List of folders to iterate over
    folders = []
    print("Starting folder selection...")
    folders = select_folders(default_folder=input_folder)
    print("Folder selection completed.")
    print("Selected folders:", folders)

    image_files=[]
    # Iterate over each folder in the list
    for folder in folders:
        for root, dirs, files in os.walk(folder):
            for filename in files:
                if filename.endswith('.jpg') or filename.endswith('.jpeg') or filename.endswith('.png'):
                    image_path = os.path.join(root, filename)
                    image_files.append(image_path)
    return image_files