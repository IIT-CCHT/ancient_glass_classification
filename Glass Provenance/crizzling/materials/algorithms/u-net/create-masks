import os
import cv2
import numpy as np
from folder_selector import select_folders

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

def fillInsideEdges(img, edges):
    # Invert the edges to create a mask
    mask = cv2.bitwise_not(edges)
    
    # Find contours in the mask
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Create an empty image to draw the filled contours
    filled_img = img.copy()
    
    # Fill the contours with a darker color
    for contour in contours:
        cv2.drawContours(filled_img, [contour], -1, (0, 0, 0), thickness=cv2.FILLED)
    
    filled_img = createmask(filled_img)
    return filled_img

def createmask(image):
    # Threshold the grayscale image to create a binary mask
    _, binary_mask = cv2.threshold(image, 1, 255, cv2.THRESH_BINARY)

    # Apply the binary mask to the mask image
    return binary_mask

# Function to detect lines and intersections in an image
def detect_lines_and_intersections(image_path, edges_folder, filled_folder):
    # Load the image
    image = cv2.imread(image_path)
    
    # Check if the image is loaded successfully
    if image is None:
        print("Failed to load image:", image_path)
        return
    
    # Check if the image_path contains "no-crizzling"
    if "no-crizzling" in image_path:
        # Create a total black image of the same dimensions
        black_image = np.zeros_like(image)
        
        # Save the black image
        relative_path = os.path.relpath(image_path, input_folder)
        black_image_filename = os.path.join(filled_folder, relative_path)  # Adjust the path if needed
        os.makedirs(os.path.dirname(black_image_filename), exist_ok=True)
        cv2.imwrite(black_image_filename, black_image)
        return

    # Normalize the image
    image = cv2.normalize(image, None, 0, 400.0, cv2.NORM_MINMAX, dtype=cv2.CV_8U)

    # Apply median filtering
    image = cv2.medianBlur(image, 5)  # Adjust kernel size as needed

    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Detect edges
    edges = detectEdgesScharr(gray)
    
    # Fill inside the edges
    filled_image = fillInsideEdges(image, edges)
    
    # Save the edges and filled images
    relative_path = os.path.relpath(image_path, input_folder)
    edges_filename = os.path.join(edges_folder, relative_path)
    filled_filename = os.path.join(filled_folder, relative_path)
    
    os.makedirs(os.path.dirname(edges_filename), exist_ok=True)
    os.makedirs(os.path.dirname(filled_filename), exist_ok=True)
    
    cv2.imwrite(edges_filename, edges)
    cv2.imwrite(filled_filename, filled_image)

input_folder = "../data"
edges_folder = "../integrative-data/edges/"
filled_folder = "../integrative-data/masks/"

# Create edges folder if it does not exist
os.makedirs(edges_folder, exist_ok=True)
os.makedirs(filled_folder, exist_ok=True)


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
            if filename.endswith('.jpg') or filename.endswith('.jpeg') or filename.endswith('.png'):
                image_path = os.path.join(root, filename)
                detect_lines_and_intersections(image_path, edges_folder,filled_folder)



