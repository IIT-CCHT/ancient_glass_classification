from tkinter import Toplevel, Label, Canvas, Scrollbar, Frame, BOTH
from PIL import Image, ImageTk

# Resize image while maintaining aspect ratio
def resize_with_aspect_ratio(image, target_width, target_height):
    img_width, img_height = image.size
    ratio = min(target_width / img_width, target_height / img_height)
    new_width = int(img_width * ratio)
    new_height = int(img_height * ratio)
    return image.resize((new_width, new_height), Image.Resampling.LANCZOS)

# Display the entire sequence in a new window with specified number of columns and a scrollbar
def display_sequence_grid(sequence, root, screen_width, screen_height, columns=5):
    # Create a new window for the display
    display_window = Toplevel(root)
    display_window.title("Sequence Display")
    display_window.geometry("1200x800")  # Set window dimensions for windowed mode
    display_window.resizable(True, True)  # Allow resizing if desired

    # Create a Canvas widget with a scrollbar for the grid of images
    canvas = Canvas(display_window, width=1200, height=800)  # Use specific dimensions
    scrollbar = Scrollbar(display_window, orient="vertical", command=canvas.yview)
    scrollable_frame = Frame(canvas)

    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill=BOTH, expand=True)
    scrollbar.pack(side="right", fill="y")

    # Image display logic within the scrollable frame
    cell_width = screen_width // columns
    cell_height = screen_height // (len(sequence) // columns + 1)

    for i, image_path in enumerate(sequence):
        img = Image.open(image_path)
        img = resize_with_aspect_ratio(img, cell_width, cell_height)
        img_tk = ImageTk.PhotoImage(img)

        label = Label(scrollable_frame, image=img_tk)
        label.image = img_tk  # Keep reference to avoid garbage collection
        label.grid(row=i // columns, column=i % columns, padx=5, pady=5)

    # Optional: Add a close button to allow the user to close the window
    close_button = Label(display_window, text="Close", font=("Arial", 12), fg="red")
    close_button.pack(pady=10)
    close_button.bind("<Button-1>", lambda e: display_window.destroy())
