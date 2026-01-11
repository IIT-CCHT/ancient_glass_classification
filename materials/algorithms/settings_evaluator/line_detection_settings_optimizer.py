import os
import cv2
import numpy as np
import random
from sklearn.linear_model import LinearRegression
from scipy.optimize import minimize
from processing import process_images, update_slider_values
from folder_selector import select_folders
from rely_calc import create_markdown_results, reliability

main_folder = "../data/"
mask_folder = '../data/masks/'

'''slider_values = {
    'dp': 16,
    'hough_p2': 28,
    'minLen': 27,
    'maxGap': 1,
    'minAng': 10,
    'blurSz': 5,
    'thresh': 48,
    'minAngTh': 30
}'''

slider_values = {
    'dp': 17,
    'hough_p2': 23,
    'minLen': 26,
    'maxGap': 1,
    'minAng': 10,
    'blurSz': 4,
    'thresh': 49,
    'minAngTh': 25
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
settings_votes = []

def randomize_slider_values():
    global slider_values
    for key, value in initial_slider_values.items():
        range_min = int(value * (1 - randomizing_percent / 100))
        range_max = int(value * (1 + randomizing_percent / 100))
        slider_values[key] = random.randint(range_min, range_max)
    update_sliders()

def update_sliders():
    cv2.setTrackbarPos('dp', 'Settings', slider_values['dp'])
    cv2.setTrackbarPos('hough_p2', 'Settings', slider_values['hough_p2'])
    cv2.setTrackbarPos('minLen', 'Settings', slider_values['minLen'])
    cv2.setTrackbarPos('maxGap', 'Settings', slider_values['maxGap'])
    cv2.setTrackbarPos('minAng', 'Settings', slider_values['minAng'])
    cv2.setTrackbarPos('blurSz', 'Settings', slider_values['blurSz'])
    cv2.setTrackbarPos('thresh', 'Settings', slider_values['thresh'])
    cv2.setTrackbarPos('minAngTh', 'Settings', slider_values['minAngTh'])

def update_line_detection(val=None):
    print(f"Updated slider values: {slider_values}")
    params = (
        slider_values['dp'],
        slider_values['hough_p2'],
        slider_values['minLen'],
        slider_values['maxGap'],
        slider_values['minAng'],
        slider_values['blurSz'],
        slider_values['thresh']
    )

    processed_images, _ = process_images(images, image_grays, params, random_images, slider_values, main_folder,mask_folder)
    display_images(processed_images)
    # Calculate and update the proposed vote
    red_box_count = sum(
        1 for idx, (_, _, _, _, image_path) in enumerate(processed_images)
        if "no-crizzling" in image_path and idx < len(processed_images) - sum("no-crizzling" in img[4] for img in processed_images)
    )
    proposed_vote = 10 - red_box_count
    update_vote_window(proposed_vote)


def display_images(processed_images):
    grid_image = np.ones((window_height, window_width - slider_width, 3), dtype=np.uint8) * 255
    total_images = len(processed_images)
    incorrect_position_found = False
    red_box_count = 0
    
    for idx, (original_image, processed_image, mask_image, num_intersections, image_path) in enumerate(processed_images):
        row = idx // grid_size
        col = idx % grid_size
        original_image_resized = cv2.resize(original_image, (image_size, image_size), interpolation=cv2.INTER_AREA)
        processed_image_resized = cv2.resize(processed_image, (image_size, image_size), interpolation=cv2.INTER_AREA)
        x_offset = col * (image_size * 2 + padding + gap_between_images) + padding
        y_offset = row * (image_size + label_height + padding) + padding
        
        grid_image[y_offset:y_offset + image_size, x_offset:x_offset + image_size] = original_image_resized
        grid_image[y_offset:y_offset + image_size, x_offset + image_size + gap_between_images:x_offset + image_size * 2 + gap_between_images] = processed_image_resized
        
        # Debugging print statements
        #print(f"Displaying image {idx} path: {image_path}")
        
        # Check if the image path contains "no-crizzling"
        if "no-crizzling" in image_path:
            if idx >= total_images - sum("no-crizzling" in img[4] for img in processed_images):
                # Draw green box if correctly positioned at the end
                if not incorrect_position_found:
                    #print(f"Drawing green box around image {idx} (correct position for no-crizzling)")
                    cv2.rectangle(grid_image, (x_offset, y_offset), (x_offset + image_size, y_offset + image_size), (0, 255, 0), 2)
                    cv2.rectangle(grid_image, (x_offset + image_size + gap_between_images, y_offset), (x_offset + image_size * 2 + gap_between_images, y_offset + image_size), (0, 255, 0), 2)
                else:
                    # Draw red box if incorrectly positioned previously
                    red_box_count += 1
                    #print(f"Drawing red box around image {idx} (incorrect position for no-crizzling due to previous incorrect)")
                    cv2.rectangle(grid_image, (x_offset, y_offset), (x_offset + image_size, y_offset + image_size), (0, 0, 255), 2)
                    cv2.rectangle(grid_image, (x_offset + image_size + gap_between_images, y_offset), (x_offset + image_size * 2 + gap_between_images, y_offset + image_size), (0, 0, 255), 2)
            else:
                # Draw red box if incorrectly positioned
                red_box_count += 1
                incorrect_position_found = True
                #print(f"Drawing red box around image {idx} (incorrect position for no-crizzling)")
                cv2.rectangle(grid_image, (x_offset, y_offset), (x_offset + image_size, y_offset + image_size), (0, 0, 255), 2)
                cv2.rectangle(grid_image, (x_offset + image_size + gap_between_images, y_offset), (x_offset + image_size * 2 + gap_between_images, y_offset + image_size), (0, 0, 255), 2)
        
        # Reset incorrect position flag if a correctly positioned image without "no-crizzling" is found
        if "no-crizzling" not in image_path:
            incorrect_position_found = False
        
        text_position = (x_offset + image_size // 2, y_offset + image_size + 20)
        cv2.putText(grid_image, f"Intersections: {num_intersections}", text_position, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    cv2.imshow('Processed Images', grid_image)
    proposed_vote = 10 - red_box_count
    update_vote_window(proposed_vote)


def setup_ui(update_callback):
    cv2.namedWindow('Processed Images', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Settings', cv2.WINDOW_NORMAL)
    cv2.namedWindow('Vote', cv2.WINDOW_NORMAL)

    cv2.createTrackbar('dp', 'Settings', slider_values['dp'], 20, lambda val: trackbar_callback('dp', val))
    cv2.createTrackbar('hough_p2', 'Settings', slider_values['hough_p2'], 150, lambda val: trackbar_callback('hough_p2', val))
    cv2.createTrackbar('minLen', 'Settings', slider_values['minLen'], 200, lambda val: trackbar_callback('minLen', val))
    cv2.createTrackbar('maxGap', 'Settings', slider_values['maxGap'], 200, lambda val: trackbar_callback('maxGap', val))
    cv2.createTrackbar('minAng', 'Settings', slider_values['minAng'], 90, lambda val: trackbar_callback('minAng', val))
    cv2.createTrackbar('blurSz', 'Settings', slider_values['blurSz'], 10, lambda val: trackbar_callback('blurSz', val))
    cv2.createTrackbar('thresh', 'Settings', slider_values['thresh'], 100, lambda val: trackbar_callback('thresh', val))
    cv2.createTrackbar('minAngTh', 'Settings', slider_values['minAngTh'], 90, lambda val: trackbar_callback('minAngTh', val))

    create_vote_window()
    print("Adjust the sliders to change parameters. Use the vote slider to rate the settings. Press 'Esc' to exit...")

    # Update the line detection after setting up the UI to ensure the initial proposed vote is displayed
    update_callback()


def create_vote_window():
    vote_window = np.ones((500, 300, 3), dtype=np.uint8) * 255  # Increase window size for better text fit
    for i in range(1, 11):
        y_pos = i * 35
        cv2.putText(vote_window, str(i), (90, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    # Draw a white rectangle to clear the area
    cv2.rectangle(vote_window, (10, 420), (290, 490), (255, 255, 255), -1)
    
    cv2.putText(vote_window, "Proposed Vote:", (10, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    cv2.putText(vote_window, "0", (10, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)  # Initial proposed vote value
    cv2.imshow('Vote', vote_window)
    cv2.setMouseCallback('Vote', on_vote_mouse)

def update_vote_window(proposed_vote):
    vote_window = np.ones((500, 300, 3), dtype=np.uint8) * 255  # Increase window size for better text fit
    for i in range(1, 11):
        y_pos = i * 35
        cv2.putText(vote_window, str(i), (90, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    # Draw a white rectangle to clear the area
    cv2.rectangle(vote_window, (10, 420), (290, 490), (255, 255, 255), -1)
    
    # Display the proposed vote with proper font size and positioning
    cv2.putText(vote_window, "Proposed Vote:", (10, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    cv2.putText(vote_window, str(proposed_vote), (10, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    cv2.imshow('Vote', vote_window)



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
            settings_votes.append((slider_values.copy(), val))
            randomize_slider_values()
            update_sliders()
            print(f"Randomized slider values: {slider_values}")
            select_new_random_images()
            update_line_detection()

def vote_model(settings):
    # Create a linear regression model to predict votes based on settings
    if not settings_votes:
        return 0

    X = np.array([list(s.values()) for s, _ in settings_votes])
    y = np.array([v for _, v in settings_votes])

    model = LinearRegression().fit(X, y)
    return model.predict([list(settings.values())])[0]

def optimize_settings():
    # Use the current slider values as the starting point
    initial_values = np.array(list(slider_values.values()))
    
    def objective_function(x):
        settings = {key: int(val) for key, val in zip(slider_values.keys(), x)}
        return -vote_model(settings)  # We minimize the negative vote to maximize the vote

    # Define bounds for each setting
    bounds = [(1, 20), (1, 150), (1, 200), (1, 200), (1, 90), (1, 10), (1, 100), (1, 90)]
    
    result = minimize(objective_function, initial_values, bounds=bounds, method='L-BFGS-B')
    
    best_settings = {key: int(val) for key, val in zip(slider_values.keys(), result.x)}
    return best_settings

def select_new_random_images():
    global random_images, images, image_grays
    random_images = random.sample(image_filenames, 16)
    print("Selected random images:", random_images)  # Debugging print statement
    images = [cv2.imread(img) for img in random_images]
    image_grays = [cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) for img in images]

def main():
    global random_images, images, image_grays, image_filenames, input_folder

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
    
    best_settings = optimize_settings()
    if best_settings:
        print("Best Settings Based on Votes:", best_settings)
        # Convert best_settings dictionary to params list as required
        params = (
            best_settings['dp'],
            best_settings['hough_p2'],
            best_settings['minLen'],
            best_settings['maxGap'],
            best_settings['minAng'],
            best_settings['blurSz'],
            best_settings['thresh']
        )
        results_sorted = create_markdown_results(folders, params, main_folder, mask_folder)
        rely=reliability(results_sorted,folders);
        print("reliability: " + str(rely))
        print ("parameters:")
        print (best_settings)
    else:
        print("No votes recorded")

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()

