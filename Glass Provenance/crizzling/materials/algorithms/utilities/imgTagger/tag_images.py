import pygame
import os
import csv
import shutil
# Set the path to your image folder
IMAGE_FOLDER = "/mnt/d/iit/Classifier/Binary_Classifier/binary_classifier/data/images_mask"
dst_folder = "/mnt/d/iit/Classifier/Binary_Classifier/test/data/images/tagged"
untagged_folder = "/mnt/d/iit/Classifier/Binary_Classifier/test/data/images/untagged"
csv_folder = "/mnt/d/iit/Classifier/Binary_Classifier/test/data/csv"

def transformScaleKeepRatio(image, size):
    iwidth, iheight = image.get_size()
    scale = min(size[0] / iwidth, size[1] / iheight)
    #scale = max(size[0] / iwidth, size[1] / iheight)
    new_size = (round(iwidth * scale), round(iheight * scale))
    scaled_image = pygame.transform.smoothscale(image, new_size) 
    image_rect = scaled_image.get_rect(center = (size[0] // 2, size[1] // 2))
    return scaled_image, image_rect

def main():
    # Initialize Pygame
    pygame.init()

    # Get screen resolution
    screen_info = pygame.display.Info()
    screen_width = screen_info.current_w
    screen_height = screen_info.current_h

    # Set display mode to fullscreen
    screen = pygame.display.set_mode((screen_width, screen_height), pygame.FULLSCREEN)
    
    # Find the last image number in the destination folder
    dst_files = os.listdir(dst_folder)
    last_image_number = max([int(file.split('.')[0]) for file in dst_files if file.lower().endswith('.jpg')], default=0)

    # Get a list of all JPEG files in the image folder
    image_files = [f for f in os.listdir(IMAGE_FOLDER) if f.endswith(".jpg")]

    # Load images
    images = [ImageWithFileName(os.path.join(IMAGE_FOLDER, f)) for f in image_files]

    # Display images
    index = 0
    num_images = len(images)
    running = True
    csv_file =os.path.join(csv_folder,'img_tags.csv' )
    with open(csv_file, 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["image_names", "yes_or_not"])
        while running:
            # Get the current image
            current_image = images[index]

            # Scale the image to fit the screen while preserving aspect ratio
            
            scaled_bg, bg_rect = transformScaleKeepRatio(current_image.get_image(), screen.get_size())

            # Center the image on the screen
            screen.blit(scaled_bg,bg_rect)
            pygame.display.flip()

            # Wait for key events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RIGHT:
                        last_image_number=last_image_number+1
                        new_filename = f"{last_image_number}.jpg"
                        src = os.path.join(IMAGE_FOLDER, current_image.get_file_name())
                        dst = os.path.join(dst_folder, new_filename)
                        shutil.copy(src, dst)
                        print(f"Copied '{current_image.get_file_name()}' to '{new_filename}'")
                        writer.writerow([new_filename , 1])
                        index = (index + 1) % num_images
                    elif event.key == pygame.K_LEFT:
                        last_image_number=last_image_number+1
                        new_filename = f"{last_image_number}.jpg"
                        src = os.path.join(IMAGE_FOLDER, current_image.get_file_name())
                        dst = os.path.join(dst_folder, new_filename)
                        shutil.copy(src, dst)
                        print(f"Copied '{current_image.get_file_name()}' to '{new_filename}'")
                        writer.writerow([new_filename , 0])
                        index = (index + 1) % num_images
                    elif event.key == pygame.K_DOWN:
                        src = os.path.join(IMAGE_FOLDER, current_image.get_file_name())
                        dst = os.path.join(untagged_folder, current_image.get_file_name())
                        shutil.copy(src, dst)
                        print(f"Copied '{current_image.get_file_name()}' to '{new_filename}'")
                        index = (index + 1) % num_images
                    elif event.key == pygame.K_ESCAPE:
                        running = False

    # Quit Pygame
    pygame.quit()


class ImageWithFileName:
    def __init__(self, file_path):
        self.file_path = file_path
        self.image = pygame.image.load(file_path)

    def get_file_name(self):
        return self.file_path.split('/')[-1]  # Extracting file name from the file path

    def get_image(self):
        return self.image

main()