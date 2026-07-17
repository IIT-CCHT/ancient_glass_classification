import os
import cv2
import numpy as np
import random
import joblib
from sklearn.linear_model import LinearRegression
from scipy.optimize import minimize
from folder_selector import select_folders

main_folder = "../data/unet-dataset/images-vasi/"
mask_folder = '../data/unet-dataset/masks-vasi/'
model_filename = "mask_model_vasi.pkl"

slider_values = {
    'lum_alpha': 10,     # Luminosity normalization alpha (scaled by 10)
    'lum_beta': 1,       # Luminosity normalization beta
    'morph_k': 6,        # Morph kernel size
    'thresh_val': 25,    # Threshold value
    'open_k': 3,         # Open kernel size
    'canny_low': 31,     # Canny low threshold
    'canny_high': 13,    # Canny high threshold
    'hough_thresh': 5,   # Hough transform threshold
    'min_len': 13,       # Min line length
    'max_gap': 1,        # Max line gap
    'erode_size': 1,     # Erosion size
    'dilate_size': 1,    # Dilation size
    'min_area': 99,     # Min area for connected components
    'median_k': 2,       # Median filter kernel size
    'close_size': 2      # Closing kernel size
}

initial_slider_values = slider_values.copy()
randomizing_percent = 20

window_width = 1920
window_height = 1080
slider_width = 400
grid_size = 4
padding = 20
label_height = 30
gap_between_images = 10
available_width = window_width - slider_width - (grid_size + 1) * padding
available_height = window_height - (grid_size + 1) * padding - grid_size * label_height
image_width = available_width // (grid_size * 2) - gap_between_images // 2
image_height = available_height // grid_size
image_size = min(image_width, image_height)

random_images = []
images = []
image_grays = []
image_filenames = []

last_trackbar = None
mouse_pressed = False
settings_votes = []

def normalize_luminosity(image, alpha, beta):
    return cv2.convertScaleAbs(image, alpha=alpha / 10.0, beta=beta)

def black_hat_transform(image, lum_alpha, lum_beta, morph_k, thresh_val, open_k, canny_low, canny_high, hough_thresh, min_len, max_gap, erode_size, dilate_size, min_area, median_k, close_size):
    # Normalize luminosity
    image = normalize_luminosity(image, lum_alpha, lum_beta)

    # Convert to grayscale
    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Apply black-hat transformation
    kernel_morph = cv2.getStructuringElement(cv2.MORPH_RECT, (morph_k, morph_k))
    black_hat = cv2.morphologyEx(gray_image, cv2.MORPH_BLACKHAT, kernel_morph)
    
    # Ensure median_k is odd
    if median_k % 2 == 0:
        median_k += 1

    # Apply median filtering
    median_filtered = cv2.medianBlur(black_hat, median_k)
    
    # Apply thresholding to get binary image
    _, binary_image = cv2.threshold(median_filtered, thresh_val, 255, cv2.THRESH_BINARY)
    
    # Apply morphological opening to remove small white dots (noise) with specified kernel size
    kernel_open = np.ones((open_k, open_k), np.uint8)
    opened_image = cv2.morphologyEx(binary_image, cv2.MORPH_OPEN, kernel_open)
    
    # Remove isolated white dots using connected components
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(opened_image, connectivity=8)
    cleaned_image = np.zeros_like(opened_image)
    for i in range(1, num_labels):  # Skip the background component (label 0)
        if stats[i, cv2.CC_STAT_AREA] >= min_area:
            cleaned_image[labels == i] = 255
    
    # Apply morphological closing
    kernel_closing = cv2.getStructuringElement(cv2.MORPH_RECT, (close_size, close_size))
    closed_image = cv2.morphologyEx(cleaned_image, cv2.MORPH_CLOSE, kernel_closing)
    
    # Apply erosion and dilation
    if erode_size > 0:
        kernel_erosion = cv2.getStructuringElement(cv2.MORPH_RECT, (erode_size, erode_size))
        closed_image = cv2.erode(closed_image, kernel_erosion, iterations=1)
    
    if dilate_size > 0:
        kernel_dilation = cv2.getStructuringElement(cv2.MORPH_RECT, (dilate_size, dilate_size))
        cleaned_image = cv2.dilate(closed_image, kernel_dilation, iterations=1)
    
    # Edge detection
    edges = cv2.GaussianBlur(cleaned_image, (3, 3), 0)
    edges = cv2.Canny(edges, canny_low, canny_high)
    
    # Hough Line Transform to detect lines
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=hough_thresh, minLineLength=min_len, maxLineGap=max_gap)
    
    # Create an empty image to draw lines
    line_image = np.zeros_like(gray_image)
    
    # Draw lines on the empty image
    if lines is not None:
        for line in lines:
            x1, y1, x2, y2 = line[0]
            cv2.line(line_image, (x1, y1), (x2, y2), 255, 2)
    
    # Combine black-hat result with line detection
    combined_image = cv2.bitwise_or(cleaned_image, line_image)
    
    return black_hat, opened_image, line_image, combined_image

