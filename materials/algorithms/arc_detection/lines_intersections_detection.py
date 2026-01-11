import cv2
import numpy as np
import matplotlib.pyplot as plt

# Load the image
image_path = '../data/real/data/129.jpg'
original_image = cv2.imread(image_path)
image_gray = cv2.cvtColor(original_image, cv2.COLOR_BGR2GRAY)

# Chosen parameter values
canny_thresh1 = 134
canny_thresh2 = 561
dp = 16
minDist = 0
hough_param1 = 200
hough_param2 = 68
minRadius = 19
maxRadius = 9

# Detect edges using the chosen parameters
edges = cv2.Canny(image_gray, canny_thresh1, canny_thresh2)
lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=hough_param2, minLineLength=minRadius, maxLineGap=maxRadius)

# Create a copy of the original image to draw on
output_image = original_image.copy()

# Draw the detected lines (representing arcs) on the image
if lines is not None:
    for line in lines:
        x1, y1, x2, y2 = line[0]
        cv2.line(output_image, (x1, y1), (x2, y2), (0, 0, 255), 2)  # Red color for lines

# Function to find intersections of lines
def find_line_intersections(lines):
    intersections = []
    if lines is None:
        return intersections

    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            line1 = lines[i][0]
            line2 = lines[j][0]
            intersection = compute_line_intersection(line1, line2)
            if intersection is not None:
                intersections.append(intersection)
    return intersections

def compute_line_intersection(line1, line2):
    x1, y1, x2, y2 = line1
    x3, y3, x4, y4 = line2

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

# Detect and draw intersections
intersections = find_line_intersections(lines)
for point in intersections:
    cv2.circle(output_image, point, 5, (0, 255, 0), -1)  # Green color for intersections

# Plot the original and processed images side by side
plt.figure(figsize=(20, 10))
plt.subplot(1, 2, 1)
plt.imshow(cv2.cvtColor(original_image, cv2.COLOR_BGR2RGB))
plt.title("Original Image")
plt.axis('off')

plt.subplot(1, 2, 2)
plt.imshow(cv2.cvtColor(output_image, cv2.COLOR_BGR2RGB))
plt.title("Image with Lines and Intersections")
plt.axis('off')

plt.show()
