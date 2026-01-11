import os
import random
import cv2
import numpy as np
import json
import math
from folder_selector import select_folders

# Set default folder paths
input_folder = "../data/"
mask_folder = '../data/masks/crizzling/'

# Get a list of image filenames in the folder
image_filenames = []

# Define the grid size
grid_size = 4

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

# Dictionary to store the current slider values
slider_values = {
    'dp': 16,
    'hough_param2': 28,
    'minLineLength': 27,
    'maxLineGap': 1,
    'min_angle': 10,
    'blur_size': 5,
    'threshold': 48,
    'min_angle_threshold': 30
}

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

def update_slider_values():
    """Update the global slider values dictionary based on the current trackbar positions."""
    slider_values['dp'] = cv2.getTrackbarPos('dp', 'Sliders')
    slider_values['hough_param2'] = cv2.getTrackbarPos('Hough Param2', 'Sliders')
    slider_values['minLineLength'] = cv2.getTrackbarPos('minLineLength', 'Sliders')
    slider_values['maxLineGap'] = cv2.getTrackbarPos('maxLineGap', 'Sliders')
    slider_values['min_angle'] = cv2.getTrackbarPos('min_angle', 'Sliders')
    slider_values['blur_size'] = cv2.getTrackbarPos('blur_size', 'Sliders')
    slider_values['threshold'] = cv2.getTrackbarPos('threshold', 'Sliders')
    slider_values['min_angle_threshold'] = cv2.getTrackbarPos('min_angle_threshold', 'Sliders')

def setup_ui(update_callback, analyze_callback):
    """Setup the UI with sliders and initial update."""
    # Create windows
    cv2.namedWindow('ArcDetection', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Sliders', cv2.WINDOW_NORMAL)

    # Create trackbars for parameter adjustment
    cv2.createTrackbar('dp', 'Sliders', slider_values['dp'], 20, update_callback)  # dp/10
    cv2.createTrackbar('Hough Param2', 'Sliders', slider_values['hough_param2'], 150, update_callback)
    cv2.createTrackbar('minLineLength', 'Sliders', slider_values['minLineLength'], 200, update_callback)
    cv2.createTrackbar('maxLineGap', 'Sliders', slider_values['maxLineGap'], 200, update_callback)
    cv2.createTrackbar('min_angle', 'Sliders', slider_values['min_angle'], 90, update_callback)
    cv2.createTrackbar('blur_size', 'Sliders', slider_values['blur_size'], 10, update_callback)
    cv2.createTrackbar('threshold', 'Sliders', slider_values['threshold'], 100, update_callback)
    cv2.createTrackbar('min_angle_threshold', 'Sliders', slider_values['min_angle_threshold'], 90, update_callback)

    # Initial call to update the image
    update_callback()

    print("Press 'Enter' to analyze the entire folder...")

    # Wait until user presses the Enter key (ASCII 13)
    while True:
        key = cv2.waitKey(1) & 0xFF
        if key == 13:  # Enter key
            update_slider_values()  # Update the slider values before analysis
            analyze_callback()
            break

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
        relative_path = os.path.relpath(image_path, os.path.dirname(image_path))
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
    update_slider_values()
    params = (
        slider_values['dp'],
        slider_values['hough_param2'],
        slider_values['minLineLength'],
        slider_values['maxLineGap'],
        slider_values['min_angle'],
        slider_values['blur_size'],
        slider_values['threshold']
    )

    # Process the selected images
    processed_images, _ = process_images(images, image_grays, params, random_images)

    # Display the processed images in a grid
    display_images(processed_images)

def count_images(folders):
    crizzling_count = 0
    no_crizzling_count = 0

    # Supported image file extensions
    image_extensions = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff')

    for folder in folders:
        for root, dirs, files in os.walk(folder):
            for file in files:
                if file.lower().endswith(image_extensions):
                    file_path = os.path.join(root, file)
                    if "no-crizzling" in file_path:
                        no_crizzling_count += 1
                    elif "crizzling" in file_path:
                        crizzling_count += 1

    return crizzling_count, no_crizzling_count

def replace_data_folder(file_path, new_folder):
    # Ensure the new folder ends with a slash for proper replacement
    if not new_folder.endswith('/'):
        new_folder += '/'
    
    # Replace "data/" with the new folder path
    new_file_path = file_path.replace("data/", new_folder)
    
    # Extract the directory path from the new file path
    new_directory = os.path.dirname(new_file_path)
    
    # Create the directory if it doesn't exist
    os.makedirs(new_directory, exist_ok=True)
    
    return new_file_path

def angle_between_lines(line1, line2):
    x1, y1, x2, y2 = line1
    x3, y3, x4, y4 = line2
    angle1 = math.atan2(y2 - y1, x2 - x1)
    angle2 = math.atan2(y4 - y3, x4 - x3)
    angle_diff = abs(angle1 - angle2)
    return min(angle_diff, math.pi - angle_diff)

def detect_lines_and_intersections(image_path):
    # Load the image
    image = cv2.imread(image_path)
    
    # Check if the image is loaded successfully
    if image is None:
        print("Failed to load image:", image_path)
        return None, None
    #image = cv2.resize(image, (0, 0), fx = 0.8, fy = 0.8)
    image = cv2.normalize(image, None, 0, 400.0, cv2.NORM_MINMAX, dtype=cv2.CV_8U)

    # Apply median filtering
    image = cv2.medianBlur(image, 5)  # Adjust kernel size as needed

    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    edges_filename = replace_data_folder(image_path,"integrative-data/line-detection/masks/")
    
    # Detect edges
    edges = detectEdgesScharr(gray, slider_values['blur_size'], slider_values['threshold'])  # Using Scharr operator as default

    cv2.imwrite(edges_filename.replace("\\","/"), edges)

    # Detect lines using Hough Line Transform
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 1, minLineLength=slider_values['minLineLength'], maxLineGap=slider_values['maxLineGap'])

    # Find intersections
    intersections = []

    # Count lines
    line_count = 0

    if lines is not None:
        line_count = len(lines)
        for i in range(len(lines)):
            for j in range(i+1, len(lines)):
                line1 = lines[i][0]
                line2 = lines[j][0]
                angle = angle_between_lines(line1, line2)
                if math.degrees(angle) > slider_values['min_angle_threshold']:
                    x1, y1, x2, y2 = line1
                    x3, y3, x4, y4 = line2
                    denominator = ((y4 - y3)*(x2 - x1)) - ((x4 - x3)*(y2 - y1))
                    if denominator != 0:
                        px = int(((x4 - x3)*(x2*y1 - x1*y2) - (x2 - x1)*(x4*y3 - x3*y4)) / denominator)
                        py = int(((y1 - y2)*(x4*y3 - x3*y4) - (y3 - y4)*(x2*y1 - x1*y2)) / denominator)
                        intersections.append((px, py))

        # Draw the lines
        for line in lines:
            x1, y1, x2, y2 = line[0]
            cv2.line(image, (x1, y1), (x2, y2), (0, 0, 255), 2)

    lines_filename = replace_data_folder(image_path,"integrative-data/line-detection/lines/")
    cv2.imwrite(lines_filename.replace("\\","/"), image)

    # Count intersections (unique points)
    intersection_count = len(set(intersections))

    return edges_filename, lines_filename, intersection_count, line_count

