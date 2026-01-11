import cv2
import numpy as np
import matplotlib.pyplot as plt

# Load the image
image_path = '../data/real/data/147.jpg'
original_image = cv2.imread(image_path)
image_gray = cv2.cvtColor(original_image, cv2.COLOR_BGR2GRAY)

# Callback function for trackbars
def update(_):
    canny_thresh1 = cv2.getTrackbarPos('Canny Thresh1', 'ArcDetection')
    canny_thresh2 = cv2.getTrackbarPos('Canny Thresh2', 'ArcDetection')
    dp = cv2.getTrackbarPos('dp', 'ArcDetection')
    minDist = cv2.getTrackbarPos('minDist', 'ArcDetection')
    hough_param1 = cv2.getTrackbarPos('Hough Param1', 'ArcDetection')
    hough_param2 = cv2.getTrackbarPos('Hough Param2', 'ArcDetection')
    minRadius = cv2.getTrackbarPos('minRadius', 'ArcDetection')
    maxRadius = cv2.getTrackbarPos('maxRadius', 'ArcDetection')
    
    dp = max(dp, 1)  # Ensure dp is at least 1 to avoid zero division error
    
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
    intersections = find_line_intersections(lines)
    for point in intersections:
        cv2.circle(output_image, point, 5, (0, 255, 0), -1)  # Green color for intersections

    cv2.imshow('ArcDetection', output_image)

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

# Create a window
cv2.namedWindow('ArcDetection')

# Create trackbars for parameter adjustment
cv2.createTrackbar('Canny Thresh1', 'ArcDetection', 50, 350, update)
cv2.createTrackbar('Canny Thresh2', 'ArcDetection', 0, 1000, update)
cv2.createTrackbar('dp', 'ArcDetection', 0, 40, update)  # dp/10
cv2.createTrackbar('minDist', 'ArcDetection', 0, 200, update)
cv2.createTrackbar('Hough Param1', 'ArcDetection', 0, 250, update)
cv2.createTrackbar('Hough Param2', 'ArcDetection', 60, 150, update)
cv2.createTrackbar('minRadius', 'ArcDetection', 80, 200, update)
cv2.createTrackbar('maxRadius', 'ArcDetection', 100, 200, update)

# Initial call to update the image
update(0)

# Wait until user exits the window
cv2.waitKey(0)
cv2.destroyAllWindows()
