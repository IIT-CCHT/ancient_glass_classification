import cv2
import numpy as np
import matplotlib.pyplot as plt

def preprocess_image(image_path, min_contour_area=50):
    # Load the image
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    
    # Apply histogram equalization
    equ = cv2.equalizeHist(image)
    
    # Apply Gaussian blur
    blurred = cv2.GaussianBlur(equ, (5, 5), 0)
    
    # Apply Sobel edge detection
    sobelx = cv2.Sobel(blurred, cv2.CV_64F, 1, 0, ksize=5)
    sobely = cv2.Sobel(blurred, cv2.CV_64F, 0, 1, ksize=5)
    sobel = np.sqrt(sobelx**2 + sobely**2)
    sobel = np.uint8(np.absolute(sobel))
    
    # Apply Canny edge detection
    edges = cv2.Canny(sobel, 50, 150)
    
    # Morphological operations to enhance lines (closing)
    kernel = np.ones((3, 3), np.uint8)
    closing = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel, iterations=2)
    
    return image, closing

def detect_and_draw_contours(image, edges, min_contour_area=50):
    # Find contours
    contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    
    # Filter contours by area
    filtered_contours = [contour for contour in contours if cv2.contourArea(contour) > min_contour_area]

    # Draw the contours on the original image
    output_image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    cv2.drawContours(output_image, filtered_contours, -1, (0, 255, 0), 2)

    return output_image

# Preprocess and detect contours in the first image (img0)
img0_path = 'E:/iit/iitGit/algorithms/data/real/binary-dataset/no-crizzling/97.jpg'
img0, thick_edges_img0 = preprocess_image(img0_path, min_contour_area=1000)
output_img0 = detect_and_draw_contours(img0, thick_edges_img0, min_contour_area=1000)

# Preprocess and detect contours in the second image (img1)
img1_path = 'E:/iit/iitGit/algorithms/data/real/binary-dataset/crizzling/Image00004_1_1.jpg'
img1, thick_edges_img1 = preprocess_image(img1_path, min_contour_area=200)
output_img1 = detect_and_draw_contours(img1, thick_edges_img1, min_contour_area=200)

# Display the results
plt.figure(figsize=(20, 10))

# img0
plt.subplot(1, 2, 1)
plt.imshow(cv2.cvtColor(output_img0, cv2.COLOR_BGR2RGB))
plt.title('img0 - Detected Curves')
plt.axis('off')

# img1
plt.subplot(1, 2, 2)
plt.imshow(cv2.cvtColor(output_img1, cv2.COLOR_BGR2RGB))
plt.title('img1 - Detected Curves')
plt.axis('off')

plt.show()
