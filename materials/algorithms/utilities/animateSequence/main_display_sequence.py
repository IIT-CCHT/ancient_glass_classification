import os
from tkinter import Tk, filedialog, Frame, Canvas, Scrollbar, Label
from PIL import Image, ImageTk  # Import Image and ImageTk from PIL
from sequenceSelection import get_oldest_images
from display_sequence import display_sequence_grid, resize_with_aspect_ratio

def exit_fullscreen(event):
    root.quit()

def show_folder_grid(folders, folder_sequences, root, screen_width, screen_height, display_callback):
    # Clear existing widgets
    for widget in scroll_frame.winfo_children():
        widget.destroy()

    # Populate the scrollable frame with a grid of folder names and sequences
    for folder_idx, folder in enumerate(folders):
        sequences = folder_sequences[folder_idx]
        if not sequences:
            continue

        first_images = [sequence[0] for sequence in sequences]
        row_frame = Frame(scroll_frame)
        row_frame.pack(fill="x", pady=5)

        # Display the folder name
        folder_name_label = Label(row_frame, text=os.path.basename(folder), font=("Arial", 14))
        folder_name_label.pack(side="left", padx=5)

        for image_path in first_images:
            img = resize_with_aspect_ratio(Image.open(image_path), screen_width // 6, screen_height // 6)
            img_tk = ImageTk.PhotoImage(img)

            label = Label(row_frame, image=img_tk)
            label.image = img_tk  # Store a reference to avoid garbage collection
            label.pack(side="left", padx=5, pady=5)

            # Bind click event to display the sequence in grid
            label.bind("<Button-1>", lambda e, folder_idx=folder_idx, img_path=image_path: 
                       display_callback(next(seq for seq in folder_sequences[folder_idx] if seq[0] == img_path)))

def main():
    global root, canvas, scroll_frame, folders, folder_sequences
    root = Tk()
    root.title("Image Sequence Viewer")

    # Set the window to a specific size and allow resizing
    root.geometry("400x800")  # Windowed mode with 1200x800 dimensions
    root.resizable(True, True)  # Allow resizing

    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()

    # Ask for parent folder
    parent_folder_path = filedialog.askdirectory(title="Select Parent Folder")

    # Load folders and image sequences
    folders = sorted([os.path.join(parent_folder_path, d) for d in os.listdir(parent_folder_path) if os.path.isdir(os.path.join(parent_folder_path, d))])
    folder_sequences = [get_oldest_images(folder) for folder in folders]

    if not any(folder_sequences):
        print("No images found in any folder!")
        return

    # Create canvas for scrolling
    canvas = Canvas(root)
    scroll_frame = Frame(canvas)
    scrollbar = Scrollbar(root, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)

    # Add scrollbar and canvas to the root window
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    canvas.create_window((0, 0), window=scroll_frame, anchor="nw")

    # Configure scroll region
    scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    # Display the folder grid and setup sequence selection callback
    show_folder_grid(folders, folder_sequences, root, 400, screen_height, lambda seq: display_sequence_grid(seq, root, screen_width, screen_height, 4))

    root.mainloop()


if __name__ == "__main__":
    main()
