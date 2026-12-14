import os
import random
import tkinter as tk
from tkinter import font

from PIL import Image, ImageTk

from profile import ProfileApp


CELL_SIZE = 30
GRID_SIZE = 20
CANVAS_SIZE = CELL_SIZE * GRID_SIZE
START_SPEED = 115
MIN_SPEED = 55


class SnakeGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Snake")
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
        self.profile_window = None

        self.load_images()

        self.canvas = tk.Canvas(
            root,
            width=CANVAS_SIZE,
            height=CANVAS_SIZE,
            bg="#10192f",
            highlightthickness=0,
        )
        self.canvas.pack()
        self.draw_background()

        self.profile_button = tk.Button(
            root,
            text="Customize Game Profile",
            command=self.open_profile,
            font=("Arial", 12, "bold"),
            bg="#65a9ff",
            fg="white",
            padx=16,
            pady=6,
        )

        self.root.bind("<Up>", lambda event: self.change_direction("Up"))
        self.root.bind("<w>", lambda event: self.change_direction("Up"))
        self.root.bind("<W>", lambda event: self.change_direction("Up"))
        self.root.bind("<Down>", lambda event: self.change_direction("Down"))
        self.root.bind("<s>", lambda event: self.change_direction("Down"))
        self.root.bind("<S>", lambda event: self.change_direction("Down"))
        self.root.bind("<Left>", lambda event: self.change_direction("Left"))
        self.root.bind("<a>", lambda event: self.change_direction("Left"))
        self.root.bind("<A>", lambda event: self.change_direction("Left"))
        self.root.bind("<Right>", lambda event: self.change_direction("Right"))
        self.root.bind("<d>", lambda event: self.change_direction("Right"))
        self.root.bind("<D>", lambda event: self.change_direction("Right"))
        self.root.bind("<space>", self.toggle_pause)
        self.root.bind("<Return>", self.start_or_restart)
        self.show_start_screen()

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

    def draw_background(self):
        self.canvas.delete("all")
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                color = "#15213b" if (row + col) % 2 == 0 else "#10192f"
                self.canvas.create_rectangle(
                    col * CELL_SIZE,
                    row * CELL_SIZE,
                    (col + 1) * CELL_SIZE,
                    (row + 1) * CELL_SIZE,
                    fill=color,
                    outline="",
                )

    def show_start_screen(self):
        self.draw_background()
        title_font = font.Font(family="Arial", size=32, weight="bold")
        info_font = font.Font(family="Arial", size=14)
        self.canvas.create_text(
            CANVAS_SIZE / 2,
            CANVAS_SIZE / 2 - 75,
            text="SNAKE",
            fill="#65a9ff",
            font=title_font,
        )
        self.canvas.create_text(
            CANVAS_SIZE / 2,
            CANVAS_SIZE / 2,
            text="Use arrow keys or WASD",
            fill="white",
            font=info_font,
        )
        self.canvas.create_text(
            CANVAS_SIZE / 2,
            CANVAS_SIZE / 2 + 35,
            text="Press Enter to start",
            fill="#d8e8ff",
            font=info_font,
        )
        self.canvas.create_window(
            CANVAS_SIZE / 2,
            CANVAS_SIZE / 2 + 90,
            window=self.profile_button,
        )

    def open_profile(self):
        if self.profile_window is not None:
            try:
                if self.profile_window.winfo_exists():
                    self.profile_window.lift()
                    self.profile_window.focus_force()
                    return
            except tk.TclError:
                pass

        self.profile_window = tk.Toplevel(self.root)
        ProfileApp(self.profile_window)

    def start_or_restart(self, event=None):
        if self.game_running:
            return
        self.draw_background()
        self.score = 0
        self.speed = START_SPEED
        self.direction = "Right"
        self.next_direction = "Right"
        start_col = 7
        start_row = GRID_SIZE // 2
        self.snake = [
            (start_col, start_row),
            (start_col - 1, start_row),
            (start_col - 2, start_row),
        ]
        self.game_running = True
        self.paused = False
        self.place_food()
        self.update()

    def change_direction(self, new_direction):
        if not self.game_running or self.paused:
            return
        opposite = {"Up": "Down", "Down": "Up", "Left": "Right", "Right": "Left"}
        if new_direction != opposite[self.direction]:
            self.next_direction = new_direction

    def toggle_pause(self, event=None):
        if not self.game_running:
            return
        self.paused = not self.paused
        if self.paused:
            self.canvas.create_text(
                CANVAS_SIZE / 2,
                CANVAS_SIZE / 2,
                text="PAUSED",
                fill="white",
                font=("Arial", 28, "bold"),
                tags="pause",
            )
        else:
            self.canvas.delete("pause")
            self.update()

    def place_food(self):
        available = [
            (col, row)
            for row in range(GRID_SIZE)
            for col in range(GRID_SIZE)
            if (col, row) not in self.snake
        ]
        self.food = random.choice(available)

    def update(self):
        if not self.game_running:
            return
        if self.paused:
            return

        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        movement = {"Up": (0, -1), "Down": (0, 1), "Left": (-1, 0), "Right": (1, 0)}
        dx, dy = movement[self.direction]
        new_head = (head_x + dx, head_y + dy)

        if (
            new_head[0] < 0
            or new_head[0] >= GRID_SIZE
            or new_head[1] < 0
            or new_head[1] >= GRID_SIZE
            or new_head in self.snake
        ):
            self.game_over()
            return

        self.snake.insert(0, new_head)
        if new_head == self.food:
            self.score += 10
            self.speed = max(MIN_SPEED, START_SPEED - (self.score // 30) * 5)
            self.place_food()
        else:
            self.snake.pop()

        self.draw_game()
        self.root.after(self.speed, self.update)

    def draw_game(self):
        self.draw_background()

        food_x, food_y = self.food
        self.canvas.create_image(
            food_x * CELL_SIZE + CELL_SIZE // 2,
            food_y * CELL_SIZE + CELL_SIZE // 2,
            image=self.images["apple"],
        )

        for index in range(len(self.snake) - 1, 0, -1):
            col, row = self.snake[index]
            if index == len(self.snake) - 1:
                next_col, next_row = self.snake[index - 1]
            else:
                next_col, next_row = self.snake[index - 1]
            prev_col, prev_row = self.snake[index + 1] if index + 1 < len(self.snake) else (col, row)

            neighbor_from = (prev_col - col, prev_row - row)
            neighbor_to = (next_col - col, next_row - row)

            if neighbor_from == neighbor_to:
                continue

            if neighbor_from[0] == neighbor_to[0]:
                segment = "straight"
                angle = 90
            elif neighbor_from[1] == neighbor_to[1]:
                segment = "straight"
                angle = 0
            else:
                segment = "corner"
                angle = self.corner_angle(neighbor_from, neighbor_to)

            image = self.rotated_image(segment, angle)
            self.canvas.create_image(
                col * CELL_SIZE + CELL_SIZE // 2,
                row * CELL_SIZE + CELL_SIZE // 2,
                image=image,
            )

        head_x, head_y = self.snake[0]
        head_angle = {"Right": 0, "Down": 90, "Left": 180, "Up": 270}[self.direction]
        head_image = self.rotated_image("head", head_angle)
        self.canvas.create_image(
            head_x * CELL_SIZE + CELL_SIZE // 2,
            head_y * CELL_SIZE + CELL_SIZE // 2,
            image=head_image,
        )

        self.canvas.create_text(
            12,
            12,
            text=f"Score: {self.score}",
            anchor="nw",
            fill="white",
            font=("Arial", 12, "bold"),
        )

    def corner_angle(self, from_neighbor, to_neighbor):
        combinations = {
            ((-1, 0), (0, -1)): 0,
            ((-1, 0), (0, 1)): 270,
            ((1, 0), (0, -1)): 90,
            ((1, 0), (0, 1)): 180,
            ((0, -1), (-1, 0)): 0,
            ((0, -1), (1, 0)): 90,
            ((0, 1), (-1, 0)): 270,
            ((0, 1), (1, 0)): 180,
        }
        return combinations.get((from_neighbor, to_neighbor), 0)

    def rotated_image(self, key, angle):
        if angle == 0:
            image = self.images[key]
        else:
            cache_key = (key, angle)
            if not hasattr(self, "_rotated"):
                self._rotated = {}
            if cache_key not in self._rotated:
                source = os.path.join(
                    self.asset_dir,
                    {
                        "head": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l.jpg",
                        "apple": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l (3).jpg",
                        "straight": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l (2).jpg",
                        "corner": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l (1).jpg",
                    }[key],
                )
                pil_image = Image.open(source).convert("RGBA")
                pil_image = pil_image.resize((CELL_SIZE, CELL_SIZE), Image.Resampling.LANCZOS)
                pil_image = pil_image.rotate(-angle, expand=False)
                self._rotated[cache_key] = ImageTk.PhotoImage(pil_image)
            image = self._rotated[cache_key]
        return image

    def game_over(self):
        self.game_running = False
        self.canvas.create_rectangle(
            130,
            210,
            CANVAS_SIZE - 130,
            CANVAS_SIZE - 210,
            fill="#10192f",
            outline="#65a9ff",
            width=3,
        )
        self.canvas.create_text(
            CANVAS_SIZE / 2,
            250,
            text="GAME OVER",
            fill="#ff7777",
            font=("Arial", 30, "bold"),
        )
        self.canvas.create_text(
            CANVAS_SIZE / 2,
            305,
            text=f"Score: {self.score}",
            fill="white",
            font=("Arial", 16),
        )
        self.canvas.create_text(
            CANVAS_SIZE / 2,
            345,
            text="Press Enter to play again",
            fill="#d8e8ff",
            font=("Arial", 13),
        )


if __name__ == "__main__":
    root = tk.Tk()
    SnakeGame(root)
    root.mainloop()
