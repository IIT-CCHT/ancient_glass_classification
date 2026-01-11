import cv2
import numpy as np
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk

class HomographyApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Homography Alignment Tool")
        self.canvas = tk.Canvas(root, width=800, height=600)
        self.canvas.pack()

        self.folder_path = filedialog.askdirectory(title="Select Folder with Images")
        self.images = self.load_images(self.folder_path)
        self.resized_images = [self.resize_image(img, (800, 600)) for img in self.images]
        self.points = []
        self.first_image_points = []
        self.current_image = 0

        if self.resized_images:
            self.display_image(self.resized_images[0])

    def load_images(self, folder_path):
        import os
        images = []
        for filename in os.listdir(folder_path):
            if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                img = cv2.imread(os.path.join(folder_path, filename))
                if img is not None:
                    images.append(img)
        return images

    def resize_image(self, img, dimensions):
        return cv2.resize(img, dimensions, interpolation=cv2.INTER_AREA)

    def display_image(self, img, opacity=1.0):
        self.canvas.delete("all")
        if opacity < 1.0:
            img = cv2.addWeighted(img, opacity, self.resized_images[0], 1-opacity, 0)
        self.img_tk = ImageTk.PhotoImage(image=Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))
        self.canvas.create_image(0, 0, anchor="nw", image=self.img_tk)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

    def on_canvas_click(self, event):
        if len(self.points) < 4:
            colors = ['red', 'green', 'blue', 'yellow']
            self.points.append((event.x, event.y))
            self.canvas.create_oval(event.x - 5, event.y - 5, event.x + 5, event.y + 5, fill=colors[len(self.points) - 1])
            if self.current_image == 0:
                self.first_image_points.append((event.x, event.y))
            if len(self.points) == 4 and self.current_image == 0:
                messagebox.showinfo("Completed", "First image points selection completed. Click 'OK' to continue.")
                self.next_image()
            elif len(self.points) == 4 and self.current_image != 0:
                self.apply_perspective_transform()

    def apply_perspective_transform(self):
        if len(self.first_image_points) >= 4 and len(self.points) >= 4:
            pts1 = np.float32(self.first_image_points[:4])
            pts2 = np.float32(self.points[:4])
            M = cv2.getPerspectiveTransform(pts2, pts1)
            transformed = cv2.warpPerspective(self.resized_images[self.current_image], M, (800, 600))
            self.display_image(transformed, opacity=0.5)

    def next_image(self):
        self.current_image += 1
        if self.current_image < len(self.resized_images):
            self.points = []
            self.display_image(self.resized_images[self.current_image])
        else:
            messagebox.showinfo("Completion", "All images processed.")

if __name__ == "__main__":
    root = tk.Tk()
    app = HomographyApp(root)
    root.mainloop()
