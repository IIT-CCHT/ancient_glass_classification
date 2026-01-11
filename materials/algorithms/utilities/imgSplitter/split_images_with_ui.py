import os
from skimage import io, color, transform
from folder_selector import select_folders
from skimage.util import img_as_ubyte

def split_images(folders, reduction, output_size):
    
    square_folder = os.path.join(default_folder, "square_fragments")
    non_square_folder = os.path.join(default_folder, "non_square_fragments")
    resized_folder = os.path.join(default_folder, "resized")
    os.makedirs(resized_folder, exist_ok=True)
    os.makedirs(square_folder, exist_ok=True)
    os.makedirs(non_square_folder, exist_ok=True)

    # Iterate over each folder in the list
    for folder in folders:
        for root, dirs, files in os.walk(folder):
            for filename in files:
                if filename.endswith(('.jpg', '.jpeg', '.png')):
                    image_path = os.path.join(root, filename)
                    image = io.imread(image_path)

                    # Convert to RGB if image is grayscale
                    if image.ndim == 2:
                        image = color.gray2rgb(image)

                    height, width, _ = image.shape
                    # Define the new size
                    new_size = (int(height * reduction), int(width * reduction))  # height, width

                    # Resize the image
                    image = transform.resize(image, new_size, anti_aliasing=True)
                    # Convert the resized image to 8-bit unsigned integer
                    image = img_as_ubyte(image)
                    resized_path = os.path.join(resized_folder, f"{filename.split('.')[0]}_resized.jpg")
                    io.imsave(resized_path, image, check_contrast=False)
                    # Calculate number of tiles
                    num_horizontal = width // output_size
                    num_vertical = height // output_size

                    # Iterate over tiles
                    for i in range(num_horizontal):
                        for j in range(num_vertical):
                            # Crop tile
                            left = i * output_size
                            upper = j * output_size
                            right = left + output_size
                            lower = upper + output_size
                            tile = image[upper:lower, left:right, :]

                            # Ensure the tile is not empty
                            if tile.size == 0:
                                continue

                            # Determine destination folder
                            if tile.shape[0] == output_size and tile.shape[1] == output_size:
                                dest_folder = square_folder
                            else:
                                dest_folder = non_square_folder

                            # Save tile
                            tile_filename = f"{filename.split('.')[0]}_{i}_{j}.jpg"
                            tile_path = os.path.join(dest_folder, tile_filename)
                            io.imsave(tile_path, tile, check_contrast=False)

                    # If there are remaining parts, save them in non_square_folder
                    if width % output_size != 0 or height % output_size != 0:
                        remaining = image[num_vertical * output_size:height, num_horizontal * output_size:width, :]
                        if remaining.size > 0:
                            remaining_path = os.path.join(non_square_folder, f"{filename.split('.')[0]}_remaining.jpg")
                            io.imsave(remaining_path, remaining, check_contrast=False)

default_folder="E:/iit/iitGit/algorithms/data/unet-dataset/noaged/noaged-greeneq"
print("Starting folder selection...")
selected_folders = select_folders(default_folder)
print("Folder selection completed.")
print("Selected folders:", selected_folders)

# Example usage
split_images(selected_folders,1,224)
