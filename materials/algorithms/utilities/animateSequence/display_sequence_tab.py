from tkinter import Frame, Canvas, Scrollbar, Label, Scale
from PIL import Image, ImageTk

def display_sequence_grid(sequence, tab):
    # Clear existing widgets in the tab
    for widget in tab.winfo_children():
        widget.destroy()

    # Initialize zoom factor and crop center
    zoom_factor = [1.0]  # Single zoom factor for all images
    crop_center = [0.5, 0.5]  # Center of the crop (relative coordinates, 0 to 1)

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

    # Function to display grid with images
    def display_grid(sequence, columns):
        # Clear existing images in the scrollable frame
        for widget in scrollable_frame.winfo_children():
            widget.destroy()

        # Calculate the width for each cell
        padding = 5
        canvas.update_idletasks()  # Ensure canvas dimensions are updated
        available_width = canvas.winfo_width() - scrollbar.winfo_width()
        cell_width = available_width // columns  # Cell width (fixed size)

        for i, image_path in enumerate(sequence):
            original_img = Image.open(image_path)

            # Apply cropping for zoom
            zoom = zoom_factor[0]
            width, height = original_img.size
            crop_width = int(width / zoom)
            crop_height = int(height / zoom)
            center_x = int(crop_center[0] * width)
            center_y = int(crop_center[1] * height)
            left = min(max(0, center_x - crop_width // 2), width - crop_width)
            top = min(max(0, center_y - crop_height // 2), height - crop_height)
            cropped_img = original_img.crop((left, top, left + crop_width, top + crop_height))
            resized_img = cropped_img.resize((cell_width, cell_width), Image.Resampling.LANCZOS)

            img_tk = ImageTk.PhotoImage(resized_img)

            label = Label(scrollable_frame, image=img_tk)
            label.image = img_tk  # Store reference to prevent garbage collection
            label.grid(row=i // columns, column=i % columns, padx=padding, pady=padding)

            # Bind mouse wheel events to update crop center and zoom factor
            def on_mouse_wheel(event):
                nonlocal zoom_factor, crop_center

                # Calculate the real coordinates of the pointer in the image
                pointer_x = crop_center[0] * width + (event.x - cell_width / 2) * width / (cell_width * zoom)
                pointer_y = crop_center[1] * height + (event.y - cell_width / 2) * height / (cell_width * zoom)

                # Update zoom factor
                zoom_factor[0] *= 1.1 if event.delta > 0 else 1 / 1.1

                # Recalculate the crop center to ensure the pointer stays consistent
                crop_center[0] = pointer_x / width
                crop_center[1] = pointer_y / height

                # Redisplay grid with updated zoom and crop
                display_grid(sequence, int(column_slider.get()))

            label.bind("<MouseWheel>", on_mouse_wheel)

    # Slider for adjusting the number of columns in the grid
    def update_grid_columns(event):
        display_grid(sequence, int(column_slider.get()))

    column_slider = Scale(
        lower_frame, from_=1, to=10, orient="horizontal", label="Images per Row", command=update_grid_columns
    )
    column_slider.set(3)  # Default to 3 columns
    column_slider.pack(side="bottom", fill="x")

    # Initialize the grid display with the default number of columns
    display_grid(sequence, column_slider.get())

    # Ensure the grid layout updates if the canvas's width changes
    upper_frame.bind("<Configure>", lambda e: display_grid(sequence, int(column_slider.get())))
