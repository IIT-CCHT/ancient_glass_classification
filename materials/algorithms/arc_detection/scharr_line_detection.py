import os
import random
import cv2
import numpy as np
import math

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

# Edge detection methods
def detectEdgesSobel(img):
    blurred = cv2.GaussianBlur(img, (5, 5), 0)
    grad_x = cv2.Sobel(blurred, cv2.CV_64F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(blurred, cv2.CV_64F, 0, 1, ksize=3)
    gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
    gradient_magnitude_normalized = cv2.normalize(gradient_magnitude, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)
    threshold = 50
    edges = cv2.threshold(gradient_magnitude_normalized, threshold, 255, cv2.THRESH_BINARY)[1]
    return edges

def detectEdgesCanny(img, threshold1=50, threshold2=150):
    inverted = cv2.bitwise_not(img)
    _, darker_regions = cv2.threshold(inverted, 50, 255, cv2.THRESH_BINARY)
    edges = cv2.Canny(darker_regions, threshold1, threshold2, apertureSize=3, L2gradient=True)
    return edges

def detectEdgesScharr(img):
    blurred = cv2.GaussianBlur(img, (5, 5), 0)
    grad_x = cv2.Scharr(blurred, cv2.CV_64F, 1, 0)
    grad_y = cv2.Scharr(blurred, cv2.CV_64F, 0, 1)
    gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
    gradient_magnitude_normalized = cv2.normalize(gradient_magnitude, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)
    threshold = 50
    edges = cv2.threshold(gradient_magnitude_normalized, threshold, 255, cv2.THRESH_BINARY)[1]
    return edges

def detectEdgesRobertCross(img):
    blurred = cv2.GaussianBlur(img, (5, 5), 0)
    kernel_x = np.array([[1, 0], [0, -1]])
    kernel_y = np.array([[0, 1], [-1, 0]])
    grad_x = cv2.filter2D(blurred, -1, kernel_x)
    grad_y = cv2.filter2D(blurred, -1, kernel_y)
    gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
    gradient_magnitude_normalized = cv2.normalize(gradient_magnitude, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)
    threshold = 50
    edges = cv2.threshold(gradient_magnitude_normalized, threshold, 255, cv2.THRESH_BINARY)[1]
    return edges

# Update intersection detection to consider angle threshold
def find_line_intersections(lines, min_angle_threshold):
    intersections = []
    if lines is None:
        return intersections

    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            line1 = lines[i][0]
            line2 = lines[j][0]
            angle = angle_between_lines(line1, line2)
            if math.degrees(angle) > min_angle_threshold:
                x1, y1, x2, y2 = line1
                x3, y3, x4, y4 = line2
                denominator = ((y4 - y3)*(x2 - x1)) - ((x4 - x3)*(y2 - y1))
                if denominator != 0:
                    px = int(((x4 - x3)*(x2*y1 - x1*y2) - (x2 - x1)*(x4*y3 - x3*y4)) / denominator)
                    py = int(((y1 - y2)*(x4*y3 - x3*y4) - (y3 - y4)*(x2*y1 - x1*y2)) / denominator)
                    intersections.append((px, py))
    return intersections

def angle_between_lines(line1, line2):
    x1, y1, x2, y2 = line1
    x3, y3, x4, y4 = line2
    angle1 = math.atan2(y2 - y1, x2 - x1)
    angle2 = math.atan2(y4 - y3, x4 - x3)
    return abs(angle1 - angle2)

def setup_ui(update_callback, switch_callback):
    """Setup the UI with sliders and initial update."""
    # Create windows
    cv2.namedWindow('ArcDetection', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Sliders', cv2.WINDOW_NORMAL)

    # Initial slider values
    minLineLength = 55
    maxLineGap = 3
    min_angle_threshold = 10  # degrees

    # Create method switch trackbar
    cv2.createTrackbar('Method', 'Sliders', 0, 4, switch_callback)

    # Create trackbars for parameter adjustment (initially for HoughLinesP)
    cv2.createTrackbar('minLineLength', 'Sliders', minLineLength, 100, update_callback)
    cv2.createTrackbar('maxLineGap', 'Sliders', maxLineGap, 100, update_callback)
    cv2.createTrackbar('Min Angle', 'Sliders', min_angle_threshold, 90, update_callback)

    # Initial call to update the image
    update_callback()

    # Wait until user exits the window
    cv2.waitKey(0)
    cv2.destroyAllWindows()

def process_images_with_edges(images, image_grays, edge_method, params):
    """Process images using the selected edge detection method."""
    minLineLength, maxLineGap, min_angle_threshold = params[-3:]

    processed_images = []

    for original_image, image_gray in zip(images, image_grays):
        # Detect edges using the selected method
        edges = edge_method(image_gray)
        
        # Detect lines using Hough Line Transform
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 1, minLineLength=minLineLength, maxLineGap=maxLineGap)

        # Draw the detected lines (representing arcs) on the original image
        output_image = original_image.copy()
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                cv2.line(output_image, (x1, y1), (x2, y2), (0, 0, 255), 2)  # Red color for lines

        # Detect and draw intersections
        intersections = find_line_intersections(lines, min_angle_threshold)
        for point in intersections:
            cv2.circle(output_image, point, 5, (0, 255, 0), -1)  # Green color for intersections

        num_intersections = len(intersections)
        processed_images.append((original_image, output_image, num_intersections))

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

def update_line_detection(edge_method):
    """Callback function to update the line detection display."""
    def callback(_=None):
        # Get the current slider values
        params = (
            cv2.getTrackbarPos('minLineLength', 'Sliders'),
            cv2.getTrackbarPos('maxLineGap', 'Sliders'),
            cv2.getTrackbarPos('Min Angle', 'Sliders')
        )

        # Process the images with the current parameters
        processed_images = process_images_with_edges(images, image_grays, edge_method, params)

        # Display the processed images
        display_images(processed_images)
    
    return callback

def switch_method(_=None):
    """Callback function to switch the method."""
    method = cv2.getTrackbarPos('Method', 'Sliders')
    
    if method == 0:
        # Use Sobel method
        print("Switching to Sobel method")
        edge_method = detectEdgesSobel
    elif method == 1:
        # Use Canny method
        print("Switching to Canny method")
        edge_method = detectEdgesCanny
    elif method == 2:
        # Use Scharr method
        print("Switching to Scharr method")
        edge_method = detectEdgesScharr
    elif method == 3:
        # Use Robert Cross method
        print("Switching to Robert Cross method")
        edge_method = detectEdgesRobertCross
    else:
        # Default to Sobel method
        print("Switching to Sobel method")
        edge_method = detectEdgesSobel
    
    update_callback = update_line_detection(edge_method)
    update_callback()

# Example usage
if __name__ == "__main__":
    # Setup the UI with the initial processing method
    setup_ui(update_line_detection(detectEdgesSobel), switch_method)
