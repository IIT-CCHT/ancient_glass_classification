from tkinter import Frame, Scale, Button, Canvas
from PIL import Image, ImageTk
import threading

class AnimationControls:
    def __init__(self, parent):
        self.parent = parent
        self.sequence = []
        self.frame_duration = 3000  # Default frame duration in ms
        self.crossfade_duration = 1000  # Default crossfade duration in ms
        self.current_frame = 0
        self.paused = True
        self.is_crossfading = False  # To manage crossfading state

        # Upper frame for animation display
        self.display_frame = Frame(self.parent)
        self.display_frame.pack(side="top", fill="both", expand=True)

        # Canvas for displaying animation frames
        self.canvas = Canvas(self.display_frame, bg="black")
        self.canvas.pack(fill="both", expand=True)

        # Lower frame for controls, adjusted height
        self.control_frame = Frame(self.parent, height=80)  # Adjusted height for control layout
        self.control_frame.pack(side="bottom", fill="x")

        # Arrange controls in a single row
        self.play_pause_button = Button(self.control_frame, text="Play", command=self.toggle_play_pause, width=10)
        self.play_pause_button.pack(side="left", padx=5, pady=5)

        self.frame_duration_slider = Scale(
            self.control_frame, from_=0, to=4000, orient="horizontal", label="Frame Duration (ms)", width=15
        )
        self.frame_duration_slider.set(self.frame_duration)
        self.frame_duration_slider.pack(side="left", padx=5, fill="x", expand=True)

        self.crossfade_slider = Scale(
            self.control_frame, from_=0, to=2000, orient="horizontal", label="Crossfade (ms)", width=15
        )
        self.crossfade_slider.set(self.crossfade_duration)
        self.crossfade_slider.pack(side="left", padx=5, fill="x", expand=True)

        self.seek_slider = Scale(self.control_frame, from_=0, to=0, orient="horizontal", label="Seek", width=15)
        self.seek_slider.pack(side="left", padx=5, fill="x", expand=True)
        self.seek_slider.bind("<Motion>", self.update_frame_from_seek)

    def load_sequence(self, sequence):
        """Load a new sequence for animation."""
        self.sequence = sequence
        self.current_frame = 0
        self.seek_slider.config(to=len(sequence) - 1)
        self.seek_slider.set(0)
        self.paused = True
        self.display_frame_content()  # Ensure the first frame displays immediately

    def toggle_play_pause(self):
        """Toggle between play and pause states."""
        self.paused = not self.paused
        self.play_pause_button.config(text="Pause" if not self.paused else "Play")
        
        if not self.paused:
            self.animate_sequence()

    def update_frame_from_seek(self, event):
        """Update the displayed frame based on the seek slider."""
        if self.paused:  # Update only when paused
            self.current_frame = int(self.seek_slider.get())
            self.display_frame_content()

    def display_frame_content(self):
        """Display the current frame on the canvas, maintaining aspect ratio."""
        if self.sequence:
            img = Image.open(self.sequence[self.current_frame])
            
            # Calculate aspect ratio while maintaining full visibility within canvas
            canvas_width = self.display_frame.winfo_width()
            canvas_height = self.display_frame.winfo_height()
            img_width, img_height = img.size
            scale_factor = min(canvas_width / img_width, canvas_height / img_height)
            new_width = max(1, int(img_width * scale_factor))
            new_height = max(1, int(img_height * scale_factor))
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

            img_tk = ImageTk.PhotoImage(img)
            self.canvas.create_image((canvas_width - new_width) // 2, (canvas_height - new_height) // 2, anchor="nw", image=img_tk)
            self.canvas.image = img_tk  # Keep reference to avoid garbage collection

    def animate_sequence(self):
        """Animate the sequence with continuous crossfade effect."""
        if not self.paused and self.sequence:
            next_frame = (self.current_frame + 1) % len(self.sequence)
            self.continuous_crossfade(self.current_frame, next_frame)
            self.current_frame = next_frame
            self.seek_slider.set(self.current_frame)
            
            # Schedule the next frame update based on the frame duration slider
            self.parent.after(self.frame_duration_slider.get(), self.animate_sequence)

    def continuous_crossfade(self, current_frame, next_frame):
        """Create a continuous crossfade from the current frame to the next frame."""
        current_img = Image.open(self.sequence[current_frame])
        next_img = Image.open(self.sequence[next_frame])

        # Resize images to fit the canvas with aspect ratio
        canvas_width, canvas_height = self.display_frame.winfo_width(), self.display_frame.winfo_height()
        current_img = self.resize_image_to_fit(current_img, canvas_width, canvas_height)
        next_img = self.resize_image_to_fit(next_img, canvas_width, canvas_height)

        # Crossfade effect with smooth transition
        steps = max(1, int(self.crossfade_slider.get() / 10))
        self.fade_step(0, steps, current_img, next_img)

    def fade_step(self, step, steps, current_img, next_img):
        """Recursive fading steps to blend the current and next images."""
        if step <= steps and not self.paused:
            # Blend current image out as next image fades in
            fade_out_alpha = 1 - (step / steps)
            fade_in_alpha = step / steps
            blended_img = Image.blend(current_img, next_img, fade_in_alpha)
            
            img_tk = ImageTk.PhotoImage(blended_img)
            self.canvas.create_image(0, 0, anchor="nw", image=img_tk)
            self.canvas.image = img_tk  # Store reference to avoid garbage collection
            
            # Schedule the next step in the fade process
            self.parent.after(int(self.crossfade_duration / steps), lambda: self.fade_step(step + 1, steps, current_img, next_img))

    def resize_image_to_fit(self, img, canvas_width, canvas_height):
        """Resize an image to fit within the canvas while maintaining aspect ratio."""
        img_width, img_height = img.size
        scale_factor = min(canvas_width / img_width, canvas_height / img_height)
        new_width = int(img_width * scale_factor)
        new_height = int(img_height * scale_factor)
        return img.resize((new_width, new_height), Image.Resampling.LANCZOS)
