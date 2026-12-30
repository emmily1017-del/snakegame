import tkinter as tk
from tkinter import filedialog, messagebox
import os
import json
from PIL import Image, ImageDraw, ImageTk
import pygame
import requests

CELL_SIZE = 30
GRID_SIZE = 20
CANVAS_SIZE = CELL_SIZE * GRID_SIZE
START_SPEED = 115 
MIN_SPEED = 55
BACKGROUND_COLOR = "#10192f"
GRID_COLOR = "#1d2b46"
PANEL_COLOR = "#1a2742"
INPUT_COLOR = "#0b1428"
TEXT_COLOR = "#f4f7ff"
MUTED_COLOR = "#9aabc5"
ACCENT_COLOR = "#68e0aa"
SECONDARY_BUTTON_COLOR = "#304363"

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
        self.food_choice = tk.StringVar(master=self.root, value="apple")
        self.load_images()
        icon_path = os.path.join(self.asset_dir, "favicon.ico")
        self.root.iconbitmap(icon_path)
        self.profile = self.load_profile()
        self.canvas = tk.Canvas(
            root,
            width=CANVAS_SIZE,
            height=CANVAS_SIZE,
            bg=BACKGROUND_COLOR, highlightthickness=0,
        )
        self.canvas.pack()
        self.profile_overlay = None
        self.profile_overlay_window = None
        self.profile_edit_overlay = None
        self.profile_edit_window = None
        self.play_button_window = None
        self.avatar_button = None
        self.main_menu_button = None
        self.main_menu_button_window = None

        pygame.mixer.init()
        music_path = os.path.join(
            self.asset_dir, "freesound_community-gamemusic-6082.mp3"
        )
        pygame.mixer.music.load(music_path)
        pygame.mixer.music.set_volume(0.3)
        pygame.mixer.music.play(-1)  # -1 loops continuously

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
        self.hide_main_menu_button()
        self.canvas.delete("all")
        self.play_button_window = None
        for grid_index in range(GRID_SIZE + 1):
            position = grid_index * CELL_SIZE
            self.canvas.create_line(
                position, 0, position, CANVAS_SIZE, fill=GRID_COLOR
            )
            self.canvas.create_line(
                0, position, CANVAS_SIZE, position, fill=GRID_COLOR
            )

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
                image=self.images[self.food_choice.get()],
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
                profile = json.load(file)
            profile.setdefault("profile_picture", None)
            return profile
        except (FileNotFoundError, json.JSONDecodeError):
            return {
                "player_name": "Player",
                "highest_score": 0,
                "lowest_score": None,
                "profile_picture": None,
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

        url = "http://localhost:8000/scores/"
        payload = {
            "player_name": self.profile["player_name"],
            "lowest_score": self.profile["lowest_score"],
            "highest_score": self.profile["highest_score"],
        }

        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()  # Raises HTTPError for 4xx/5xx responses
            print("Created:", response.json())
        except requests.exceptions.RequestException as err:
            print("Request failed:", err)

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
            pygame.mixer.music.stop()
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
        self.close_profile_overlay()
        pygame.mixer.music.play(-1)  # -1 loops continuously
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
        self.hide_main_menu_button()
        self.canvas.delete("all")
        start_panel = tk.Frame(
            self.canvas,
            bg=PANEL_COLOR,
            padx=28,
            pady=24,
            highlightbackground=SECONDARY_BUTTON_COLOR,
            highlightthickness=1,
        )
        tk.Label(
            start_panel,
            text="SNAKE ARCADE",
            bg=INPUT_COLOR,
            fg=ACCENT_COLOR,
            font=("Arial", 9, "bold"),
            padx=12,
            pady=6,
        ).pack()
        tk.Label(
            start_panel,
            text="Snake Game",
            bg=PANEL_COLOR,
            fg=TEXT_COLOR,
            font=("Arial", 32, "bold"),
        ).pack(pady=(16, 4))
        tk.Label(
            start_panel,
            text="Eat, grow, and beat your best score.",
            bg=PANEL_COLOR,
            fg=MUTED_COLOR,
            font=("Arial", 10),
        ).pack()

        tk.Frame(start_panel, bg=SECONDARY_BUTTON_COLOR, height=2).pack(
            fill="x",
            padx=12,
            pady=(20, 16),
        )

        tk.Label(
            start_panel,
            text="Directions",
            bg=PANEL_COLOR,
            fg=TEXT_COLOR,
            font=("Arial", 10, "bold"),
        ).pack(pady=(0, 8))

        controls = tk.Frame(start_panel, bg=PANEL_COLOR)
        controls.pack(fill="x")
        for title, keys in (
            ("MOVE", "ARROWS  /  WASD"),
            ("PAUSE", "SPACE"),
        ):
            control_card = tk.Frame(
                controls,
                bg=INPUT_COLOR,
                padx=12,
                pady=10,
            )
            control_card.pack(side="left", fill="both", expand=True, padx=4)
            tk.Label(
                control_card,
                text=title,
                bg=INPUT_COLOR,
                fg=MUTED_COLOR,
                font=("Arial", 8, "bold"),
            ).pack()
            tk.Label(
                control_card,
                text=keys,
                bg=INPUT_COLOR,
                fg=TEXT_COLOR,
                font=("Arial", 10, "bold"),
            ).pack(pady=(5, 0))

        tk.Label(
            start_panel,
            text="Choose Your Fruit",
            bg=PANEL_COLOR,
            fg=TEXT_COLOR,
            font=("Arial", 10, "bold"),
        ).pack(pady=(12, 4))

        fruit_choices = tk.Frame(start_panel, bg=PANEL_COLOR)
        fruit_choices.pack()

        for fruit in ("apple", "banana"):
            tk.Radiobutton(
                fruit_choices,
                text=fruit.title(),
                value=fruit,
                variable=self.food_choice,
                image=self.images[fruit],
                compound="top",
                indicatoron=False,
                bg=INPUT_COLOR,
                fg=TEXT_COLOR,
                selectcolor=ACCENT_COLOR,
                activebackground=INPUT_COLOR,
                activeforeground=TEXT_COLOR,
                cursor="hand2",
                padx=8,
                pady=6,
            ).pack(side="left", padx=6)

        play_button = self.create_profile_button(
            start_panel,
            "Play Game",
            self.start_game,
            primary=True,
        )
        play_button.config(width=22)
        play_button.pack(fill="x", padx=4, pady=(20, 8))
        tk.Label(
            start_panel,
            text="or press ENTER",
            bg=PANEL_COLOR,
            fg=MUTED_COLOR,
            font=("Arial", 9),
        ).pack()
        self.play_button_window = self.canvas.create_window(
            CANVAS_SIZE // 2,
            CANVAS_SIZE // 2 + 5,
            window=start_panel,
        )

        avatar_image = self.create_profile_avatar()
        profile_button = tk.Button(
            self.canvas,
            image=avatar_image,
            command=self.on_button_click,
            bg=BACKGROUND_COLOR,
            activebackground=BACKGROUND_COLOR,
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            padx=0,
            pady=0,
            cursor="hand2",
        )
        self.avatar_button = profile_button
        profile_button.image = avatar_image
        self.canvas.create_window(
            CANVAS_SIZE - 20,
            20,
            anchor="ne",
            window=profile_button,
        )

    def on_button_click(self):
        if (
            self.profile_overlay is not None
            and self.profile_overlay.winfo_exists()
        ):
            return
        if self.play_button_window is not None:
            self.canvas.itemconfigure(self.play_button_window, state="hidden")

        lowest = self.profile["lowest_score"]
        if lowest is None:
            lowest = "No games yet"

        self.canvas.create_rectangle(
            0,
            0,
            CANVAS_SIZE,
            CANVAS_SIZE,
            fill=BACKGROUND_COLOR,
            stipple="gray50",
            outline="",
            tags="profile_backdrop",
        )

        profile_window = tk.Frame(
            self.canvas,
            bg=BACKGROUND_COLOR,
            padx=18,
            pady=14,
            highlightbackground=ACCENT_COLOR,
            highlightthickness=2,
        )
        self.profile_overlay = profile_window
        profile_window.pack_propagate(False)
        self.profile_overlay_window = self.canvas.create_window(
            CANVAS_SIZE // 2,
            CANVAS_SIZE // 2,
            window=profile_window,
            width=420,
            height=580,
        )

        tk.Label(
            profile_window,
            text="PLAYER PROFILE",
            bg=BACKGROUND_COLOR,
            fg=ACCENT_COLOR,
            font=("Arial", 11, "bold"),
        ).pack(pady=(18, 10))

        profile_card = tk.Frame(profile_window, bg=PANEL_COLOR)
        profile_card.pack(fill="both", expand=True, pady=(0, 12))

        picture_frame = tk.Frame(
            profile_card,
            bg=BACKGROUND_COLOR,
            padx=5,
            pady=5,
        )
        picture_frame.pack(pady=(18, 10))

        picture_label = tk.Label(
            picture_frame,
            text="No profile picture",
            bg=BACKGROUND_COLOR,
            fg=MUTED_COLOR,
            font=("Arial", 10),
            width=80,
            height=60,
        )
        picture_label.pack()
        self.display_profile_picture(
            picture_label,
            self.profile.get("profile_picture"),
            self.root,
            max_size=(300, 300),
        )

        player_label = tk.Label(
            profile_card,
            text=f"Player: {self.profile['player_name']}",
            bg=PANEL_COLOR,
            fg=TEXT_COLOR,
            font=("Arial", 16, "bold"),
        )
        player_label.pack(pady=(0, 14))

        score_row = tk.Frame(profile_card, bg=PANEL_COLOR)
        score_row.pack(fill="x", padx=14, pady=(0, 18))
        for title, value in (
            ("BEST SCORE", self.profile["highest_score"]),
            ("LOWEST SCORE", lowest),
        ):
            score_card = tk.Frame(score_row, bg=INPUT_COLOR, padx=12, pady=10)
            score_card.pack(side="left", fill="both", expand=True, padx=4)
            tk.Label(
                score_card,
                text=title,
                bg=INPUT_COLOR,
                fg=MUTED_COLOR,
                font=("Arial", 8, "bold"),
            ).pack()
            tk.Label(
                score_card,
                text=str(value),
                bg=INPUT_COLOR,
                fg=TEXT_COLOR,
                font=("Arial", 14, "bold"),
            ).pack(pady=(4, 0))

        self.create_profile_button(
            profile_window,
            "Edit Profile",
            lambda: self.edit_profile(
                profile_window, player_label, picture_label
            ),
            primary=True,
        ).pack(fill="x", pady=(0, 8))
        self.create_profile_button(
            profile_window,
            "Back",
            self.close_profile_overlay,
        ).pack(fill="x", pady=(0, 4))

    def close_profile_overlay(self):
        self.close_edit_overlay()
        self.canvas.delete("profile_backdrop")
        if (
            self.profile_overlay is not None
            and self.profile_overlay.winfo_exists()
        ):
            self.profile_overlay.destroy()
        self.profile_overlay = None
        self.profile_overlay_window = None
        if (
            self.play_button_window is not None
            and self.canvas.type(self.play_button_window)
        ):
            self.canvas.itemconfigure(self.play_button_window, state="normal")

    def close_edit_overlay(self):
        self.canvas.delete("edit_backdrop")
        if (
            self.profile_edit_overlay is not None
            and self.profile_edit_overlay.winfo_exists()
        ):
            self.profile_edit_overlay.destroy()
        self.profile_edit_overlay = None
        self.profile_edit_window = None
        if (
            self.profile_overlay_window is not None
            and self.canvas.type(self.profile_overlay_window)
        ):
            self.canvas.itemconfigure(
                self.profile_overlay_window,
                state="normal",
            )

    def create_profile_button(self, parent, text, command, primary=False):
        background = ACCENT_COLOR if primary else SECONDARY_BUTTON_COLOR
        foreground = BACKGROUND_COLOR if primary else TEXT_COLOR
        hover_background = "#83edbd" if primary else "#405779"
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=background,
            fg=foreground,
            activebackground=hover_background,
            activeforeground=foreground,
            relief="flat",
            borderwidth=0,
            font=("Arial", 10, "bold"),
            padx=12,
            pady=9,
            cursor="hand2",
        )
        button.bind("<Enter>", lambda _event: button.config(bg=hover_background))
        button.bind("<Leave>", lambda _event: button.config(bg=background))
        return button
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


        button = tk.Button(
            profile_window,
            text="Edit",
            command=lambda: self.edit_profile(
                profile_window, player_label, picture_label
            ),
        )
        button.pack(pady=5)

    def create_profile_avatar(self, size=56):
        picture_path = self.profile.get("profile_picture")
        image = None

        if picture_path:
            try:
                with Image.open(picture_path) as source:
                    source = source.convert("RGBA")
                    side = min(source.size)
                    left = (source.width - side) // 2
                    top = (source.height - side) // 2
                    image = source.crop(
                        (left, top, left + side, top + side)
                    ).resize((size, size), Image.Resampling.LANCZOS)
            except OSError as error:
                messagebox.showerror(
                    "Could Not Load Picture",
                    f"The profile picture could not be opened:\n{error}",
                    parent=self.root,
                )

        if image is None:
            image = Image.new("RGBA", (size, size), SECONDARY_BUTTON_COLOR)
            draw = ImageDraw.Draw(image)
            draw.ellipse(
                (int(size * 0.36), int(size * 0.18),
                 int(size * 0.64), int(size * 0.46)),
                fill=TEXT_COLOR,
            )
            draw.ellipse(
                (int(size * 0.17), int(size * 0.48),
                 int(size * 0.83), int(size * 1.14)),
                fill=TEXT_COLOR,
            )

        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        image.putalpha(mask)
        ImageDraw.Draw(image).ellipse(
            (1, 1, size - 2, size - 2),
            outline=ACCENT_COLOR,
            width=2,
        )
        return ImageTk.PhotoImage(image, master=self.canvas)

    def display_profile_picture(
        self, label, picture_path, parent, max_size=(200, 200)
    ):
        if not picture_path:
            label.config(image="", text="No profile picture")
            label.image = None
            return True

        try:
            with Image.open(picture_path) as source:
                image = source.convert("RGBA")
            image.thumbnail(max_size, Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(image, master=label)
        except OSError as error:
            messagebox.showerror(
                "Could Not Load Picture",
                f"The profile picture could not be opened:\n{error}",
                parent=parent,
            )
            label.config(image="", text="No profile picture")
            label.image = None
            return False

        label.config(image=photo, text="")
        label.image = photo
        return True

    def edit_profile(self, profile_window, player_label, picture_label):
        if (
            self.profile_edit_overlay is not None
            and self.profile_edit_overlay.winfo_exists()
        ):
            return
        if self.profile_overlay_window is not None:
            self.canvas.itemconfigure(
                self.profile_overlay_window,
                state="hidden",
            )
        self.canvas.create_rectangle(
            0,
            0,
            CANVAS_SIZE,
            CANVAS_SIZE,
            fill=BACKGROUND_COLOR,
            stipple="gray50",
            outline="",
            tags="edit_backdrop",
        )
        edit_window = tk.Frame(
            self.canvas,
            bg=BACKGROUND_COLOR,
            padx=18,
            pady=14,
            highlightbackground=ACCENT_COLOR,
            highlightthickness=2,
        )
        self.profile_edit_overlay = edit_window
        self.profile_edit_window = self.canvas.create_window(
            CANVAS_SIZE // 2,
            CANVAS_SIZE // 2,
            window=edit_window,
            width=420,
            height=580,
        )

        tk.Label(
            edit_window,
            text="EDIT YOUR PROFILE",
            bg=BACKGROUND_COLOR,
            fg=ACCENT_COLOR,
            font=("Arial", 12, "bold"),
        ).pack(pady=(18, 4))
        tk.Label(
            edit_window,
            text="Choose a display name and profile picture.",
            bg=BACKGROUND_COLOR,
            fg=MUTED_COLOR,
            font=("Arial", 9),
        ).pack(pady=(0, 12))

        edit_card = tk.Frame(edit_window, bg=PANEL_COLOR, padx=18, pady=16)
        edit_card.pack(fill="both", expand=True, padx=18, pady=(0, 16))

        tk.Label(
            edit_card,
            text="PLAYER NAME",
            bg=PANEL_COLOR,
            fg=MUTED_COLOR,
            font=("Arial", 9, "bold"),
        ).pack(anchor="w", pady=(0, 5))
        name_entry = tk.Entry(
            edit_card,
            width=30,
            bg=INPUT_COLOR,
            fg=TEXT_COLOR,
            insertbackground=TEXT_COLOR,
            selectbackground=ACCENT_COLOR,
            selectforeground=BACKGROUND_COLOR,
            relief="flat",
            borderwidth=0,
            font=("Arial", 11),
        )
        name_entry.insert(0, self.profile["player_name"])
        name_entry.pack(fill="x", ipady=8, pady=(0, 16))

        picture_path = tk.StringVar(
            self.root,
            value=self.profile.get("profile_picture") or "",
        )

        tk.Label(
            edit_card,
            text="PROFILE PICTURE",
            bg=PANEL_COLOR,
            fg=MUTED_COLOR,
            font=("Arial", 9, "bold"),
        ).pack(anchor="w", pady=(0, 5))
        preview_frame = tk.Frame(edit_card, bg=INPUT_COLOR, padx=8, pady=8)
        preview_frame.pack(pady=(0, 10))
        preview_label = tk.Label(
            preview_frame,
            text="No profile picture",
            bg=INPUT_COLOR,
            fg=MUTED_COLOR,
            font=("Arial", 9),
        )
        preview_label.pack()
        if not self.display_profile_picture(
            preview_label, picture_path.get(), self.root, max_size=(240, 240)
        ):
            picture_path.set("")

        def choose_picture():
            selected_path = filedialog.askopenfilename(
                parent=self.root,
                title="Choose Profile Picture",
                filetypes=[
                    ("Image files", "*.png *.jpg *.jpeg *.gif *.bmp"),
                    ("All files", "*.*"),
                ],
            )
            if selected_path and self.display_profile_picture(
                preview_label, selected_path, self.root, max_size=(240, 240)
            ):
                picture_path.set(selected_path)

        def save_changes():
            player_name = name_entry.get().strip()
            if not player_name:
                messagebox.showerror(
                    "Invalid Player Name",
                    "Player name cannot be empty.",
                    parent=self.root,
                )
                return

            self.profile["player_name"] = player_name
            self.profile["profile_picture"] = picture_path.get() or None
            self.save_profile()
            player_label.config(text=f"Player: {player_name}")
            self.display_profile_picture(
                picture_label,
                self.profile["profile_picture"],
                self.root,
            )
            if (
                self.avatar_button is not None
                and self.avatar_button.winfo_exists()
            ):
                avatar_image = self.create_profile_avatar()
                self.avatar_button.config(image=avatar_image)
                self.avatar_button.image = avatar_image
            self.close_edit_overlay()

        self.create_profile_button(
            edit_card, "Choose Picture", choose_picture
        ).pack(fill="x", pady=(0, 12))

        action_row = tk.Frame(edit_card, bg=PANEL_COLOR)
        action_row.pack(fill="x")
        self.create_profile_button(
            action_row, "Save Changes", save_changes, primary=True
        ).pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.create_profile_button(
            action_row, "Cancel", self.close_edit_overlay
        ).pack(side="left", fill="x", expand=True, padx=(5, 0))
        name_entry.focus_set()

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
            CANVAS_SIZE // 2 - 10,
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
        self.show_main_menu_button(CANVAS_SIZE // 2 + 95)

    def toggle_pause(self, event=None):
        if not self.game_running:
            return
        self.paused = not self.paused
        if self.paused:
            pygame.mixer.music.pause()
            self.canvas.create_text(
                CANVAS_SIZE // 2,
                CANVAS_SIZE // 2,
                text="Paused",
                fill="white",
                font=("Arial", 24),
                tags="pause_text",
            )
            self.show_main_menu_button(CANVAS_SIZE // 2 + 48)

        else:
            pygame.mixer.music.unpause()
            self.hide_main_menu_button()
            self.canvas.delete("pause_text")
            self.game_loop()

    def show_main_menu_button(self, y):
        self.hide_main_menu_button()
        self.main_menu_button = self.create_profile_button(
            self.canvas,
            "Exit to Main Menu",
            self.return_to_main_menu,
        )
        self.main_menu_button_window = self.canvas.create_window(
            CANVAS_SIZE // 2,
            y,
            window=self.main_menu_button,
        )

    def hide_main_menu_button(self):
        if self.main_menu_button_window is not None:
            self.canvas.delete(self.main_menu_button_window)
            self.main_menu_button_window = None
        if self.main_menu_button is not None:
            self.main_menu_button.destroy()
            self.main_menu_button = None

    def return_to_main_menu(self):
        self.game_running = False
        self.paused = False
        pygame.mixer.music.stop()
        self.show_start_screen()

    def load_images(self):
        names = {
            "head": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l.jpg",
            "apple": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l (3).jpg",
            "straight": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l (2).jpg",
            "corner": "Gemini_Generated_Image_dp0lxxdp0lxxdp0l (1).jpg",
            "banana": "Gemini_Generated_Image_26e16bb38506e581.png"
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
    
