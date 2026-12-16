import tkinter as tk
import os
import json
from PIL import Image, ImageTk

CELL_SIZE = 30
GRID_SIZE = 20
CANVAS_SIZE = CELL_SIZE * GRID_SIZE
START_SPEED = 115 
MIN_SPEED = 55

CORNER_ROTATIONS = {
    frozenset(((1, 0), (0, 1))): 0,
    frozenset(((1, 0), (0, -1))): 90,
    frozenset(((-1, 0), (0, -1))): 180,
    frozenset(((-1, 0), (0, 1))): 270,
}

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
        self.profile = self.load_profile()
        self.canvas = tk.Canvas(
            root,
            width=CANVAS_SIZE,
            height=CANVAS_SIZE,
            bg="#10192f", highlightthickness=0,
        )
        self.canvas.pack()
        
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
       
    def draw_game(self):
        self.canvas.delete("all")
        for index, segment in enumerate(self.snake):
            if index == 0:
                image = self.images["head"]
            elif index == len(self.snake) - 1:
                previous = self.snake[index - 1]
                image = self.images[
                    "straight" if previous[1] == segment[1] else "straight_vertical"
                ]
            else:
                previous = self.snake[index - 1]
                following = self.snake[index + 1]
                if previous[0] == following[0] == segment[0]:
                    image = self.images["straight_vertical"]
                elif previous[1] == following[1] == segment[1]:
                    image = self.images["straight"]
                else:
                    connections = frozenset(
                        (
                            (previous[0] - segment[0], previous[1] - segment[1]),
                            (following[0] - segment[0], following[1] - segment[1]),
                        )
                    )
                    angle = CORNER_ROTATIONS[connections]
                    image = self.images[f"corner_{angle}"]

            self.canvas.create_image(
                segment[0] * CELL_SIZE,
                segment[1] * CELL_SIZE,
                anchor="nw",
                image=image,
            )
        if self.food:
            self.canvas.create_image(
                self.food[0] * CELL_SIZE,
                self.food[1] * CELL_SIZE,
                anchor="nw",
                image=self.images["apple"],
            )
        self.canvas.create_text(
            10, 10, text=f"Score: {self.score}", fill="white", font=("Arial", 12), anchor="nw"
        )

    def place_food(self):
        import random
        while True:
            food_position = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
            if food_position not in self.snake:
                self.food = food_position
                break

    def load_profile(self):
        profile_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "profile.json"
        )

        try:
            with open(profile_path, "r") as file:
                return json.load(file)
        except (FileNotFoundError, json.JSONDecodeError):
            return {
                "player_name": "Player",
                "highest_score": 0,
                "lowest_score": None,
            }

    def save_profile(self):
        profile_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "profile.json"
        )

        with open(profile_path, "w") as file:
            json.dump(self.profile, file, indent=4)  

    def record_score(self):
        score = self.score
        lowest = self.profile["lowest_score"]

        if score > self.profile["highest_score"]:
            self.profile["highest_score"] = score

        if lowest is None or score < lowest:
            self.profile["lowest_score"] = score

        self.save_profile()  

    def game_loop(self):
        if not self.game_running or self.paused:
            return
        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        if self.direction == "Up":
            new_head = (head_x, head_y - 1)
        elif self.direction == "Down":
            new_head = (head_x, head_y + 1)
        elif self.direction == "Left":
            new_head = (head_x - 1, head_y)
        elif self.direction == "Right":
            new_head = (head_x + 1, head_y)

        if (
            new_head in self.snake
            or not (0 <= new_head[0] < GRID_SIZE)
            or not (0 <= new_head[1] < GRID_SIZE)
        ):
            self.game_over()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food:
            self.score += 1
            if self.speed > MIN_SPEED:
                self.speed -= 5
            self.place_food()
        else:
            self.snake.pop()

        self.draw_game()
        self.root.after(self.speed, self.game_loop)

    def start_game(self):
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = None
        self.next_direction = None
        self.food = None
        self.score = 0
        self.speed = START_SPEED
        self.game_running = True
        self.paused = False
        self.place_food()
        self.draw_game()

    def show_start_screen(self):
        self.canvas.delete("all")
        self.canvas.create_text(
            CANVAS_SIZE // 2,
            CANVAS_SIZE // 2 - 30,
            text="Snake Game",
            fill="white",
            font=("Arial", 32),
        )
        self.canvas.create_text(
            CANVAS_SIZE // 2,
            CANVAS_SIZE // 2 + 10,
            text="Press Enter to Start",
            fill="white",
            font=("Arial", 16),
        )
        self.canvas.create_text(
            CANVAS_SIZE // 2,
            CANVAS_SIZE // 2 + 40,
            text="Use Arrow Keys or WASD to Move",
            fill="white",
            font=("Arial", 12),
        )
        self.canvas.create_text(
            CANVAS_SIZE // 2,
            CANVAS_SIZE // 2 + 60,
            text="Press Space to Pause/Resume",
            fill="white",
            font=("Arial", 12),
        )

        button = tk.Button(self.root, text="My Profile", command=self.on_button_click)
        self.canvas.create_window(CANVAS_SIZE // 2, CANVAS_SIZE // 2 + 90, window=button)

    def on_button_click(self):
        lowest = self.profile["lowest_score"]

        if lowest is None:
            lowest = "No games yet"

        profile_window = tk.Toplevel(self.root)
        profile_window.title("My Profile")

        tk.Label(
            profile_window,
            text=f"Player: {self.profile['player_name']}",
            font=("Arial", 16),
        ).pack(padx=20, pady=5)

        tk.Label(
            profile_window,
            text=f"Highest Score: {self.profile['highest_score']}",
            font=("Arial", 16),
        ).pack(padx=20, pady=5)

        tk.Label(
            profile_window,
            text=f"Lowest Score: {lowest}",
            font=("Arial", 16),
        ).pack(padx=20, pady=5)


    

    def change_direction(self, new_direction):
        if self.paused:
            return

        if not self.game_running or self.paused:
            return

        if self.direction is None:
            self.direction = new_direction
            self.next_direction = new_direction
            self.game_loop()
            return
        
        opposite_directions = {
            "Up": "Down",
            "Down": "Up",
            "Left": "Right",
            "Right": "Left",
        }
        if new_direction != opposite_directions.get(self.direction):
            self.next_direction = new_direction

    def start_or_restart(self, event=None):
        if not self.game_running:
            self.start_game()
        elif self.paused:
            self.toggle_pause()

    def game_over(self):
        self.game_running = False
        self.record_score()
        self.game_running = False
        self.canvas.create_text(
            CANVAS_SIZE // 2,
            CANVAS_SIZE // 2 - 20,
            text="Game Over",
            fill="red",
            font=("Arial", 32),
        )
        self.canvas.create_text(
            CANVAS_SIZE // 2,
            CANVAS_SIZE // 2 + 20,
            text=f"Score: {self.score}",
            fill="white",
            font=("Arial", 16),
        )
        self.canvas.create_text(
            CANVAS_SIZE // 2,
            CANVAS_SIZE // 2 + 50,
            text="Press Enter to Restart",
            fill="white",
            font=("Arial", 12),
        )

    def toggle_pause(self, event=None):
        if not self.game_running:
            return
        self.paused = not self.paused
        if self.paused:
            self.canvas.create_text(
                CANVAS_SIZE // 2,
                CANVAS_SIZE // 2,
                text="Paused",
                fill="white",
                font=("Arial", 24),
                tags="pause_text",
            )
        else:
            self.canvas.delete("pause_text")
            self.game_loop()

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
            if key == "straight":
                self.images["straight_vertical"] = ImageTk.PhotoImage(image.rotate(90))
            elif key == "corner":
                for angle in (0, 90, 180, 270):
                    self.images[f"corner_{angle}"] = ImageTk.PhotoImage(
                        image.rotate(angle)
                    )

if __name__ == "__main__":
    root = tk.Tk()
    Snakegame(root)
    root.mainloop()
    
