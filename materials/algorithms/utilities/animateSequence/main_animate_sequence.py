import os
from tkinter import Tk, Canvas, Scrollbar, Scale, Button, Toplevel, Frame
from tkinter import filedialog
from sequenceSelection import get_oldest_images, show_folder_grid

def exit_fullscreen(event):
    root.quit()

def main():
    global root, canvas, scrollbar, scroll_frame, folders, folder_sequences
    root = Tk()
    root.title("Image Sequence Viewer")
    
    # Set the window to a specific size and allow resizing
    root.geometry("1200x800")  # Windowed mode with 1200x800 dimensions
    root.resizable(True, True)  # Allow resizing

    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()

    parent_folder_path = filedialog.askdirectory(title="Select Parent Folder")

    folders = sorted([os.path.join(parent_folder_path, d) for d in os.listdir(parent_folder_path) if os.path.isdir(os.path.join(parent_folder_path, d))])
    folder_sequences = [get_oldest_images(folder) for folder in folders]

    if not any(folder_sequences):
        print("No images found in any folder!")
        return

    canvas = Canvas(root)
    scroll_frame = Frame(canvas)
    scrollbar = Scrollbar(root, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)

    slider_window = Toplevel(root)
    slider_window.title("Controls")
    slider_window.geometry("300x200+200+200")
    
    speed_slider = Scale(slider_window, from_=10, to=500, orient="horizontal", label="Speed (ms)", bg="white")
    speed_slider.set(300)
    speed_slider.pack(padx=20, pady=10)

    seek_slider = Scale(slider_window, from_=0, to=0, orient="horizontal", label="Seek Frame", bg="white")
    seek_slider.pack(padx=20, pady=10)

    close_button = Button(root, text="x", command=root.quit, font=("Arial", 12), bg="red", fg="white")
    close_button.place(relx=0.98, rely=0.02, anchor="ne")

    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    canvas.create_window((0, 0), window=scroll_frame, anchor="nw")

    def on_frame_configure(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    scroll_frame.bind("<Configure>", on_frame_configure)
    canvas.bind_all("<MouseWheel>", lambda event: canvas.yview_scroll(int(-1 * (event.delta / 120)), "units"))

    show_folder_grid(root, screen_width, screen_height, speed_slider, seek_slider, folders, folder_sequences, scroll_frame, canvas, scrollbar)
    root.mainloop()


if __name__ == "__main__":
    main()
