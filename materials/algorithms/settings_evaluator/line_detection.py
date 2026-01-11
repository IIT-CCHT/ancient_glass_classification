import cv2
import numpy as np

def detect_edges(img, blur_size, threshold):
    blur_size = max(1, blur_size // 2 * 2 + 1)
    blurred = cv2.GaussianBlur(img, (blur_size, blur_size), 0)
    grad_x = cv2.Scharr(blurred, cv2.CV_64F, 1, 0)
    grad_y = cv2.Scharr(blurred, cv2.CV_64F, 0, 1)
    gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
    gradient_magnitude_normalized = cv2.normalize(gradient_magnitude, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)
    edges = cv2.threshold(gradient_magnitude_normalized, threshold, 255, cv2.THRESH_BINARY)[1]
    return edges
