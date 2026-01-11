import os
from tkinter import Tk, Frame, Canvas, Scrollbar, filedialog, Label
from tkinter.ttk import Notebook
from PIL import Image, ImageTk
from sequenceSelection import get_oldest_images
from display_sequence_tab import display_sequence_grid
from utils import resize_with_aspect_ratio
from animation_controls import AnimationControls  # New file for animation control logic

# Initialize main window
root = Tk()
root.title("Sequence Viewer")
root.geometry("1366x732")

# Folder selection dialog
parent_folder_path = filedialog.askdirectory(title="Select Parent Folder")

# Set up left panel for sequence selection
left_frame = Frame(root, width=310, bg="lightblue")  # Reduced width (400 - 90)
left_frame.pack_propagate(False)  # Prevent auto-resizing
left_frame.pack(side="left", fill="y")

# Canvas for scrollable sequence grid in left panel
canvas_left = Canvas(left_frame, bg="white")
scrollbar_left = Scrollbar(left_frame, orient="vertical", command=canvas_left.yview)
canvas_left.configure(yscrollcommand=scrollbar_left.set)
scrollbar_left.pack(side="right", fill="y")
canvas_left.pack(side="left", fill="both", expand=True)

scroll_frame = Frame(canvas_left)
canvas_left.create_window((0, 0), window=scroll_frame, anchor="nw")

# Fetch folders and image sequences
folders = sorted([os.path.join(parent_folder_path, d) for d in os.listdir(parent_folder_path) if os.path.isdir(os.path.join(parent_folder_path, d))])
folder_sequences = [get_oldest_images(folder) for folder in folders]

# Function to display folder grid with smaller thumbnails in left panel
def show_folder_grid():
    for widget in scroll_frame.winfo_children():
        widget.destroy()

    for folder_idx, folder in enumerate(folders):
        sequences = folder_sequences[folder_idx]
        if not sequences:
            continue

        first_images = [sequence[0] for sequence in sequences]
        row_frame = Frame(scroll_frame)
        row_frame.pack(fill="x", pady=10)

        folder_name_label = Label(row_frame, text=os.path.basename(folder), font=("Arial", 12))
        folder_name_label.pack(side="left", padx=5)

        for image_path in first_images:
            img = Image.open(image_path)
            img = resize_with_aspect_ratio(img, 50)  # Small thumbnail size
            img_tk = ImageTk.PhotoImage(img)

            label = Label(row_frame, image=img_tk)
            label.image = img_tk  # Keep reference to avoid garbage collection
            label.pack(side="left", padx=5, pady=5)

            # Capture current folder_idx and img_path with default arguments to avoid late binding issues
            label.bind("<Button-1>", lambda e, idx=folder_idx, path=image_path: load_sequence(idx, path))

    # Update canvas scroll region
    scroll_frame.update_idletasks()
    canvas_left.config(scrollregion=canvas_left.bbox("all"))


# Function to load the sequence in both Tab 1 and Tab 2 when a thumbnail is clicked
def load_sequence(folder_idx, img_path):
    # Find the selected sequence
    sequence = next(seq for seq in folder_sequences[folder_idx] if seq[0] == img_path)

    # Display sequence grid in Tab 1
    display_sequence_grid(sequence, tab1)

    # Start sequence animation in Tab 2
    animation_controls.load_sequence(sequence)  # Ensures new sequence is loaded in Tab 2

# Set up right panel with tabs
right_frame = Frame(root)
right_frame.pack(side="right", fill="both", expand=True)

notebook = Notebook(right_frame)
notebook.pack(fill="both", expand=True)

# Tab 1: Sequence Display
tab1 = Frame(notebook)
notebook.add(tab1, text="Sequence Display")

# Tab 2: Sequence Animation
tab2 = Frame(notebook)
notebook.add(tab2, text="Sequence Animation")

# Initialize animation controls for Tab 2
animation_controls = AnimationControls(tab2)

# Display folder grid in left panel
show_folder_grid()

root.mainloop()