def randomize_slider_values():
    global slider_values
    for key, value in initial_slider_values.items():
        range_min = int(value * (1 - randomizing_percent / 100))
        range_max = int(value * (1 + randomizing_percent / 100))
        slider_values[key] = random.randint(range_min, range_max)
    update_sliders()

def update_sliders():
    for name, val in slider_values.items():
        cv2.setTrackbarPos(name, 'Settings', int(val))

def update_line_detection(val=None):
    print(f"Updated slider values: {slider_values}")
    params = (
        slider_values['lum_alpha'],
        slider_values['lum_beta'],
        slider_values['morph_k'],
        slider_values['thresh_val'],
        slider_values['open_k'],
        slider_values['canny_low'],
        slider_values['canny_high'],
        slider_values['hough_thresh'],
        slider_values['min_len'],
        slider_values['max_gap'],
        slider_values['erode_size'],
        slider_values['dilate_size'],
        slider_values['min_area'],
        slider_values['median_k'],
        slider_values['close_size']
    )

    processed_images = process_images(images, image_grays, params, random_images)
    sorted_images = sort_images_by_white_pixels(processed_images)
    box_colors = display_images(sorted_images)
    red_boxes_count = sum(1 for color in box_colors if color == (0, 0, 255))
    proposed_vote = 10 - (red_boxes_count // 2)
    print("proposed vote: " + str(proposed_vote))
    update_vote_window()

def sort_images_by_white_pixels(processed_images):
    return sorted(processed_images, key=lambda x: np.sum(x[1] == 255), reverse=True)

def process_images(images, image_grays, params, image_paths):
    processed_images = []
    for image, gray_image, path in zip(images, image_grays, image_paths):
        black_hat, opened_image, line_image, combined_image = black_hat_transform(
            image, *params)
        processed_images.append((image, combined_image, opened_image, 0, path))  # Include the image path
    return processed_images

def display_images(processed_images):
    grid_image = np.ones((window_height, window_width - slider_width, 3), dtype=np.uint8) * 255
    total_images = len(processed_images)

    # Step 1: Skip images marking no box while "no-crizzling" is found
    first_no_crizzling_index = -1
    for idx, (_, _, _, _, image_path) in enumerate(processed_images):
        if "no-crizzling" in image_path:
            first_no_crizzling_index = idx
            break

    if first_no_crizzling_index != -1:
        # Check if all subsequent images have "no-crizzling"
        all_following_no_crizzling = all(
            "no-crizzling" in image_path
            for _, _, _, _, image_path in processed_images[first_no_crizzling_index:]
        )
    else:
        all_following_no_crizzling = False

    # Initialize box colors to None
    box_colors = [None] * total_images

    if first_no_crizzling_index == -1:
        # If no "no-crizzling" images, no boxes needed
        pass
    elif all_following_no_crizzling:
        # Mark all subsequent images green
        for idx in range(first_no_crizzling_index, total_images):
            box_colors[idx] = (0, 255, 0)  # Green
    else:
        # Mark the first "no-crizzling" image red
        box_colors[first_no_crizzling_index] = (0, 0, 255)  # Red

        # Mark from the end to the first "no-crizzling" image
        for idx in range(total_images - 1, first_no_crizzling_index, -1):
            if "no-crizzling" in processed_images[idx][4]:
                box_colors[idx] = (0, 255, 0)  # Green
            else:
                box_colors[idx] = (0, 0, 255)  # Red
                # Mark all other images between first_no_crizzling_image_index and this index red
                for j in range(first_no_crizzling_index + 1, idx):
                    box_colors[j] = (0, 0, 255)  # Red
                break

    for idx, ((original_image, processed_image, mask_image, num_intersections, image_path), box_color) in enumerate(zip(processed_images, box_colors)):
        row = idx // grid_size
        col = idx % grid_size
        original_image_resized = cv2.resize(original_image, (image_size, image_size), interpolation=cv2.INTER_AREA)
        processed_image_resized = cv2.resize(processed_image, (image_size, image_size), interpolation=cv2.INTER_AREA)
        x_offset = col * (image_size * 2 + padding + gap_between_images) + padding
        y_offset = row * (image_size + label_height + padding) + padding

        grid_image[y_offset:y_offset + image_size, x_offset:x_offset + image_size] = original_image_resized

        # Ensure processed_image_resized has 3 channels
        if len(processed_image_resized.shape) == 2:
            processed_image_resized = cv2.cvtColor(processed_image_resized, cv2.COLOR_GRAY2BGR)

        grid_image[y_offset:y_offset + image_size, x_offset + image_size + gap_between_images:x_offset + image_size * 2 + gap_between_images] = processed_image_resized

        # Draw the box around the original image
        if box_color is not None:
            cv2.rectangle(grid_image, (x_offset, y_offset), (x_offset + image_size, y_offset + image_size), box_color, 3)
            # Draw the box around the processed image
            cv2.rectangle(grid_image, (x_offset + image_size + gap_between_images, y_offset), (x_offset + image_size * 2 + gap_between_images, y_offset + image_size), box_color, 3)

    cv2.imshow('Processed Images', grid_image)
    update_vote_window()
    return box_colors



def setup_ui(update_callback):
    cv2.namedWindow('Processed Images', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Settings', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Vote', cv2.WINDOW_NORMAL)
    #normalization
    cv2.createTrackbar('lum_alpha', 'Settings', int(slider_values['lum_alpha']), 30, lambda val: trackbar_callback('lum_alpha', val))
    cv2.createTrackbar('lum_beta', 'Settings', int(slider_values['lum_beta']), 255, lambda val: trackbar_callback('lum_beta', val))
    
    #create_text_box('Settings', 'Black Hat')
    cv2.createTrackbar('morph_k', 'Settings', int(slider_values['morph_k']), 60, lambda val: trackbar_callback('morph_k', val))
    cv2.createTrackbar('thresh_val', 'Settings', int(slider_values['thresh_val']), 255, lambda val: trackbar_callback('thresh_val', val))
    cv2.createTrackbar('open_k', 'Settings', int(slider_values['open_k']), 30, lambda val: trackbar_callback('open_k', val))
    
    #create_text_box('Settings', 'Line Detection')
    cv2.createTrackbar('canny_low', 'Settings', int(slider_values['canny_low']), 255, lambda val: trackbar_callback('canny_low', val))
    cv2.createTrackbar('canny_high', 'Settings', int(slider_values['canny_high']), 255, lambda val: trackbar_callback('canny_high', val))
    cv2.createTrackbar('hough_thresh', 'Settings', int(slider_values['hough_thresh']), 100, lambda val: trackbar_callback('hough_thresh', val))
    cv2.createTrackbar('min_len', 'Settings', int(slider_values['min_len']), 100, lambda val: trackbar_callback('min_len', val))
    cv2.createTrackbar('max_gap', 'Settings', int(slider_values['max_gap']), 100, lambda val: trackbar_callback('max_gap', val))
    
    #create_text_box('Settings', 'Erosion/Dilation')
    cv2.createTrackbar('erode_size', 'Settings', int(slider_values['erode_size']), 30, lambda val: trackbar_callback('erode_size', val))
    cv2.createTrackbar('dilate_size', 'Settings', int(slider_values['dilate_size']), 30, lambda val: trackbar_callback('dilate_size', val))
    
    #create_text_box('Settings', 'Noise Removal')
    cv2.createTrackbar('min_area', 'Settings', int(slider_values['min_area']), 1000, lambda val: trackbar_callback('min_area', val))
    cv2.createTrackbar('median_k', 'Settings', int(slider_values['median_k']), 10, lambda val: trackbar_callback('median_k', val))
    cv2.createTrackbar('close_size', 'Settings', int(slider_values['close_size']), 30, lambda val: trackbar_callback('close_size', val))

    create_vote_window()
    print("Adjust the sliders to change parameters. Use the vote slider to rate the settings. Press 'Esc' to exit...")

    update_callback()

def create_text_box(window_name, text):
    img = np.zeros((30, 300, 3), np.uint8)
    cv2.putText(img, text, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.imshow(window_name, img)

def create_vote_window():
    vote_window = np.ones((500, 300, 3), dtype=np.uint8) * 255
    for i in range(1, 11):
        y_pos = i * 35
        cv2.putText(vote_window, str(i), (90, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    cv2.rectangle(vote_window, (10, 420), (290, 490), (255, 255, 255), -1)
    
    cv2.putText(vote_window, "Proposed Vote:", (10, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    cv2.putText(vote_window, "0", (10, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    cv2.imshow('Vote', vote_window)
    cv2.setMouseCallback('Vote', on_vote_mouse)

def update_vote_window():
    vote_window = np.ones((500, 300, 3), dtype=np.uint8) * 255
    for i in range(1, 11):
        y_pos = i * 35
        cv2.putText(vote_window, str(i), (90, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    cv2.rectangle(vote_window, (10, 420), (290, 490), (255, 255, 255), -1)
    cv2.imshow('Vote', vote_window)

def trackbar_callback(name, val):
    global last_trackbar, mouse_pressed
    if val == 0:
        val = 1
    slider_values[name] = val
    last_trackbar = name
    if not mouse_pressed:
        update_line_detection()

def on_vote_mouse(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONUP:
        val = (y // 35) + 1
        if 1 <= val <= 10:
            print(f"Vote received: {val}")
            settings_votes.append((slider_values.copy(), val))
            randomize_slider_values()
            update_sliders()
            print(f"Randomized slider values: {slider_values}")
            select_new_random_images()
            update_line_detection()
            save_model()

def vote_model(settings):
    if not settings_votes:
        return 0

    X = np.array([list(s.values()) for s, _ in settings_votes])
    y = np.array([v for _, v in settings_votes])

    model = LinearRegression().fit(X, y)
    return model.predict([list(settings.values())])[0]

def optimize_settings():
    initial_values = np.array(list(slider_values.values()))
    
    def objective_function(x):
        settings = {key: int(val) for key, val in zip(slider_values.keys(), x)}
        return -vote_model(settings)

    bounds = [(1, 30), (0, 255), (1, 30), (1, 255), (1, 255), (1, 255), (1, 255), (1, 100), (1, 100), (1, 100), (1, 30), (1, 30), (1, 1000), (1, 10), (1, 30)]
    
    result = minimize(objective_function, initial_values, bounds=bounds, method='L-BFGS-B')
    
    best_settings = {key: int(val) for key, val in zip(slider_values.keys(), result.x)}
    return best_settings

def select_new_random_images():
    global random_images, images, image_grays
    random_images = random.sample(image_filenames, 16)
    print("Selected random images:", random_images)
    images = [cv2.imread(img) for img in random_images]
    image_grays = [cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) for img in images]

def load_model():
    global settings_votes
    if os.path.exists(model_filename):
        settings_votes = joblib.load(model_filename)
        print(f"Loaded model from {model_filename}")
    else:
        settings_votes = []
        print(f"No existing model found. Starting fresh.")

def save_model():
    joblib.dump(settings_votes, model_filename)
    print(f"Saved model to {model_filename}")

def create_markdown_results(folders, params, main_folder, mask_folder):
    results = []
    processed_images = 0
    total_images = 0

    # Ensure directories exist
    os.makedirs(main_folder, exist_ok=True)
    os.makedirs(mask_folder, exist_ok=True)

    # Iterate over each folder in the list
    for folder in folders:
        for root, dirs, files in os.walk(folder):
            for filename in files:
                total_images += 1
                image_path = os.path.join(root, filename).replace("\\", "/")
                try:
                    original_image = cv2.imread(image_path)
                    output_image, mask_image, _, _ = process_single_image(original_image, params, image_path)

                    if output_image is not None:
                        processed_images += 1
                        output_image_path = os.path.join(main_folder, filename)
                        mask_image_path = os.path.join(mask_folder, filename)

                        cv2.imwrite(output_image_path, original_image)
                        cv2.imwrite(mask_image_path, mask_image)

                        results.append((output_image_path, mask_image_path))
                except Exception as e:
                    print(f"Failed to process {image_path}: {e}")

    print(f"Processed {processed_images} out of {total_images} images.")

    # Format results into a markdown table
    markdown_table = "| Image | Mask |\n"
    markdown_table += "|-------|------|\n"

    for image_path, mask_image_path in results:
        markdown_table += f"| ![[{image_path}]] | ![[{mask_image_path}]] |\n"
        print("-", end="")  # Print "-" without newline

    # Print markdown table
    print("\nMarkdown Table:")
    print(markdown_table)

    markdown_file = 'mask_results.md'

    # Write the markdown table to the file
    with open(markdown_file, 'w') as f:
        f.write(markdown_table)

    print(f"Markdown table saved to '{markdown_file}'")
    return results

def process_single_image(image, params, image_path):
    black_hat, opened_image, line_image, combined_image = black_hat_transform(
        image, *params)
    return image, combined_image, 0, 0

def main():
    train = True
    global random_images, images, image_grays, image_filenames, input_folder

    input_folder = "../data/real/binary-dataset/"
    folders = select_folders(default_folder=input_folder)
    image_filenames = []
    for folder in folders:
        for root, dirs, files in os.walk(folder):
            for file in files:
                if file.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff')):
                    image_filenames.append(os.path.join(root, file))
    if train:
    
        load_model()
        select_new_random_images()
        setup_ui(update_line_detection)

        while True:
            
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
        
        best_settings = optimize_settings()
    else:
        best_settings = {'lum_alpha': 10, 'lum_beta': 20, 'morph_k': 6, 'thresh_val': 22, 'open_k': 1, 'canny_low': 103, 'canny_high': 26, 'hough_thresh': 14, 'min_len': 0, 'max_gap': 0, 'erode_size': 0, 'dilate_size': 0, 'min_area': 99, 'median_k': 5, 'close_size': 1}
    if best_settings:
        print("Best Settings Based on Votes:", best_settings)
        params = (
            best_settings['lum_alpha'],
            best_settings['lum_beta'],
            best_settings['morph_k'],
            best_settings['thresh_val'],
            best_settings['open_k'],
            best_settings['canny_low'],
            best_settings['canny_high'],
            best_settings['hough_thresh'],
            best_settings['min_len'],
            best_settings['max_gap'],
            best_settings['erode_size'],
            best_settings['dilate_size'],
            best_settings['min_area'],
            best_settings['median_k'],
            best_settings['close_size']
        )
        results_sorted = create_markdown_results(folders, params, main_folder, mask_folder)
        print("parameters:")
        print(best_settings)
    else:
        print("No votes recorded")

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
