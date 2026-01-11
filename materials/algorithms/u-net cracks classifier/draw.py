import tkinter as tk
from tkinter import ttk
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
        mask_files = [f for f in os.listdir(self.mask_folder) if os.path.isfile(os.path.join(self.mask_folder, f))]
        return [{'image': os.path.join(self.image_folder, img), 'mask': os.path.join(self.mask_folder, mask)}
                for img, mask in zip(image_files, mask_files)]

    def on_select(self, event):
        if self.listbox_has_focus:
            self.drawing_window.save_mask()  # Save the current mask before switching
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
        self.title("Image Editor")
        self.master = master
        self.images = master.images
        self.current_image_index = master.current_image_index
        self.invert_buttons = False  # Flag to invert button behavior

        self.canvas = tk.Canvas(self, width=1600, height=1200)  # Double the canvas size
        self.canvas.pack(expand=True, fill=tk.BOTH)

        self.display_image(self.images[self.current_image_index])
        self.canvas.bind("<ButtonPress-1>", self.start_draw)
        self.canvas.bind("<B1-Motion>", self.draw)
        self.canvas.bind("<ButtonRelease-1>", self.stop_draw)
        self.canvas.bind("<ButtonPress-3>", self.start_draw)
        self.canvas.bind("<B3-Motion>", self.draw)
        self.canvas.bind("<ButtonRelease-3>", self.stop_draw)

        self.bind("<space>", self.toggle_invert_buttons)  # Bind space bar to toggle inversion

        self.drawing = False

    def display_image(self, img_info):
        self.image = Image.open(img_info['image']).convert("RGBA")
        self.original_mask = Image.open(img_info['mask']).convert("L")

        # Double the size of the image and mask
        self.image = self.image.resize((self.image.width * 2, self.image.height * 2), Image.NEAREST)
        self.mask = self.original_mask.resize((self.original_mask.width * 2, self.original_mask.height * 2), Image.NEAREST)

        self.mask_layer = Image.new("RGBA", self.image.size, (255, 255, 255, 0))
        mask_with_alpha = Image.new("L", self.mask.size, 128)
        self.mask_layer.paste(mask_with_alpha, (0, 0), self.mask)

        self.combined_image = Image.alpha_composite(self.image, self.mask_layer)
        self.tk_image = ImageTk.PhotoImage(self.combined_image)

        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.tk_image)
        self.canvas.config(scrollregion=self.canvas.bbox(tk.ALL))

    def start_draw(self, event):
        self.drawing = True
        self.last_x, self.last_y = event.x, event.y
        if self.invert_buttons:
            self.brush_color = 0 if event.num == 1 else 255  # Invert colors if flag is set
        else:
            self.brush_color = 255 if event.num == 1 else 0

    def draw(self, event):
        if self.drawing:
            draw = ImageDraw.Draw(self.mask)
            draw.line((self.last_x, self.last_y, event.x, event.y), fill=self.brush_color, width=13)
            self.last_x, self.last_y = event.x, event.y
            self.update_mask_layer()
            self.refresh_image()

    def stop_draw(self, event):
        self.drawing = False

    def update_mask_layer(self):
        self.mask_layer = Image.new("RGBA", self.image.size, (255, 255, 255, 0))
        mask_with_alpha = Image.new("L", self.mask.size, 128)
        self.mask_layer.paste(mask_with_alpha, (0, 0), self.mask)

    def refresh_image(self):
        self.combined_image = Image.alpha_composite(self.image, self.mask_layer)
        self.tk_image = ImageTk.PhotoImage(self.combined_image)
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.tk_image)
        self.canvas.config(scrollregion=self.canvas.bbox(tk.ALL))

    def save_mask(self):
        img_info = self.images[self.master.current_image_index]
        # Resize the mask back to its original size before saving
        resized_mask = self.mask.resize((self.original_mask.width, self.original_mask.height), Image.NEAREST)
        resized_mask.save(img_info['mask'])

    def toggle_invert_buttons(self, event):
        self.invert_buttons = not self.invert_buttons


if __name__ == "__main__":
    image_folder = '../data/unet-dataset/images-vasi/'
    mask_folder = '../data/unet-dataset/masks-vasi/'

    app = ImageEditorApp(image_folder, mask_folder)
    app.mainloop()
