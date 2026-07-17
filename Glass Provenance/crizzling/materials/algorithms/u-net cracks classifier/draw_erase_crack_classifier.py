import tkinter as tk
from PIL import Image, ImageTk, ImageDraw
import os

class ImageEditorApp(tk.Tk):
    def __init__(self, image_folder, mask_folder):
        super().__init__()
        self.title("Image List")
        self.image_folder = image_folder
        self.mask_folder = mask_folder
        self.images = self.load_images()
        self.current_image_index = 0

        self.listbox = tk.Listbox(self, width=50, height=20)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.listbox.bind('<<ListboxSelect>>', self.on_select)

        for idx, img_info in enumerate(self.images):
            self.listbox.insert(tk.END, os.path.basename(img_info['image']))

        scrollbar = tk.Scrollbar(self, orient=tk.VERTICAL)
        scrollbar.config(command=self.listbox.yview)
        scrollbar.pack(side=tk.LEFT, fill=tk.Y)

        self.listbox.config(yscrollcommand=scrollbar.set)

        self.listbox_has_focus = False

        self.listbox.bind("<Enter>", self.enter_listbox)
        self.listbox.bind("<Leave>", self.leave_listbox)

        self.drawing_window = DrawingWindow(self)

    def load_images(self):
        image_files = [f for f in os.listdir(self.image_folder) if os.path.isfile(os.path.join(self.image_folder, f))]
        return [{'image': os.path.join(self.image_folder, img)} for img in image_files]

    def on_select(self, event):
        if self.listbox_has_focus:
            self.drawing_window.save_masks()  # Save the current masks before switching
            w = event.widget
            index = int(w.curselection()[0])
            self.current_image_index = index
            self.drawing_window.display_image(self.images[self.current_image_index])

    def enter_listbox(self, event):
        self.listbox_has_focus = True

    def leave_listbox(self, event):
        self.listbox_has_focus = False

class DrawingWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Multi-Mask Image Editor")
        self.master = master
        self.images = master.images
        self.current_image_index = master.current_image_index

        # Brush settings
        self.brush_colors = {
            "Largest": (255, 0, 0),       # Red
            "Large": (0, 255, 0),  # Green
            "Medium": (0, 0, 255),      # Blue
            "Small": (255, 255, 0),    # Yellow
            "Smallest": (255, 0, 255) # Magenta
        }
        self.brush_sizes = {
            "Largest": 20,
            "Large": 15,
            "Medium": 10,
            "Small": 7,
            "Smallest": 4
        }
        self.erase_sizes = {
            "Largest": 25,
            "Large": 20,
            "Medium": 15,
            "Small": 10,
            "Smallest": 10
        }
        self.current_mask_name = "Largest"
        self.opacity = 70
        self.erase_mode = False  # Start in draw mode

        self.masks = {name: None for name in self.brush_colors}  # Store masks for each category
        self.drawing = False

        # Control frame for buttons
        control_frame = tk.Frame(self)
        control_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=10)

        color_frame = tk.Frame(control_frame)
        color_frame.pack(side=tk.LEFT, padx=5, fill=tk.Y)

        erase_frame = tk.Frame(control_frame)
        erase_frame.pack(side=tk.LEFT, padx=5, fill=tk.Y)

        # Add buttons for each color
        for name, color in self.brush_colors.items():
            button_frame = tk.Frame(color_frame, width=100, height=100)
            button_frame.pack_propagate(False)
            button_frame.pack(side=tk.TOP, pady=5)

            label = tk.Label(button_frame, text=name, font=("Arial", 10), width=14, height=2)
            label.pack()

            button = tk.Button(button_frame, bg=self.rgb_to_hex(color), width=14, height=6, command=lambda n=name: self.switch_mask(n))
            button.pack()

        # Add erase buttons
        for name, size in self.erase_sizes.items():
            button_frame = tk.Frame(erase_frame, width=100, height=100)
            button_frame.pack_propagate(False)
            button_frame.pack(side=tk.TOP, pady=5)

            label = tk.Label(button_frame, text=f"Erase {name}", font=("Arial", 10), width=14, height=2)
            label.pack()

            button = tk.Button(button_frame, text="E", width=14, height=6, command=lambda n=name, s=size: self.activate_erase_mode(n, s))
            button.pack()

        # Canvas for drawing
        self.canvas = tk.Canvas(self, width=2400, height=1800, bg="white")
        self.canvas.pack(expand=True, fill=tk.BOTH)

        self.display_image(self.images[self.current_image_index])
        self.canvas.bind("<ButtonPress-1>", self.start_draw)
        self.canvas.bind("<B1-Motion>", self.draw)
        self.canvas.bind("<ButtonRelease-1>", self.stop_draw)

        # Toggle mode with space bar
        self.bind("<space>", self.toggle_erase_mode)

    def toggle_erase_mode(self, event):
        self.erase_mode = not self.erase_mode
        mode = "Erase" if self.erase_mode else "Draw"
        self.title(f"Multi-Mask Image Editor - {mode} Mode")

    def activate_erase_mode(self, mask_name, size):
        self.current_mask_name = mask_name
        self.erase_mode = True
        self.erase_size = size
        self.title(f"Multi-Mask Image Editor - Erase Mode ({mask_name}, Size {size})")

    def rgb_to_hex(self, rgb):
        return "#%02x%02x%02x" % rgb

    def create_mask_paths(self, image_name):
        mask_paths = {}
        for name in self.brush_colors:
            folder_path = os.path.join(self.master.mask_folder, f"mask_{name.lower()}")
            os.makedirs(folder_path, exist_ok=True)
            mask_paths[name] = os.path.join(folder_path, f"{image_name}.png")
        return mask_paths

    def load_masks(self, image_name):
        mask_paths = self.create_mask_paths(image_name)
        for name, path in mask_paths.items():
            if os.path.exists(path):
                self.masks[name] = Image.open(path).convert("L")
            else:
                self.masks[name] = Image.new("L", (self.image.width // 3, self.image.height // 3), 0)

    def display_image(self, img_info):
        self.image = Image.open(img_info['image']).convert("RGBA")
        self.image = self.image.resize((self.image.width * 3, self.image.height * 3), Image.NEAREST)
        image_name = os.path.splitext(os.path.basename(img_info['image']))[0]
        self.load_masks(image_name)
        self.refresh_image()

    def refresh_image(self):
        combined_mask = Image.new("RGBA", self.image.size, (255, 255, 255, 0))
        for name, mask in self.masks.items():
            resized_mask = mask.resize(self.image.size, Image.NEAREST)
            color = self.brush_colors[name]
            mask_with_alpha = Image.new("RGBA", self.image.size, (*color, int(self.opacity / 100 * 255)))
            combined_mask = Image.alpha_composite(combined_mask, Image.composite(mask_with_alpha, combined_mask, resized_mask))

        self.combined_image = Image.alpha_composite(self.image, combined_mask)
        self.tk_image = ImageTk.PhotoImage(self.combined_image)
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.tk_image)
        self.canvas.config(scrollregion=self.canvas.bbox(tk.ALL))

    def update_generic_mask(self, image_name):
        generic_mask_path = os.path.join(self.master.mask_folder, f"{image_name}.png")
        generic_mask = Image.new("L", (self.image.width // 3, self.image.height // 3), 0)
        for mask in self.masks.values():
            generic_mask = Image.composite(mask, generic_mask, mask)
        generic_mask.save(generic_mask_path)

    def start_draw(self, event):
        self.drawing = True
        self.last_x, self.last_y = event.x // 3, event.y // 3

    def draw(self, event):
        if self.drawing:
            brush_size = self.erase_size if self.erase_mode else self.brush_sizes[self.current_mask_name]
            draw = ImageDraw.Draw(self.masks[self.current_mask_name])
            fill = 0 if self.erase_mode else 255
            draw.line((self.last_x, self.last_y, event.x // 3, event.y // 3), fill=fill, width=brush_size)
            self.last_x, self.last_y = event.x // 3, event.y // 3
            self.refresh_image()

    def stop_draw(self, event):
        self.drawing = False

    def switch_mask(self, mask_name):
        self.current_mask_name = mask_name
        self.erase_mode = False  # Reset to draw mode when switching masks
        self.title(f"Multi-Mask Image Editor - Draw Mode ({mask_name})")

    def save_masks(self):
        img_info = self.images[self.master.current_image_index]
        image_name = os.path.splitext(os.path.basename(img_info['image']))[0]
        mask_paths = self.create_mask_paths(image_name)
        for name, mask in self.masks.items():
            resized_mask = mask.resize((self.image.width // 3, self.image.height // 3), Image.NEAREST)
            resized_mask.save(mask_paths[name])
        self.update_generic_mask(image_name)

if __name__ == "__main__":
    image_folder = '../data/unet-dataset/images-vasi/'
    mask_folder = '../data/unet-dataset/masks-vasi/'

    app = ImageEditorApp(image_folder, mask_folder)
    app.mainloop()
