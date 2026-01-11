import os
import random
import cv2
import numpy as np

# Set the path to the folder containing images
folder_path = '../data/real/binary-dataset/crizzling/'
mask_folder = '../data/masks/crizzling/'

# Get a list of image filenames in the folder
image_filenames = [f for f in os.listdir(folder_path) if f.endswith('.jpg')]

# Randomly select 16 images from the list (4x4 grid) for display
random_images = random.sample(image_filenames, 16)

# Define the grid size
grid_size = 4

# Load the selected images
images = [cv2.imread(os.path.join(folder_path, img)) for img in random_images]
image_grays = [cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) for img in images]

# Define the size of the display window
window_width = 1920
window_height = 1080

# Define the width allocated for sliders
slider_width = 400

# Calculate the size of each image in the grid
padding = 20
label_height = 30
gap_between_images = 10
available_width = window_width - slider_width - (grid_size + 1) * padding
available_height = window_height - (grid_size + 1) * padding - grid_size * label_height

image_width = available_width // (grid_size * 2) - gap_between_images // 2
image_height = available_height // grid_size

# Adjust the size to maintain the aspect ratio
image_size = min(image_width, image_height)

def enhance_contrast(image):
    if len(image.shape) == 2 or image.shape[2] == 1:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l)
    limg = cv2.merge((cl, a, b))
    final = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
    return final

def detect_cracks(image, blur_size=5, canny_threshold1=50, canny_threshold2=150):
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
    
    enhanced = enhance_contrast(image)
    blurred = cv2.GaussianBlur(enhanced, (blur_size, blur_size), 0)
    edges = cv2.Canny(blurred, canny_threshold1, canny_threshold2)
    
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    line_image = np.zeros_like(image)
    
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < 100:  # Filter out small contours
            continue
        
        # Calculate the aspect ratio
        x, y, w, h = cv2.boundingRect(contour)
        aspect_ratio = float(w) / h
        
        # Calculate circularity
        perimeter = cv2.arcLength(contour, True)
        circularity = 4 * np.pi * area / (perimeter * perimeter)
        
        if aspect_ratio > 2 or circularity < 0.5:  # Filter based on aspect ratio and circularity
            cv2.drawContours(line_image, [contour], -1, (0, 0, 255), 2)
    
    return line_image

def process_images(images, image_grays, params, image_paths):
    blur_size, canny_threshold1, canny_threshold2 = params
    
    processed_images = []

    for original_image, image_gray, image_path in zip(images, image_grays, image_paths):
        edges_and_lines = detect_cracks(original_image, blur_size, canny_threshold1, canny_threshold2)
        output_image = original_image.copy()
        
        result = cv2.addWeighted(output_image, 1.0, edges_and_lines, 1, 0)

        relative_path = os.path.relpath(image_path, folder_path)
        mask_image_filename = os.path.join(mask_folder, relative_path)
        os.makedirs(os.path.dirname(mask_image_filename), exist_ok=True)
        cv2.imwrite(mask_image_filename, edges_and_lines)

        processed_images.append((original_image, result))

    return processed_images

def process_all_images(params):
    all_images = [cv2.imread(os.path.join(folder_path, img)) for img in image_filenames]
    all_image_grays = [cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) for img in all_images]

    _ = process_images(all_images, all_image_grays, params, image_filenames)

def display_images(processed_images):
    grid_image = np.ones((window_height, window_width - slider_width, 3), dtype=np.uint8) * 255

    for idx, (original_image, processed_image) in enumerate(processed_images):
        row = idx // grid_size
        col = idx % grid_size

        original_image_resized = cv2.resize(original_image, (image_size, image_size), interpolation=cv2.INTER_AREA)
        processed_image_resized = cv2.resize(processed_image, (image_size, image_size), interpolation=cv2.INTER_AREA)

        x_offset = col * (image_size * 2 + padding + gap_between_images) + padding
        y_offset = row * (image_size + label_height + padding) + padding

        grid_image[y_offset:y_offset + image_size, x_offset:x_offset + image_size] = original_image_resized
        grid_image[y_offset:y_offset + image_size, x_offset + image_size + gap_between_images:x_offset + image_size * 2 + gap_between_images] = processed_image_resized

    cv2.imshow('CrackDetection', grid_image)

def update_line_detection(val=None):
    blur_size = cv2.getTrackbarPos('Blur Size', 'Sliders')
    canny_threshold1 = cv2.getTrackbarPos('Canny Threshold1', 'Sliders')
    canny_threshold2 = cv2.getTrackbarPos('Canny Threshold2', 'Sliders')

    params = (blur_size, canny_threshold1, canny_threshold2)

    processed_images = process_images(images, image_grays, params, random_images)
    display_images(processed_images)

def setup_ui(update_callback):
    cv2.namedWindow('CrackDetection', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Sliders', cv2.WINDOW_NORMAL)

    blur_size = 11
    canny_threshold1 = 50
    canny_threshold2 = 150

    cv2.createTrackbar('Blur Size', 'Sliders', blur_size, 30, update_callback)
    cv2.createTrackbar('Canny Threshold1', 'Sliders', canny_threshold1, 255, update_callback)
    cv2.createTrackbar('Canny Threshold2', 'Sliders', canny_threshold2, 255, update_callback)

    update_callback()
    cv2.waitKey(0)
    cv2.destroyAllWindows()

process_all_images((5, 50, 150))
setup_ui(update_line_detection)
