import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, font, messagebox

from PIL import Image, ImageOps, ImageTk


PROFILE_FILE = Path(__file__).with_name("profile.json")


def load_profile(path=PROFILE_FILE):
    try:
        with Path(path).open("r", encoding="utf-8") as profile_file:
            profile = json.load(profile_file)
    except FileNotFoundError:
        return {}

    if not isinstance(profile, dict):
        raise ValueError("Profile data must be a JSON object.")
    return profile


def save_profile(profile, path=PROFILE_FILE):
    with Path(path).open("w", encoding="utf-8") as profile_file:
        json.dump(profile, profile_file, ensure_ascii=False, indent=2)


class ProfileApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Snake Game Profile")
        screen_height = self.root.winfo_screenheight()
        window_height = min(760, screen_height - 80)
        self.root.geometry(f"560x{window_height}")
        self.root.resizable(False, False)
        self.root.configure(bg="#f4f7fb")

        self.picture_path = tk.StringVar()
        self.picture_preview = None
        self._build_ui()
        self._load_form()

    def _build_ui(self):
        title_font = font.Font(family="Arial", size=23, weight="bold")
        label_font = font.Font(family="Arial", size=11, weight="bold")
        muted_font = font.Font(family="Arial", size=9)

        canvas = tk.Canvas(self.root, bg="#f4f7fb", highlightthickness=0)
        scrollbar = tk.Scrollbar(self.root, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        content = tk.Frame(canvas, bg="#f4f7fb")
        content_window = canvas.create_window((0, 0), window=content, anchor="nw")
        content.bind("<Configure>", lambda _event: canvas.configure(
            scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(
            content_window, width=event.width))

        tk.Label(content, text="PLAYER SETTINGS", font=muted_font,
                 fg="#64748b", bg="#f4f7fb").pack(pady=(20, 3))
        tk.Label(content, text="Game profile", font=title_font,
                 fg="#172554", bg="#f4f7fb").pack(pady=(0, 18))

        photo_size = min(180, max(110, self.root.winfo_screenheight() // 6))
        self.photo_size = photo_size
        self.picture_label = tk.Label(
            content, text="Add a profile photo", width=photo_size, height=photo_size,
            relief="flat", bg="#e2e8f0", fg="#64748b", font=muted_font,
            highlightbackground="white", highlightthickness=5,
        )
        self.picture_label.pack(pady=(0, 18))

        form = tk.Frame(content, bg="white", padx=28, pady=24,
                        highlightbackground="#e2e8f0", highlightthickness=1)
        form.pack(fill="x", padx=26, pady=(0, 24))

        def section_label(text):
            tk.Label(form, text=text, font=label_font, fg="#334155",
                     bg="white").pack(anchor="w")

        section_label("User name")
        self.name_input = tk.Entry(form, font=("Arial", 12), relief="solid",
                                   bd=1, highlightthickness=1,
                                   highlightbackground="#cbd5e1",
                                   highlightcolor="#2563eb")
        self.name_input.pack(fill="x", ipady=7, pady=(6, 16))

        section_label("Strengths")
        self.strengths_input = tk.Text(form, height=4, font=("Arial", 11), wrap="word",
                                       relief="solid", bd=1, padx=9, pady=8,
                                       highlightthickness=1, highlightbackground="#cbd5e1")
        self.strengths_input.pack(fill="x", pady=(6, 16))

        section_label("About you")
        self.bio_input = tk.Text(form, height=4, font=("Arial", 11), wrap="word",
                                 relief="solid", bd=1, padx=9, pady=8,
                                 highlightthickness=1, highlightbackground="#cbd5e1")
        self.bio_input.pack(fill="x", pady=(6, 16))

        section_label("Profile picture")
        picture_row = tk.Frame(form, bg="white")
        picture_row.pack(fill="x", pady=(6, 10))

        self.picture_entry = tk.Entry(
            picture_row,
            textvariable=self.picture_path,
            font=("Arial", 10), relief="solid", bd=1,
            highlightthickness=1, highlightbackground="#cbd5e1",
        )
        self.picture_entry.pack(side="left", fill="x", expand=True)
        tk.Button(
            picture_row,
            text="Browse",
            command=self._browse_picture,
            font=("Arial", 9, "bold"), bg="#eef2ff", fg="#1e3a8a",
            relief="flat", padx=12, pady=7,
        ).pack(side="left", padx=(8, 0))

        tk.Button(
            form,
            text="Save Profile",
            command=self._save_form,
            font=("Arial", 11, "bold"),
            bg="#2563eb",
            fg="white",
            activebackground="#1d4ed8", activeforeground="white",
            relief="flat", cursor="hand2", padx=24, pady=10,
        ).pack(pady=(2, 10))

        self.status_label = tk.Label(form, text="", fg="#15803d", bg="white",
                                     font=muted_font)
        self.status_label.pack()

    def _load_form(self):
        try:
            profile = load_profile()
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror("Could not load profile", str(error))
            return

        self.name_input.insert(0, profile.get("username", ""))
        self.strengths_input.insert("1.0", profile.get("strengths", ""))
        self.bio_input.insert("1.0", profile.get("bio", ""))
        picture = profile.get("picture", "")
        if picture:
            self.picture_path.set(picture)
            self._show_picture(picture)

    def _browse_picture(self):
        filename = filedialog.askopenfilename(
            title="Choose a profile picture",
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.bmp *.gif"),
                ("All files", "*.*"),
            ],
        )
        if filename:
            self.picture_path.set(filename)
            self._show_picture(filename)

    def _show_picture(self, filename):
        try:
            with Image.open(filename) as source:
                preview = ImageOps.fit(source.convert("RGBA"),
                                       (self.photo_size, self.photo_size))
        except (OSError, ValueError) as error:
            self.picture_preview = None
            self.picture_label.configure(image="", text="Could not load picture")
            messagebox.showerror("Could not load picture", str(error))
            return

        self.picture_preview = ImageTk.PhotoImage(preview)
        self.picture_label.configure(image=self.picture_preview, text="")

    def _save_form(self):
        username = self.name_input.get().strip()
        if not username:
            messagebox.showwarning("Missing user name", "Please enter a user name.")
            self.name_input.focus_set()
            return

        profile = {
            "username": username,
            "strengths": self.strengths_input.get("1.0", "end-1c").strip(),
            "bio": self.bio_input.get("1.0", "end-1c").strip(),
            "picture": self.picture_path.get().strip(),
        }
        try:
            save_profile(profile)
        except OSError as error:
            messagebox.showerror("Could not save profile", str(error))
            return

        self.status_label.configure(text=f"Saved to {PROFILE_FILE.name}")


def main():
    root = tk.Tk()
    ProfileApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
