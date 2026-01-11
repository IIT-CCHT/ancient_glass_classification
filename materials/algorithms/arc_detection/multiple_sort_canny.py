import os
import random
import cv2
import numpy as np

# Set the path to the folder containing images
folder_path = '../data/real/data/'

# Get a list of image filenames in the folder
image_filenames = [f"{i}.jpg" for i in range(1, 186)]

# Randomly select 16 images from the list (4x4 grid)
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

def setup_ui(update_callback):
    """Setup the UI with sliders and initial update."""
    # Create windows
    cv2.namedWindow('ArcDetection', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Sliders', cv2.WINDOW_NORMAL)

    # Initial slider values
    canny_thresh1 = 134
    canny_thresh2 = 561
    dp = 16
    minDist = 0
    hough_param1 = 200
    hough_param2 = 68
    minRadius = 19
    maxRadius = 9
    min_angle = 10

    # Create trackbars for parameter adjustment
    cv2.createTrackbar('Canny Thresh1', 'Sliders', canny_thresh1, 150, update_callback)
    cv2.createTrackbar('Canny Thresh2', 'Sliders', canny_thresh2, 200, update_callback)
    cv2.createTrackbar('dp', 'Sliders', dp, 20, update_callback)  # dp/10
    cv2.createTrackbar('minDist', 'Sliders', minDist, 100, update_callback)
    cv2.createTrackbar('Hough Param1', 'Sliders', hough_param1, 150, update_callback)
    cv2.createTrackbar('Hough Param2', 'Sliders', hough_param2, 150, update_callback)
    cv2.createTrackbar('minRadius', 'Sliders', minRadius, 200, update_callback)
    cv2.createTrackbar('maxRadius', 'Sliders', maxRadius, 200, update_callback)
    cv2.createTrackbar('min_angle', 'Sliders', min_angle, 90, update_callback)

    # Initial call to update the image
    update_callback()

    # Wait until user exits the window
    cv2.waitKey(0)
    cv2.destroyAllWindows()

def process_images(images, image_grays, params):
    """Process images with the given parameters."""
    canny_thresh1, canny_thresh2, dp, minDist, hough_param1, hough_param2, minRadius, maxRadius, min_angle = params
    
    dp = max(dp, 1)  # Ensure dp is at least 1 to avoid zero division error

    processed_images = []

    for original_image, image_gray in zip(images, image_grays):
        # Detect edges using the updated parameters
        edges = cv2.Canny(image_gray, canny_thresh1, canny_thresh2)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=hough_param2, minLineLength=minRadius, maxLineGap=maxRadius)

        # Draw the detected lines (representing arcs) on the original image
        output_image = original_image.copy()
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                cv2.line(output_image, (x1, y1), (x2, y2), (0, 0, 255), 2)  # Red color for lines

        # Detect and draw intersections
        intersections = find_line_intersections(lines, min_angle)
        for point in intersections:
            cv2.circle(output_image, point, 5, (0, 255, 0), -1)  # Green color for intersections

        num_intersections = len(intersections)
        processed_images.append((original_image, output_image, num_intersections))

    # Sort the processed images by the number of intersections
    processed_images.sort(key=lambda x: x[2], reverse=True)

    return processed_images

def display_images(processed_images):
    """Display the processed images in a grid layout."""
    # Create a blank white image for the grid
    grid_image = np.ones((window_height, window_width - slider_width, 3), dtype=np.uint8) * 255

    # Place the processed images in the grid
    for idx, (original_image, processed_image, num_intersections) in enumerate(processed_images):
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

def update_line_detection(_=None):
    """Callback function to update the line detection display."""
    # Get the current slider values
    params = (
        cv2.getTrackbarPos('Canny Thresh1', 'Sliders'),
        cv2.getTrackbarPos('Canny Thresh2', 'Sliders'),
        cv2.getTrackbarPos('dp', 'Sliders'),
        cv2.getTrackbarPos('minDist', 'Sliders'),
        cv2.getTrackbarPos('Hough Param1', 'Sliders'),
        cv2.getTrackbarPos('Hough Param2', 'Sliders'),
        cv2.getTrackbarPos('minRadius', 'Sliders'),
        cv2.getTrackbarPos('maxRadius', 'Sliders'),
        cv2.getTrackbarPos('min_angle', 'Sliders')
    )

    # Process the images with the current parameters
    processed_images = process_images(images, image_grays, params)

    # Display the processed images
    display_images(processed_images)

# Function to find intersections of lines
def find_line_intersections(lines, min_angle):
    intersections = []
    if lines is None:
        return intersections

    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            line1 = lines[i][0]
            line2 = lines[j][0]
            intersection = compute_line_intersection(line1, line2, min_angle)
            if intersection is not None:
                intersections.append(intersection)
    return intersections

def compute_line_intersection(line1, line2, min_angle):
    x1, y1, x2, y2 = line1
    x3, y3, x4, y4 = line2

    # Calculate angle between two lines
    angle = abs(np.arctan2(y2 - y1, x2 - x1) - np.arctan2(y4 - y3, x4 - x3)) * 180 / np.pi
    if angle > 180:
        angle = 360 - angle
    if angle < min_angle:
        return None

    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if denom == 0:
        return None  # Lines are parallel

    px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / denom
    py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / denom

    if not (min(x1, x2) <= px <= max(x1, x2) and min(y1, y2) <= py <= max(y1, y2)):
        return None
    if not (min(x3, x4) <= px <= max(x3, x4) and min(y3, y4) <= py <= max(y3, y4)):
        return None

    return int(px), int(py)

# Call the setup_ui function with the update_line_detection callback
setup_ui(update_line_detection)
