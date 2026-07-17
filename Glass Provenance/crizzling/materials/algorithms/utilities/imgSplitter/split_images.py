import os
import numpy as np
from skimage import io, util, color
from skimage.transform import resize

def split_images(folder_path):
    # Create subfolders if they don't exist
    square_folder = os.path.join(folder_path, "square_fragments")
    non_square_folder = os.path.join(folder_path, "non_square_fragments")
    os.makedirs(square_folder, exist_ok=True)
    os.makedirs(non_square_folder, exist_ok=True)

    # Loop through all jpg and png images in the folder
    for filename in os.listdir(folder_path):
        if filename.endswith(".jpg") or filename.endswith(".png"):
            image_path = os.path.join(folder_path, filename)
            image = io.imread(image_path)

            # Convert to RGB if image is grayscale
            if image.ndim == 2:
                image = color.gray2rgb(image)

            height, width, _ = image.shape

            # Calculate number of tiles
            num_horizontal = width // 224
            num_vertical = height // 224

            # Iterate over tiles
            for i in range(num_horizontal):
                for j in range(num_vertical):
                    # Crop tile
                    left = i * 224
                    upper = j * 224
                    right = left + 224
                    lower = upper + 224
                    tile = image[upper:lower, left:right, :]

                    # Determine destination folder
                    if tile.shape[0] == 224 and tile.shape[1] == 224:
                        dest_folder = square_folder
                    else:
                        dest_folder = non_square_folder

                    # Save tile
                    tile_filename = f"{filename.split('.')[0]}_{i}_{j}.jpg"
                    tile_path = os.path.join(dest_folder, tile_filename)
                    io.imsave(tile_path, tile)

            # If there are remaining parts, save them in non_square_folder
            if width % 224 != 0 or height % 224 != 0:
                remaining = image[num_vertical * 224:height, num_horizontal * 224:width, :]
                remaining_path = os.path.join(non_square_folder, f"{filename.split('.')[0]}_remaining.jpg")
                io.imsave(remaining_path, remaining)

# Example usage
split_images("E:/iit/iitGit/algorithms/img-generation/output-inpaint/")
