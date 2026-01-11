import os
import sys
import shutil

def rename_images(src_folder, dst_folder):
    if not os.path.exists(src_folder):
        print(f"Error: Source folder '{src_folder}' does not exist.")
        return

    if not os.path.exists(dst_folder):
        print(f"Error: Destination folder '{dst_folder}' does not exist.")
        return

    # Get a list of all files in the source folder
    files = os.listdir(src_folder)

    # Filter out only the JPEG files
    jpg_files = [file for file in files if file.lower().endswith('.jpg')]

    if not jpg_files:
        print("No JPG images found in the specified folder.")
        return

    # Find the last image number in the destination folder
    dst_files = os.listdir(dst_folder)
    last_image_number = max([int(file.split('.')[0]) for file in dst_files if file.lower().endswith('.jpg')], default=0)

    # Rename and copy each JPEG file to the destination folder
    for i, jpg_file in enumerate(jpg_files):
        new_filename = f"{last_image_number + i + 1}.jpg"
        src = os.path.join(src_folder, jpg_file)
        dst = os.path.join(dst_folder, new_filename)
        shutil.copy(src, dst)
        print(f"Copied '{jpg_file}' to '{new_filename}'")

    print("All JPG images have been copied successfully.")

if __name__ == "__main__":
    rename_images("D:/iit/iitGit/algorithms/fake-data/crizzling", "D:/iit/iitGit/algorithms/fake-data/data")
