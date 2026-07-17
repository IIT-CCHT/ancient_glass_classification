import os
from tkinter import Tk, Button, Label, Scale, filedialog, Frame, Canvas, Scrollbar, Toplevel
from PIL import Image, ImageTk
import time
import threading

# Global variable to control playback state
paused = False

# Helper function to get the oldest images in each subfolder of a given folder
def get_oldest_images(folder_path):
    subfolders = sorted([os.path.join(folder_path, d) for d in os.listdir(folder_path) if os.path.isdir(os.path.join(folder_path, d))])
    images_by_sequence = []

    for subfolder in subfolders:
        images = sorted(
            [os.path.join(subfolder, f) for f in os.listdir(subfolder) if f.lower().endswith(('.png', '.jpg', '.jpeg'))],
            key=lambda x: os.path.getctime(x)
        )
        if images:
            images_by_sequence.append(images)

    # Transpose the list to create sequences
    sequences = []
    for i in range(max(len(seq) for seq in images_by_sequence)):
        sequence = [seq[i] for seq in images_by_sequence if len(seq) > i]
        if sequence:
            sequences.append(sequence)

    return sequences

# Function to resize an image while maintaining its aspect ratio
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

    # After the sequence, clear the label and show the selection screen
    label.pack_forget()
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    show_folder_grid(root, screen_width, screen_height, speed_slider, seek_slider)

# Function to handle seeking a frame
def seek_frame(sequence, label, screen_width, screen_height, frame_index):
    display_image(sequence[frame_index], label, screen_width, screen_height)

# Function to toggle play/pause state
def toggle_play_pause(button, sequence, label, screen_width, screen_height, root, speed_slider, seek_slider):
    global paused
    if paused:
        paused = False
        button.config(text="Pause")
        threading.Thread(target=crossfade_sequence, args=(sequence, label, screen_width, screen_height, root, speed_slider, seek_slider)).start()
    else:
        paused = True
        button.config(text="Play")

