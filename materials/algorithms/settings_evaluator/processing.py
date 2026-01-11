import os
import cv2
import numpy as np
from line_detection import detect_edges
from intersection_detection import find_line_intersections



def process_images(images, image_grays, params, image_paths, slider_values,main_folder,mask_folder):
    dp, hough_param2, minLineLength, maxLineGap, min_angle, blur_size, threshold = params
    dp = max(dp, 1)

    processed_images = []
    intersections_dict = {}

    for idx, (original_image, image_gray, image_path) in enumerate(zip(images, image_grays, image_paths)):
        #print(f"Processing image: {image_path}")  # Debugging print statement
        edges = detect_edges(image_gray, blur_size, threshold)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=hough_param2, minLineLength=minLineLength, maxLineGap=maxLineGap)

        output_image = original_image.copy()
        mask_image = np.zeros_like(original_image)
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                cv2.line(output_image, (x1, y1), (x2, y2), (0, 0, 255), 2)
                cv2.line(mask_image, (x1, y1), (x2, y2), (255, 255, 255), 4)

        relative_path = os.path.relpath(image_path, main_folder)
        #relative_path = os.path.relpath(image_path, os.path.dirname(image_path))
        mask_image_filename = os.path.join(mask_folder, relative_path)
        os.makedirs(os.path.dirname(mask_image_filename), exist_ok=True)
        cv2.imwrite(mask_image_filename, mask_image)

        intersections = find_line_intersections(lines, min_angle)
        for point in intersections:
            cv2.circle(output_image, point, 5, (0, 255, 0), -1)

        num_intersections = len(intersections)
        processed_images.append((original_image, output_image, mask_image, num_intersections, image_path))
        intersections_dict[image_path] = num_intersections

    # Sort images first by the number of intersections and then by the presence of "no-crizzling" in the filename
    processed_images.sort(key=lambda x: (x[3], 'no-crizzling' not in x[4]), reverse=True)

    return processed_images, intersections_dict


def process_single_image(original_image, params, image_path, main_folder,mask_folder):
    image_gray = cv2.cvtColor(original_image, cv2.COLOR_BGR2GRAY)
    dp, hough_param2, minLineLength, maxLineGap, min_angle, blur_size, threshold = params
    dp = max(dp, 1)

    #print(f"Processing image: {image_path}")  # Debugging print statement
    edges = detect_edges(image_gray, blur_size, threshold)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=hough_param2, minLineLength=minLineLength, maxLineGap=maxLineGap)

    output_image = original_image.copy()
    mask_image = np.zeros_like(original_image)
    if lines is not None:
        for line in lines:
            x1, y1, x2, y2 = line[0]
            cv2.line(output_image, (x1, y1), (x2, y2), (0, 0, 255), 2)
            cv2.line(mask_image, (x1, y1), (x2, y2), (255, 255, 255), 4)

    relative_path = os.path.relpath(image_path, main_folder)
    mask_image_filename = os.path.join(mask_folder, relative_path)
    os.makedirs(os.path.dirname(mask_image_filename), exist_ok=True)
    cv2.imwrite(mask_image_filename, mask_image)

    intersections = find_line_intersections(lines, min_angle)
    for point in intersections:
        cv2.circle(output_image, point, 5, (0, 255, 0), -1)

    num_intersections = len(intersections)
    num_lines = lines.size if lines is not None else 0
    return output_image, mask_image, num_intersections, num_lines



def update_slider_values(slider_values):
    slider_values['dp'] = cv2.getTrackbarPos('dp', 'Settings')
    slider_values['hough_param2'] = cv2.getTrackbarPos('Hough Param2', 'Settings')
    slider_values['minLineLength'] = cv2.getTrackbarPos('minLineLength', 'Settings')
    slider_values['maxLineGap'] = cv2.getTrackbarPos('maxLineGap', 'Settings')
    slider_values['min_angle'] = cv2.getTrackbarPos('min_angle', 'Settings')
    slider_values['blur_size'] = cv2.getTrackbarPos('blur_size', 'Settings')
    slider_values['threshold'] = cv2.getTrackbarPos('threshold', 'Settings')
    slider_values['min_angle_threshold'] = cv2.getTrackbarPos('min_angle_threshold', 'Settings')
    slider_values['vote'] = cv2.getTrackbarPos('vote', 'Settings')
