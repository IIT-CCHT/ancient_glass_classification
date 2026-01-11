import cv2
import random
import numpy as np
from processing import process_images, update_slider_values
from folder_selector import select_folders
import os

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

initial_slider_values = slider_values.copy()
randomizing_percent = 20  # This is the percentage by which values can be randomized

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

def randomize_slider_values():
    global slider_values
    for key, value in initial_slider_values.items():
        range_min = int(value * (1 - randomizing_percent / 100))
        range_max = int(value * (1 + randomizing_percent / 100))
        slider_values[key] = random.randint(range_min, range_max)
    update_sliders()

def update_sliders():
    cv2.setTrackbarPos('dp', 'Settings', slider_values['dp'])
    cv2.setTrackbarPos('Hough Param2', 'Settings', slider_values['hough_param2'])
    cv2.setTrackbarPos('minLineLength', 'Settings', slider_values['minLineLength'])
    cv2.setTrackbarPos('maxLineGap', 'Settings', slider_values['maxLineGap'])
    cv2.setTrackbarPos('min_angle', 'Settings', slider_values['min_angle'])
    cv2.setTrackbarPos('blur_size', 'Settings', slider_values['blur_size'])
    cv2.setTrackbarPos('threshold', 'Settings', slider_values['threshold'])
    cv2.setTrackbarPos('min_angle_threshold', 'Settings', slider_values['min_angle_threshold'])

def update_line_detection(val=None):
    print(f"Updated slider values: {slider_values}")
    params = (
        slider_values['dp'],
        slider_values['hough_param2'],
        slider_values['minLineLength'],
        slider_values['maxLineGap'],
        slider_values['min_angle'],
        slider_values['blur_size'],
        slider_values['threshold']
    )

    processed_images, _ = process_images(images, image_grays, params, random_images, slider_values)
    display_images(processed_images)

def display_images(processed_images):
    grid_image = np.ones((window_height, window_width - slider_width, 3), dtype=np.uint8) * 255
    for idx, (original_image, processed_image, mask_image, num_intersections) in enumerate(processed_images):
        row = idx // grid_size
        col = idx % grid_size
        original_image_resized = cv2.resize(original_image, (image_size, image_size), interpolation=cv2.INTER_AREA)
        processed_image_resized = cv2.resize(processed_image, (image_size, image_size), interpolation=cv2.INTER_AREA)
        x_offset = col * (image_size * 2 + padding + gap_between_images) + padding
        y_offset = row * (image_size + label_height + padding) + padding
        grid_image[y_offset:y_offset + image_size, x_offset:x_offset + image_size] = original_image_resized
        grid_image[y_offset:y_offset + image_size, x_offset + image_size + gap_between_images:x_offset + image_size * 2 + gap_between_images] = processed_image_resized
        text_position = (x_offset + image_size // 2, y_offset + image_size + 20)
        cv2.putText(grid_image, f"Intersections: {num_intersections}", text_position, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.imshow('Processed Images', grid_image)

def setup_ui(update_callback):
    cv2.namedWindow('Processed Images', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Settings', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Vote', cv2.WINDOW_NORMAL)

    cv2.createTrackbar('dp', 'Settings', slider_values['dp'], 20, lambda val: trackbar_callback('dp', val))
    cv2.createTrackbar('Hough Param2', 'Settings', slider_values['hough_param2'], 150, lambda val: trackbar_callback('Hough Param2', val))
    cv2.createTrackbar('minLineLength', 'Settings', slider_values['minLineLength'], 200, lambda val: trackbar_callback('minLineLength', val))
    cv2.createTrackbar('maxLineGap', 'Settings', slider_values['maxLineGap'], 200, lambda val: trackbar_callback('maxLineGap', val))
    cv2.createTrackbar('min_angle', 'Settings', slider_values['min_angle'], 90, lambda val: trackbar_callback('min_angle', val))
    cv2.createTrackbar('blur_size', 'Settings', slider_values['blur_size'], 10, lambda val: trackbar_callback('blur_size', val))
    cv2.createTrackbar('threshold', 'Settings', slider_values['threshold'], 100, lambda val: trackbar_callback('threshold', val))
    cv2.createTrackbar('min_angle_threshold', 'Settings', slider_values['min_angle_threshold'], 90, lambda val: trackbar_callback('min_angle_threshold', val))

    update_callback()
    create_vote_window()
    print("Adjust the sliders to change parameters. Use the vote slider to rate the settings. Press 'Esc' to exit...")

def create_vote_window():
    vote_window = np.ones((400, 200, 3), dtype=np.uint8) * 255
    for i in range(1, 11):
        y_pos = i * 35
        cv2.putText(vote_window, str(i), (90, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    cv2.imshow('Vote', vote_window)
    cv2.setMouseCallback('Vote', on_vote_mouse)

def trackbar_callback(name, val):
    global last_trackbar, mouse_pressed
    slider_values[name] = val
    last_trackbar = name
    if not mouse_pressed:
        update_line_detection()

def on_vote_mouse(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONUP:
        val = (y // 35) + 1
        if 1 <= val <= 10:
            print(f"Vote received: {val}")
            randomize_slider_values()
            update_slider_values(slider_values)
            update_sliders()
            print(f"Randomized slider values: {slider_values}")
            select_new_random_images()
            update_line_detection()

def select_new_random_images():
    global random_images, images, image_grays
    random_images = random.sample(image_filenames, 16)
    images = [cv2.imread(img) for img in random_images]
    image_grays = [cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) for img in images]

def main():
    global random_images, images, image_grays, image_filenames

    input_folder = "../data/real/binary-dataset/"
    folders = select_folders(default_folder=input_folder)
    image_filenames = []
    for folder in folders:
        for root, dirs, files in os.walk(folder):
            for file in files:
                if file.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff')):
                    image_filenames.append(os.path.join(root, file))
    select_new_random_images()
    setup_ui(update_line_detection)

    while True:
        key = cv2.waitKey(1) & 0xFF
        if key == 27:
            break

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
