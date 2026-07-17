import os
import cv2
import numpy as np
import math
from folder_selector import select_folders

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

def detectEdgesSobel(img): 
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(img, (5, 5), 0)

    # Compute gradients using Sobel operator
    grad_x = cv2.Sobel(blurred, cv2.CV_64F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(blurred, cv2.CV_64F, 0, 1, ksize=3)

    # Compute gradient magnitude
    gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)

    # Normalize gradient magnitude to 8-bit for display
    gradient_magnitude_normalized = cv2.normalize(gradient_magnitude, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)

    # Apply thresholding to get binary edge map
    threshold = 50  # Adjust this threshold as needed
    edges = cv2.threshold(gradient_magnitude_normalized, threshold, 255, cv2.THRESH_BINARY)[1]
    return edges

def detectEdgesCanny(img, threshold1=50, threshold2=150): 
    # Invert the image to highlight darker regions
    inverted = cv2.bitwise_not(img)

    # Threshold the inverted image to isolate darker regions
    _, darker_regions = cv2.threshold(inverted, 50, 255, cv2.THRESH_BINARY)

    # Apply Canny edge detection
    edges = cv2.Canny(darker_regions, threshold1, threshold2, apertureSize=3, L2gradient=True)
    return edges

def detectEdgesScharr(img):
    
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(img, (5, 5), 0)

    # Compute gradients using Scharr operator
    grad_x = cv2.Scharr(blurred, cv2.CV_64F, 1, 0)
    grad_y = cv2.Scharr(blurred, cv2.CV_64F, 0, 1)

    # Compute gradient magnitude
    gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)

    # Normalize gradient magnitude to 8-bit for display
    gradient_magnitude_normalized = cv2.normalize(gradient_magnitude, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)

    # Apply thresholding to get binary edge map
    threshold = 50  # Adjust this threshold as needed
    edges = cv2.threshold(gradient_magnitude_normalized, threshold, 255, cv2.THRESH_BINARY)[1]
    return edges

def detecteEdgesRobertCross(img):
    # Apply Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(img, (5, 5), 0)

    # Compute gradients using Roberts Cross operator
    kernel_x = np.array([[1, 0],
                        [0, -1]])
    kernel_y = np.array([[0, 1],
                        [-1, 0]])
    grad_x = cv2.filter2D(blurred, -1, kernel_x)
    grad_y = cv2.filter2D(blurred, -1, kernel_y)

    # Compute gradient magnitude
    gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)

    # Normalize gradient magnitude to 8-bit for display
    gradient_magnitude_normalized = cv2.normalize(gradient_magnitude, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)

    # Apply thresholding to get binary edge map
    threshold = 50  # Adjust this threshold as needed
    edges = cv2.threshold(gradient_magnitude_normalized, threshold, 255, cv2.THRESH_BINARY)[1]

    return edges

# Function to detect lines and intersections in an image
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
    #edges = detecteEdgesRobertCross(gray) # doesn't work
    edges = detectEdgesScharr(gray) #99% con minLineLength=55, maxLineGap=3
    #edges = detectEdgesSobel(gray) #98% con minLineLength=50, maxLineGap=3
    #edges = detectEdgesCanny(gray) #98%  con  minLineLength=30, maxLineGap=4

    cv2.imwrite(edges_filename.replace("\\","/"), edges)

    # Detect lines using Hough Line Transform
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 1, minLineLength=55, maxLineGap=3)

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
                if math.degrees(angle) > min_angle_threshold:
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

input_folder = "../data/"
min_angle_threshold=30

# Initialize results list
results = []
# List of folders to iterate over
folders = []
print("Starting folder selection...")
folders = select_folders(default_folder=input_folder)
print("Folder selection completed.")
print("Selected folders:", folders)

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
