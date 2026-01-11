import os
import threading  # Add this import
from tkinter import Frame, Label, Button
from PIL import Image, ImageTk
from animationSelect import resize_with_aspect_ratio, display_image, crossfade_sequence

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

# Function to show grid of images from different folders with scrolling
def show_folder_grid(root, screen_width, screen_height, speed_slider, seek_slider, folders, folder_sequences, scroll_frame, canvas, scrollbar):
    # Clear existing widgets
    for widget in root.winfo_children():
        if isinstance(widget, Label) or isinstance(widget, Frame):
            widget.destroy()

    # Populate the scrollable frame with the grid of images
    for folder_idx, folder in enumerate(folders):
        sequences = folder_sequences[folder_idx]
        if not sequences:
            continue

        first_images = [sequence[0] for sequence in sequences]
        row_frame = Frame(scroll_frame)
        row_frame.pack(fill="x", pady=10)

        # Display the folder name
        folder_name_label = Label(row_frame, text=os.path.basename(folder), font=("Arial", 14))
        folder_name_label.pack(side="left", padx=5)

        for image_path in first_images:
            img = Image.open(image_path)
            img = resize_with_aspect_ratio(img, screen_width // 6, screen_height // 6)
            img_tk = ImageTk.PhotoImage(img)

            label = Label(row_frame, image=img_tk)
            label.image = img_tk
            label.pack(side="left", padx=5, pady=5)

            label.bind("<Button-1>", lambda e, folder_idx=folder_idx, img_path=image_path: start_sequence(folder_idx, img_path, root, screen_width, screen_height, speed_slider, seek_slider, folder_sequences, canvas, scrollbar))

# Start the selected sequence
def start_sequence(folder_idx, img_path, root, screen_width, screen_height, speed_slider, seek_slider, folder_sequences, canvas, scrollbar):
    global paused  # Declare global to allow modification
    paused = False  # Initialize paused state
    sequence = next(seq for seq in folder_sequences[folder_idx] if seq[0] == img_path)
    
    seek_slider.config(from_=0, to=len(sequence) - 1)
    seek_slider.set(0)
    
    for widget in root.winfo_children():
        if isinstance(widget, Label) or isinstance(widget, Frame):
            widget.destroy()

    canvas.pack_forget()
    scrollbar.pack_forget()

    global image_label
    image_label = Label(root)
    image_label.pack()

    seek_slider.config(command=lambda pos: display_image(sequence[int(float(pos))], image_label, screen_width, screen_height))

    play_pause_button = Button(root, text="Pause", command=lambda: toggle_play_pause(play_pause_button, sequence, image_label, screen_width, screen_height, root, speed_slider, seek_slider))
    play_pause_button.place(relx=0.02, rely=0.02)

    threading.Thread(target=crossfade_sequence, args=(sequence, image_label, screen_width, screen_height, root, speed_slider, seek_slider)).start()

# Function to toggle play/pause state
def toggle_play_pause(button, sequence, label, screen_width, screen_height, root, speed_slider, seek_slider):
    global paused  # Declare global to allow modification
    if paused:
        paused = False
        button.config(text="Pause")
        threading.Thread(target=crossfade_sequence, args=(sequence, label, screen_width, screen_height, root, speed_slider, seek_slider)).start()
    else:
        paused = True
        button.config(text="Play")
