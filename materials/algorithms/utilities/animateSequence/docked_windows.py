from tkinter import Tk, Canvas, Frame, Scrollbar, RIGHT, LEFT, Y, BOTH, BOTTOM, TOP, X
from tkinter.ttk import Notebook

# Create the main window with a fixed size
main_window = Tk()
main_window.title("Docked Windows with Scrollable Tab and Split Tab 2")
main_window.geometry("1366x732")

# Create the left frame with a fixed width of 400 pixels and a scrollbar
frame1 = Frame(main_window, width=400, height=732, bg="lightblue")
frame1.pack_propagate(False)  # Prevent the frame from resizing to fit its content
frame1.pack(side="left", fill="y")

# Canvas with scrollbar for the left frame
canvas_left = Canvas(frame1, bg="white")
scrollbar_left = Scrollbar(frame1, orient="vertical", command=canvas_left.yview)
canvas_left.configure(yscrollcommand=scrollbar_left.set)
scrollbar_left.pack(side=RIGHT, fill=Y)
canvas_left.pack(side=LEFT, fill=BOTH, expand=True)

# Add content to the left canvas (for demonstration)
for i in range(20):  # Example content
    canvas_left.create_text(10, i * 30 + 10, anchor="nw", text=f"Left Content Line {i + 1}")

canvas_left.config(scrollregion=canvas_left.bbox("all"))  # Update scroll region

# Create the right frame with a Notebook (Tabbed Interface) to occupy remaining space
frame2 = Frame(main_window)
frame2.pack(side="right", fill="both", expand=True)

# Add Notebook widget to frame2
notebook = Notebook(frame2)
notebook.pack(fill="both", expand=True)

# Create tabs for the notebook
tab1 = Frame(notebook)
tab2 = Frame(notebook)

# Add tabs to the notebook
notebook.add(tab1, text="Tab 1")
notebook.add(tab2, text="Tab 2")

# Scrollable Canvas in Tab 1
canvas_tab1 = Canvas(tab1, bg="white")
scrollbar_tab1 = Scrollbar(tab1, orient="vertical", command=canvas_tab1.yview)
canvas_tab1.configure(yscrollcommand=scrollbar_tab1.set)
scrollbar_tab1.pack(side=RIGHT, fill=Y)
canvas_tab1.pack(side=LEFT, fill=BOTH, expand=True)

# Add content to the canvas in Tab 1 (for demonstration)
for i in range(20):  # Example content
    canvas_tab1.create_text(10, i * 30 + 10, anchor="nw", text=f"Tab 1 Content Line {i + 1}")

canvas_tab1.config(scrollregion=canvas_tab1.bbox("all"))  # Update scroll region

# Set up two docked frames in Tab 2
top_frame = Frame(tab2, bg="lightcoral")
top_frame.pack(side=TOP, fill=BOTH, expand=True)  # Top frame expands to fill remaining space

bottom_frame = Frame(tab2, bg="lightblue", height=200)
bottom_frame.pack(side=BOTTOM, fill=X)  # Fixed height bottom frame

# Populate top frame and bottom frame with content as needed
top_canvas = Canvas(top_frame, bg="white")
top_canvas.pack(fill=BOTH, expand=True)
top_canvas.create_text(10, 10, anchor="nw", text="Top Frame Content")

bottom_canvas = Canvas(bottom_frame, bg="white")
bottom_canvas.pack(fill=BOTH, expand=True)
bottom_canvas.create_text(10, 10, anchor="nw", text="Bottom Frame Content")

# Run the application
main_window.mainloop()
