import os
import random
import cv2
import numpy as np
import json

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

def detectEdgesScharr(img, blur_size, threshold):
    # Ensure blur size is odd and at least 1
    blur_size = max(1, blur_size // 2 * 2 + 1)
    
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(img, (blur_size, blur_size), 0)

    # Compute gradients using Scharr operator
    grad_x = cv2.Scharr(blurred, cv2.CV_64F, 1, 0)
    grad_y = cv2.Scharr(blurred, cv2.CV_64F, 0, 1)

    # Compute gradient magnitude
    gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)

    # Normalize gradient magnitude to 8-bit for display
    gradient_magnitude_normalized = cv2.normalize(gradient_magnitude, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)

    # Apply thresholding to get binary edge map
    edges = cv2.threshold(gradient_magnitude_normalized, threshold, 255, cv2.THRESH_BINARY)[1]
    return edges

def setup_ui(update_callback):
    """Setup the UI with sliders and initial update."""
    # Create windows
    cv2.namedWindow('ArcDetection', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Sliders', cv2.WINDOW_NORMAL)

    # Initial slider values
    dp = 16
    hough_param2 = 28
    minLineLength = 27
    maxLineGap = 1
    min_angle = 10
    blur_size = 5
    threshold = 48

    # Create trackbars for parameter adjustment
    cv2.createTrackbar('dp', 'Sliders', dp, 20, update_callback)  # dp/10
    cv2.createTrackbar('Hough Param2', 'Sliders', hough_param2, 150, update_callback)
    cv2.createTrackbar('minLineLength', 'Sliders', minLineLength, 200, update_callback)
    cv2.createTrackbar('maxLineGap', 'Sliders', maxLineGap, 200, update_callback)
    cv2.createTrackbar('min_angle', 'Sliders', min_angle, 90, update_callback)
    cv2.createTrackbar('blur_size', 'Sliders', blur_size, 10, update_callback)
    cv2.createTrackbar('threshold', 'Sliders', threshold, 100, update_callback)

    # Initial call to update the image
    update_callback()

    # Wait until user exits the window
    cv2.waitKey(0)
    cv2.destroyAllWindows()

def process_images(images, image_grays, params, image_paths):
    """Process images with the given parameters."""
    dp, hough_param2, minLineLength, maxLineGap, min_angle, blur_size, threshold = params
    
    dp = max(dp, 1)  # Ensure dp is at least 1 to avoid zero division error

    processed_images = []
    intersections_dict = {}

    for original_image, image_gray, image_path in zip(images, image_grays, image_paths):
        # Detect edges using the updated parameters
        edges = detectEdgesScharr(image_gray, blur_size, threshold)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=hough_param2, minLineLength=minLineLength, maxLineGap=maxLineGap)

        # Draw the detected lines (representing arcs) on the original image
        output_image = original_image.copy()
        # Create a total black image of the same dimensions
        mask_image = np.zeros_like(original_image)
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                cv2.line(output_image, (x1, y1), (x2, y2), (0, 0, 255), 2)  # Red color for lines
                cv2.line(mask_image, (x1, y1), (x2, y2), (255, 255, 255), 4)  # white color for lines

        # Save the mask image
        relative_path = os.path.relpath(image_path, folder_path)
        mask_image_filename = os.path.join(mask_folder, relative_path)  # Adjust the path if needed
        os.makedirs(os.path.dirname(mask_image_filename), exist_ok=True)
        cv2.imwrite(mask_image_filename, mask_image)

        # Detect and draw intersections
        intersections = find_line_intersections(lines, min_angle)
        for point in intersections:
            cv2.circle(output_image, point, 5, (0, 255, 0), -1)  # Green color for intersections

        num_intersections = len(intersections)
        processed_images.append((original_image, output_image, mask_image, num_intersections))

        # Store the number of intersections in the dictionary
        intersections_dict[image_path] = num_intersections

    # Sort the processed images by the number of intersections
    processed_images.sort(key=lambda x: x[3], reverse=True)

    return processed_images, intersections_dict


def process_all_images(params):
    """Process all images in the folder and store intersection counts."""
    all_images = [cv2.imread(os.path.join(folder_path, img)) for img in image_filenames]
    all_image_grays = [cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) for img in all_images]

    _, intersections_dict = process_images(all_images, all_image_grays, params, image_filenames)

    # Write the dictionary to a JSON file
    with open('intersections.json', 'w') as f:
        json.dump(intersections_dict, f, indent=4)

def display_images(processed_images):
    """Display the processed images in a grid layout."""
    # Create a blank white image for the grid
    grid_image = np.ones((window_height, window_width - slider_width, 3), dtype=np.uint8) * 255

    # Place the processed images in the grid
    for idx, (original_image, processed_image, mask_image, num_intersections) in enumerate(processed_images):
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

        # Add text below the image
        text_position = (x_offset + image_size // 2, y_offset + image_size + 20)
        cv2.putText(grid_image, f"Intersections: {num_intersections}", text_position, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

    # Display the grid image
    cv2.imshow('ArcDetection', grid_image)

def find_line_intersections(lines, min_angle):
    """Find intersections between lines that meet the minimum angle criteria."""
    intersections = []

    if lines is None:
        return intersections

    # Convert min_angle to radians
    min_angle_rad = np.deg2rad(min_angle)

    # Iterate over all pairs of lines
    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            line1 = lines[i][0]
            line2 = lines[j][0]

            x1, y1, x2, y2 = line1
            x3, y3, x4, y4 = line2

            # Compute direction vectors
            dx1, dy1 = x2 - x1, y2 - y1
            dx2, dy2 = x4 - x3, y4 - y3

            # Compute the angle between the lines
            angle = np.arccos((dx1 * dx2 + dy1 * dy2) / (np.sqrt(dx1**2 + dy1**2) * np.sqrt(dx2**2 + dy2**2)))

            # Check if the angle is within the allowed range
            if min_angle_rad <= angle <= np.pi - min_angle_rad:
                # Compute the intersection point
                denom = dx1 * dy2 - dy1 * dx2
                if denom != 0:  # Lines are not parallel
                    t1 = ((x1 - x3) * dy2 + (y3 - y1) * dx2) / denom
                    intersection_x = int(x1 + t1 * dx1)
                    intersection_y = int(y1 + t1 * dy1)
                    intersections.append((intersection_x, intersection_y))

    return intersections

def update_line_detection(val=None):
    """Update the line detection based on the slider values."""
    dp = cv2.getTrackbarPos('dp', 'Sliders')
    hough_param2 = cv2.getTrackbarPos('Hough Param2', 'Sliders')
    minLineLength = cv2.getTrackbarPos('minLineLength', 'Sliders')
    maxLineGap = cv2.getTrackbarPos('maxLineGap', 'Sliders')
    min_angle = cv2.getTrackbarPos('min_angle', 'Sliders')
    blur_size = cv2.getTrackbarPos('blur_size', 'Sliders')
    threshold = cv2.getTrackbarPos('threshold', 'Sliders')

    params = (dp, hough_param2, minLineLength, maxLineGap, min_angle, blur_size, threshold)

    # Process the selected images
    processed_images, _ = process_images(images, image_grays, params, random_images)

    # Display the processed images in a grid
    display_images(processed_images)

# Process all images in the folder to create masks
process_all_images((16, 28, 27, 1, 10, 5, 48))

# Set up the UI for displaying and adjusting the 16 random images
setup_ui(update_line_detection)