# Function for the UI interaction to show grid of images from different folders with scrolling
def show_folder_grid(root, screen_width, screen_height, speed_slider, seek_slider):
    # Clear any existing widgets (except sliders and close button)
    for widget in root.winfo_children():
        if isinstance(widget, Label) or isinstance(widget, Frame):  # Keep sliders and close button
            widget.destroy()

    # Populate the scrollable frame with the grid of images
    for folder_idx, folder in enumerate(folders):
        sequences = folder_sequences[folder_idx]
        if not sequences:
            continue

        first_images = [sequence[0] for sequence in sequences]
        row_frame = Frame(scroll_frame)
        row_frame.pack(fill="x", pady=10)

        # Display the folder name at the start of the row
        folder_name_label = Label(row_frame, text=os.path.basename(folder), font=("Arial", 14))
        folder_name_label.pack(side="left", padx=10)

        for image_path in first_images:
            img = Image.open(image_path)
            img = resize_with_aspect_ratio(img, screen_width // 6, screen_height // 6)  # Resize for thumbnail display
            img_tk = ImageTk.PhotoImage(img)

            # Create label to display the image
            label = Label(row_frame, image=img_tk)
            label.image = img_tk  # Store reference to avoid garbage collection
            label.pack(side="left", padx=5, pady=5)

            # Bind the label click event to start the sequence
            label.bind("<Button-1>", lambda e, folder_idx=folder_idx, img_path=image_path: start_sequence(folder_idx, img_path, root, screen_width, screen_height, speed_slider, seek_slider))

# Function to start a sequence and show it fullscreen
def start_sequence(folder_idx, img_path, root, screen_width, screen_height, speed_slider, seek_slider):
    global paused
    sequence = next(seq for seq in folder_sequences[folder_idx] if seq[0] == img_path)
    
    seek_slider.config(from_=0, to=len(sequence) - 1)  # Set seek slider range
    seek_slider.set(0)  # Start at the first frame
    
    for widget in root.winfo_children():
        if isinstance(widget, Label) or isinstance(widget, Frame):  # Remove everything except sliders and close button
            widget.destroy()

    # Hide the canvas and scrollbar
    canvas.pack_forget()
    scrollbar.pack_forget()

    # Prepare the label for fullscreen display
    global image_label
    image_label = Label(root)
    image_label.pack()

    # Handle slider movement to seek frames
    seek_slider.config(command=lambda pos: seek_frame(sequence, image_label, screen_width, screen_height, int(float(pos))))

    # Create play/pause button
    play_pause_button = Button(root, text="Pause", command=lambda: toggle_play_pause(play_pause_button, sequence, image_label, screen_width, screen_height, root, speed_slider, seek_slider))
    play_pause_button.place(relx=0.02, rely=0.02)  # Position at the top left

    paused = False
    threading.Thread(target=crossfade_sequence, args=(sequence, image_label, screen_width, screen_height, root, speed_slider, seek_slider)).start()

# Handle pressing Escape key to exit
def exit_fullscreen(event):
    root.quit()

# Main function to run the UI and choose a parent folder
def main():
    global root, canvas, scrollbar, scroll_frame
    root = Tk()
    root.title("Image Sequence Viewer")
    
    # Get screen dimensions for fullscreen mode
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    
    # Make the window fullscreen
    root.attributes("-fullscreen", True)
    root.bind("<Escape>", exit_fullscreen)  # Bind Escape key to exit fullscreen
    
    # Ask for the parent folder
    parent_folder_path = filedialog.askdirectory(title="Select Parent Folder")

    # Get folders in the parent folder
    global folders
    folders = sorted([os.path.join(parent_folder_path, d) for d in os.listdir(parent_folder_path) if os.path.isdir(os.path.join(parent_folder_path, d))])

    # Get sequences of images for each folder
    global folder_sequences
    folder_sequences = [get_oldest_images(folder) for folder in folders]

    if not any(folder_sequences):
        print("No images found in any folder!")
        return

    # Create a canvas for scrolling and a frame inside the canvas
    canvas = Canvas(root)
    scroll_frame = Frame(canvas)
    scrollbar = Scrollbar(root, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)

    # Create a new window for the sliders
    slider_window = Toplevel(root)
    slider_window.title("Controls")
    slider_window.geometry("300x200+200+200")  # Size and position of the slider window
    
    # Create a speed slider for adjusting the sequence speed in the new window
    speed_slider = Scale(slider_window, from_=10, to=500, orient="horizontal", label="Speed (ms)", bg="white", highlightthickness=0)
    speed_slider.set(300)  # Default value is 300 ms
    speed_slider.pack(padx=20, pady=10)

    # Create a seek slider for navigating through the sequence
    seek_slider = Scale(slider_window, from_=0, to=0, orient="horizontal", label="Seek Frame", bg="white", highlightthickness=0)
    seek_slider.pack(padx=20, pady=10)

    # Add the close button to exit the program (placed at top-right corner)
    close_button = Button(root, text="x", command=root.quit, font=("Arial", 12), bg="red", fg="white")
    close_button.place(relx=0.98, rely=0.02, anchor="ne")  # Position at the top right

    # Add the canvas and scrollbar to the root window
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    canvas.create_window((0, 0), window=scroll_frame, anchor="nw")

    # Update the scroll region of the canvas when the frame changes size
    def on_frame_configure(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    scroll_frame.bind("<Configure>", on_frame_configure)

    # Bind the mouse wheel to the canvas for scrolling
    def on_mouse_wheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    canvas.bind_all("<MouseWheel>", on_mouse_wheel)

    # Show the grid of first images for each folder with scrolling
    show_folder_grid(root, screen_width, screen_height, speed_slider, seek_slider)

    root.mainloop()

if __name__ == "__main__":
    main()
