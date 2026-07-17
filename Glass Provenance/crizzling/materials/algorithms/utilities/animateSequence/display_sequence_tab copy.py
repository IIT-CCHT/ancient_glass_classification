from tkinter import Frame, Canvas, Scrollbar, Label, Scale
from PIL import Image, ImageTk

# Resize image while maintaining aspect ratio based on target width
def resize_with_aspect_ratio(image, target_width):
    img_width, img_height = image.size
    ratio = target_width / img_width
    new_width = int(img_width * ratio)
    new_height = int(img_height * ratio)
    return image.resize((new_width, new_height), Image.Resampling.LANCZOS)

# Display sequence grid within Tab 1 with adjustable columns that fit canvas width minus scrollbar
def display_sequence_grid(sequence, tab):
    # Clear existing widgets in the tab
    for widget in tab.winfo_children():
        widget.destroy()

    # Create upper frame for scrollable grid and scrollbar
    upper_frame = Frame(tab)
    upper_frame.pack(side="top", fill="both", expand=True)

    # Scrollable Canvas in upper part for the image grid
    canvas = Canvas(upper_frame)
    scrollbar = Scrollbar(upper_frame, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)

    scrollable_frame = Frame(canvas)
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

    # Pack canvas and scrollbar in the upper frame
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    # Bind the scrollable frame to adjust scroll region
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    # Lower frame for slider to adjust the number of columns
    lower_frame = Frame(tab)
    lower_frame.pack(side="bottom", fill="x")

    # Function to display grid with images that fit exactly within the canvas width minus scrollbar
    def display_grid(sequence, columns):
        # Clear existing images in the scrollable frame
        for widget in scrollable_frame.winfo_children():
            widget.destroy()

        # Calculate available width for images precisely
        padding = 0  # Set padding to 0 initially to avoid overlap
        canvas.update_idletasks()  # Ensure canvas dimensions are updated

        # Measure available width and adjust for padding
        available_width = canvas.winfo_width() - scrollbar.winfo_width()
        cell_width = available_width // columns

        # DEBUG PRINTS: Log widths for troubleshooting
        print(f"Tab width: {tab.winfo_width()}, Canvas width: {canvas.winfo_width()}, Scrollbar width: {scrollbar.winfo_width()}")
        print(f"Available width for images: {available_width}, Calculated cell width: {cell_width}, Columns: {columns}")

        # Display images in grid format with precise fit
        for i, image_path in enumerate(sequence):
            img = Image.open(image_path)
            img = resize_with_aspect_ratio(img, cell_width)  # Resize to fit cell width while maintaining aspect ratio
            img_tk = ImageTk.PhotoImage(img)

            label = Label(scrollable_frame, image=img_tk)
            label.image = img_tk
            label.grid(row=i // columns, column=i % columns, padx=padding, pady=padding)

    # Slider for adjusting the number of columns in the lower part
    def update_grid_columns(event):
        display_grid(sequence, int(column_slider.get()))

    column_slider = Scale(
        lower_frame, from_=1, to=10, orient="horizontal", label="Images per Row", command=update_grid_columns
    )
    column_slider.set(3)  # Default to 3 columns
    column_slider.pack(side="bottom", fill="x")

    # Initialize the grid display with the default number of columns (3)
    display_grid(sequence, column_slider.get())

    # Ensure the grid layout updates if the canvas's width changes
    upper_frame.bind("<Configure>", lambda e: display_grid(sequence, int(column_slider.get())))
