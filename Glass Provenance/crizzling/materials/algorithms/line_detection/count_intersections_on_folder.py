import os
import cv2
import numpy as np
import math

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
def detect_lines_and_intersections(image_path, edges_folder, lines_folder):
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

    # Save edges image with "dr_" prefix
    basename = os.path.basename(image_path)
    edges_filename = os.path.join(edges_folder, "edges_" + basename)
    

    # Detect edges
    #edges = detecteEdgesRobertCross(gray) # doesn't work
    edges = detectEdgesScharr(gray) #99% con minLineLength=55, maxLineGap=3
    #edges = detectEdgesSobel(gray) #98% con minLineLength=50, maxLineGap=3
    #edges = detectEdgesCanny(gray) #98%  con  minLineLength=30, maxLineGap=4

    cv2.imwrite(edges_filename, edges)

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

    # Save detected lines image with "ln_" prefix
    lines_filename = os.path.join(lines_folder, "ln_" + basename)
    cv2.imwrite(lines_filename, image)

    # Count intersections (unique points)
    intersection_count = len(set(intersections))

    return edges_filename, lines_filename, intersection_count, line_count

fake = True
# Folder containing images
if (fake):
    input_folder = '../data/fake-midjourney/data/'
    edges_folder = './output/fake/edges/'
    line_folder = './output/fake/lines/'
else:
    input_folder = '../data/real/data/'
    edges_folder = './output/real/edges/'
    line_folder = './output/real/lines/'
min_angle_threshold=30

# Create output folders if they don't exist
os.makedirs(edges_folder, exist_ok=True)
os.makedirs(line_folder, exist_ok=True)

# Initialize results list
results = []

# Iterate over images in the folder
for filename in os.listdir(input_folder):
    if filename.endswith('.jpg') or filename.endswith('.jpeg') or filename.endswith('.png'):
        image_path = os.path.join(input_folder, filename)
        edges_filename, lines_filename, intersection_count, line_count = detect_lines_and_intersections(image_path, edges_folder, line_folder)
        results.append((image_path, edges_filename, lines_filename, line_count, intersection_count,filename))

# Sort results by intersection count in descending order
results_sorted = sorted(results, key=lambda x: x[4], reverse=False)

# Format results into a markdown table
markdown_table = "| Image | Edges | Detection | Lines | Intersections |\n"
markdown_table += "|-------|----|----|---- |----|\n"
for image_path,  edges_filename, lines_filename, line_count, intersection_count,filename in results_sorted:
    markdown_table += f"| ![[{image_path} ]] | ![[{edges_filename} ]] | ![[{lines_filename} ]] | {line_count} | {intersection_count} |\n"



# Print markdown table
print("\nMarkdown Table:")
print(markdown_table)

# Define the file path
if (fake):
    markdown_file = 'line_detection_results_fake.md'
else: 
    markdown_file = 'line_detection_results.md'

# Write the markdown table to the file
with open(markdown_file, 'w') as f:
    f.write(markdown_table)

print(f"Markdown table saved to '{markdown_file}'")

count_wrong=0
if (fake):
    numberWithNoCrizzling=454
    totalImages=710
else:
    numberWithNoCrizzling=118
    totalImages=185

# Iterate through the first numberWithNoCrizzling items of results_sorted
for i, (image_path, edges_filename, lines_filename, intersection_count, line_count,filename) in enumerate(results_sorted[:numberWithNoCrizzling], start=1):
    # Extract image number from filename
    image_number = int(filename.split('.')[0])
    
    # Check if the image number is less than numberWithNoCrizzling
    if image_number > numberWithNoCrizzling:
        print(f"WRONG: Image {filename} appears in the first items.")
        count_wrong=count_wrong+1

reliability=1-(count_wrong/totalImages)
print ("reliability: "+ str(reliability))