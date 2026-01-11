import os
import random
from PIL import Image

def load_images(input_folder):
    images = []
    for filename in os.listdir(input_folder):
        if filename.endswith(('png', 'jpg', 'jpeg', 'bmp', 'gif')):
            img = Image.open(os.path.join(input_folder, filename)).convert('RGBA')
            images.append(img)
    return images

def create_large_image(output_size, small_images):
    large_image = Image.new('RGBA', output_size, (255, 255, 255, 0))  # create transparent background
    small_img_size = small_images[0].size[0]  # assuming all small images are square and of equal size
    positions = []

    # Calculate possible positions
    for x in range(0, output_size[0] - small_img_size + 1, small_img_size):
        for y in range(0, output_size[1] - small_img_size + 1, small_img_size):
            positions.append((x, y))

    # Shuffle positions and select the first few positions
    random.shuffle(positions)
    selected_positions = positions[:len(small_images)]

    for img, pos in zip(small_images, selected_positions):
        large_image.paste(img, pos, img)

    return large_image

def main(input_folder, output_path, output_size=(1024, 1024)):
    small_images = load_images(input_folder)
    if not small_images:
        print("No images found in the input folder.")
        return

    output_image = create_large_image(output_size, small_images)
    output_image.save(output_path)
    print(f"Output image saved to {output_path}")

if __name__ == "__main__":
    input_folder = '../binary-dataset/crizzling/'  
    output_path = './input/crizzling2.png'   
    main(input_folder, output_path)
