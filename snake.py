import tkinter as tk
import os
from PIL import Image, ImageTk

CELL_SIZE = 30
GRID_SIZE = 20
CANVAS_SIZE = CELL_SIZE * GRID_SIZE
START_SPEED = 115 
MIN_SPEED = 55

class Snakegame:
    def __init__(self, root):
        self.root = root
        self.root.title("snake")
        self.root.resizable(False, False)
        self.asset_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
        self.images = {}
        self.game_running = False
        self.paused = False 
        self.snake = []
        self.direction = "Right"
        self.next_direction = "Right"
        self.food = None
        self.score = 0
        self.speed = START_SPEED
        self.load_images()
        self.canvas = tk.Canvas(
            root,
            width=CANVAS_SIZE,
            height=CANVAS_SIZE,
            bg="#10192f", highlightthickness=0,
        )
        self.canvas.pack()

    def load_images(self):
        names = {
            "head": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l.jpg",
            "apple": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l (3).jpg",
            "straight": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l (2).jpg",
            "corner": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l (1).jpg",
        }

        for key, filename in names.items():
            path = os.path.join(self.asset_dir, filename)
            image = Image.open(path).convert("RGBA")
            image = image.resize((CELL_SIZE, CELL_SIZE), Image.Resampling.LANCZOS)
            self.images[key] = ImageTk.PhotoImage(image)

if __name__ == "__main__":
    root = tk.Tk()
    Snakegame(root)
    root.mainloop()
    
