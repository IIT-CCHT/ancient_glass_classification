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
    # Ensure the image is in BGR format
    if len(image.shape) == 2 or image.shape[2] == 1:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(l)
    limg = cv2.merge((cl, a, b))
    final = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
    return final

def detect_cracks(image, blur_size=5, canny_threshold1=50, canny_threshold2=150, hough_threshold=100, min_line_length=50, max_line_gap=10):
    # Ensure the image is in grayscale format
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
    
    enhanced = enhance_contrast(image)
    blurred = cv2.GaussianBlur(enhanced, (blur_size, blur_size), 0)
    edges = cv2.Canny(blurred, canny_threshold1, canny_threshold2)
    
    # Hough Line Transform
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, hough_threshold, minLineLength=min_line_length, maxLineGap=max_line_gap)
    
    # Create a blank image to draw lines
    line_image = np.zeros_like(image)
    if lines is not None:
        for line in lines:
            x1, y1, x2, y2 = line[0]
            cv2.line(line_image, (x1, y1), (x2, y2), (0, 0, 255), 4)
    
    return line_image

def setup_ui(update_callback):
    """Setup the UI with sliders and initial update."""
    # Create windows
    cv2.namedWindow('CrackDetection', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Sliders', cv2.WINDOW_NORMAL)

    # Initial slider values
    blur_size = 11
    canny_threshold1 = 50
    canny_threshold2 = 150
    hough_threshold = 23
    min_line_length = 17
    max_line_gap = 2

    # Create trackbars for parameter adjustment
    cv2.createTrackbar('Blur Size', 'Sliders', blur_size, 30, update_callback)
    cv2.createTrackbar('Canny Threshold1', 'Sliders', canny_threshold1, 255, update_callback)
    cv2.createTrackbar('Canny Threshold2', 'Sliders', canny_threshold2, 255, update_callback)
    cv2.createTrackbar('Hough Threshold', 'Sliders', hough_threshold, 200, update_callback)
    cv2.createTrackbar('Min Line Length', 'Sliders', min_line_length, 200, update_callback)
    cv2.createTrackbar('Max Line Gap', 'Sliders', max_line_gap, 100, update_callback)

    # Initial call to update the image
    update_callback()

    # Wait until user exits the window
    cv2.waitKey(0)
    cv2.destroyAllWindows()

def process_images(images, image_grays, params, image_paths):
    """Process images with the given parameters."""
    blur_size, canny_threshold1, canny_threshold2, hough_threshold, min_line_length, max_line_gap = params
    
    processed_images = []

    for original_image, image_gray, image_path in zip(images, image_grays, image_paths):
        # Detect edges and lines using the updated parameters
        edges_and_lines = detect_cracks(original_image, blur_size, canny_threshold1, canny_threshold2, hough_threshold, min_line_length, max_line_gap)
        output_image = original_image.copy()
        
        # Overlay detected cracks on the original image
        result = cv2.addWeighted(output_image, 1.0, edges_and_lines, 1, 0)

        # Save the mask image
        relative_path = os.path.relpath(image_path, folder_path)
        mask_image_filename = os.path.join(mask_folder, relative_path)  # Adjust the path if needed
        os.makedirs(os.path.dirname(mask_image_filename), exist_ok=True)
        cv2.imwrite(mask_image_filename, edges_and_lines)

        processed_images.append((original_image, result))

    return processed_images

def process_all_images(params):
    """Process all images in the folder and store intersection counts."""
    all_images = [cv2.imread(os.path.join(folder_path, img)) for img in image_filenames]
    all_image_grays = [cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) for img in all_images]

    _ = process_images(all_images, all_image_grays, params, image_filenames)

def display_images(processed_images):
    """Display the processed images in a grid layout."""
    # Create a blank white image for the grid
    grid_image = np.ones((window_height, window_width - slider_width, 3), dtype=np.uint8) * 255

    # Place the processed images in the grid
    for idx, (original_image, processed_image) in enumerate(processed_images):
        row = idx // grid_size
        col = idx % grid_size

        # Resize images to fit the grid
        original_image_resized = cv2.resize(original_image, (image_size, image_size), interpolation=cv2.INTER_AREA)
        processed_image_resized = cv2.resize(processed_image, (image_size, image_size), interpolation=cv2.INTER_AREA)

        # Calculate positions
        x_offset = col * (image_size * 2 + padding + gap_between_images) + padding
        y_offset = row * (image_size + label_height + padding) + padding

        # Place original and processed images
        grid_image[y_offset:y_offset + image_size, x_offset:x_offset + image_size] = original_image_resized
        grid_image[y_offset:y_offset + image_size, x_offset + image_size + gap_between_images:x_offset + image_size * 2 + gap_between_images] = processed_image_resized

    # Display the grid image
    cv2.imshow('CrackDetection', grid_image)

def update_line_detection(val=None):
    """Update the line detection based on the slider values."""
    blur_size = cv2.getTrackbarPos('Blur Size', 'Sliders')
    canny_threshold1 = cv2.getTrackbarPos('Canny Threshold1', 'Sliders')
    canny_threshold2 = cv2.getTrackbarPos('Canny Threshold2', 'Sliders')
    hough_threshold = cv2.getTrackbarPos('Hough Threshold', 'Sliders')
    min_line_length = cv2.getTrackbarPos('Min Line Length', 'Sliders')
    max_line_gap = cv2.getTrackbarPos('Max Line Gap', 'Sliders')

    params = (blur_size, canny_threshold1, canny_threshold2, hough_threshold, min_line_length, max_line_gap)

    # Process the selected images
    processed_images = process_images(images, image_grays, params, random_images)

    # Display the processed images in a grid
    display_images(processed_images)

# Process all images in the folder to create masks
process_all_images((5, 50, 150, 100, 50, 10))

# Set up the UI for displaying and adjusting the 16 random images
setup_ui(update_line_detection)