def process_all_images(params):
    """Process all images in the folder and store intersection counts."""
    all_images = [cv2.imread(img) for img in image_filenames]
    all_image_grays = [cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) for img in all_images]

    _, intersections_dict = process_images(all_images, all_image_grays, params, image_filenames)

    # Write the dictionary to a JSON file
    with open('intersections.json', 'w') as f:
        json.dump(intersections_dict, f, indent=4)

def analyze_folder():
    """Analyze the entire folder based on current slider settings."""
    params = (
        slider_values['dp'],
        slider_values['hough_param2'],
        slider_values['minLineLength'],
        slider_values['maxLineGap'],
        slider_values['min_angle'],
        slider_values['blur_size'],
        slider_values['threshold']
    )

    # Process all images in the folder to create masks
    process_all_images(params)

# Select folders and process images
print("Starting folder selection...")
folders = select_folders(default_folder=input_folder)
print("Folder selection completed.")
print("Selected folders:", folders)

# Populate image_filenames with images from selected folders
for folder in folders:
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff')):
                image_filenames.append(os.path.join(root, file))

# Randomly select 16 images from the list (4x4 grid) for display
random_images = random.sample(image_filenames, 16)

# Load the selected images
images = [cv2.imread(img) for img in random_images]
image_grays = [cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) for img in images]

# Set up the UI for displaying and adjusting the 16 random images
setup_ui(update_line_detection, analyze_folder)

# Initialize results list
results = []

# Iterate over each folder in the list
for folder in folders:
    for root, dirs, files in os.walk(folder):
        for filename in files:
            image_path = os.path.join(root, filename).replace("\\","/")
            edges_filename, lines_filename, intersection_count, line_count = detect_lines_and_intersections(image_path)

            results.append((image_path, edges_filename, lines_filename, line_count, intersection_count, filename))

# Sort results by intersection count in descending order
results_sorted = sorted(results, key=lambda x: x[4], reverse=False)

# Format results into a markdown table
markdown_table = "| Image | Edges | Detection | Lines | Intersections |\n"
markdown_table += "|-------|----|----|---- |----|\n"
# Get the current directory
current_directory = os.getcwd()

for image_path, edges_filename, lines_filename, line_count, intersection_count, filename in results_sorted:
    image_rel_path = os.path.relpath(image_path, current_directory)
    image_rel_path = image_rel_path.replace("\\", "/")
    edge_rel_path = os.path.relpath(edges_filename, current_directory)
    edge_rel_path = edge_rel_path.replace("\\", "/")
    lines_rel_path = os.path.relpath(lines_filename, current_directory)
    lines_rel_path = lines_rel_path.replace("\\", "/")
    markdown_table += f"| ![[{image_rel_path} ]] | ![[{edge_rel_path} ]] | ![[{lines_rel_path} ]] | {line_count} | {intersection_count} |\n"

# Print markdown table
print("\nMarkdown Table:")
print(markdown_table)

markdown_file = 'line_detection_results1.md'

# Write the markdown table to the file
with open(markdown_file, 'w') as f:
    f.write(markdown_table)

print(f"Markdown table saved to '{markdown_file}'")

count_wrong = 0
crizzlingCount, noCrizzlingCount = count_images(folders)
totalImages = crizzlingCount + noCrizzlingCount

# Iterate through the results_sorted. If image path contains the string "no-crizzling" and it is in the top noCrizzlingCount, it is in the wrong place because it shouldn't have any intersection
for i, (image_path, edges_filename, lines_filename, line_count, intersection_count, filename) in enumerate(results_sorted[:noCrizzlingCount], start=1):
    if "no-crizzling" in image_path:
        print(f"WRONG: Image {filename} appears in the first items.")
        count_wrong += 1

reliability = 1 - (count_wrong / totalImages)
print("reliability: " + str(reliability))
