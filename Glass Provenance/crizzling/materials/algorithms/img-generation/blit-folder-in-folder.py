import os
from PIL import Image

def load_images(input_folder):
    images = []
    for filename in os.listdir(input_folder):
        if filename.endswith(('png', 'jpg', 'jpeg', 'bmp', 'gif')):
            img = Image.open(os.path.join(input_folder, filename)).convert('RGBA')
            images.append(img)
    return images

def create_output_image(image1, image2):
    output_image = Image.new('RGBA', (1024, 1024), (255, 255, 255, 0))  # create transparent background

    # Place first image on top left corner
    output_image.paste(image1, (0, 0), image1)

    # Place second image on bottom right corner
    x_offset = output_image.size[0] - image2.size[0]
    y_offset = output_image.size[1] - image2.size[1]
    output_image.paste(image2, (x_offset, y_offset), image2)

    return output_image

def main(input_folder, output_folder):
    os.makedirs(output_folder, exist_ok=True)
    images = load_images(input_folder)
    
    if len(images) < 2:
        print("Error: Need at least two images in the input folder.")
        return

    for i in range(0, len(images), 2):
        if i + 1 < len(images):
            image1 = images[i]
            image2 = images[i + 1]
            output_image = create_output_image(image1, image2)
            output_path = os.path.join(output_folder, f"output_{i // 2}.png")
            output_image.save(output_path)
            print(f"Output image saved to {output_path}")

if __name__ == "__main__":
    input_folder = '../binary-dataset/no-crizzling/'  
    output_folder = './generated-no-crizzling'  # output folder path
    main(input_folder, output_folder)
