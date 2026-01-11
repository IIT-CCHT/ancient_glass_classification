import time
from PIL import Image, ImageTk

# Global variable to control playback state
paused = False

# Resize image while maintaining aspect ratio
def resize_with_aspect_ratio(image, target_width, target_height):
    img_width, img_height = image.size
    ratio = min(target_width / img_width, target_height / img_height)
    new_width = int(img_width * ratio)
    new_height = int(img_height * ratio)
    return image.resize((new_width, new_height), Image.Resampling.LANCZOS)

# Display image in the label widget
def display_image(image_path, label, screen_width, screen_height):
    img = Image.open(image_path)
    img = resize_with_aspect_ratio(img, screen_width, screen_height)  # Maintain aspect ratio
    img_tk = ImageTk.PhotoImage(img)
    label.config(image=img_tk)
    label.image = img_tk

# Function to crossfade two images
def crossfade_images(image1_path, image2_path, label, screen_width, screen_height, steps=10, duration=3):
    global paused
    img1 = Image.open(image1_path)
    img2 = Image.open(image2_path)

    img1 = resize_with_aspect_ratio(img1, screen_width, screen_height)
    img2 = resize_with_aspect_ratio(img2, screen_width, screen_height)
    
    for i in range(steps + 1):
        if paused:  # Pause check
            return
        alpha = i / float(steps)
        blended_img = Image.blend(img1, img2, alpha)
        img_tk = ImageTk.PhotoImage(blended_img)
        label.config(image=img_tk)
        label.image = img_tk
        label.update_idletasks()
        time.sleep(duration / steps)

# Crossfade entire sequence
def crossfade_sequence(sequence, label, screen_width, screen_height, root, speed_slider, seek_slider, duration=3):
    global paused
    for i in range(len(sequence) - 1):
        if paused:  # Pause check
            return
        duration = speed_slider.get() / 100  # Adjust speed based on slider value
        crossfade_images(sequence[i], sequence[i + 1], label, screen_width, screen_height, steps=20, duration=duration)
        seek_slider.set(i + 1)  # Update the seek slider as frames are being displayed
    
    # Display the last image in the sequence without blending
    display_image(sequence[-1], label, screen_width, screen_height)
    time.sleep(duration)
    seek_slider.set(len(sequence) - 1)
