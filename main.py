import tkinter as tk
from tkinter import filedialog, messagebox, Listbox, SINGLE
from PIL import Image, ImageTk
import imageio
import os


class GifOverlayApp:
    def __init__(self, root):
        self.root = root
        self.root.title("GIF Overlay Tool")

        self.bg_image = None
        self.loaded_gifs = []
        self.current_gif_index = -1
        self.current_frame = 0

        self.dragging = False
        self.resizing = False
        self.start_x = 0
        self.start_y = 0
        self.start_width = 0
        self.start_height = 0

        self.setup_ui()

    def setup_ui(self):
        top_frame = tk.Frame(self.root)
        top_frame.pack(fill=tk.X, padx=5, pady=5)

        tk.Label(top_frame, text="Loaded GIFs:").pack(side=tk.LEFT)
        self.gif_listbox = Listbox(top_frame, selectmode=SINGLE, width=30, height=6)
        self.gif_listbox.pack(side=tk.LEFT, padx=5)
        self.gif_listbox.bind("<<ListboxSelect>>", self.on_gif_select)

        btn_frame = tk.Frame(top_frame)
        btn_frame.pack(side=tk.LEFT, padx=5)

        tk.Button(btn_frame, text="+", width=3, command=self.open_gifs).pack(pady=2)
        tk.Button(btn_frame, text="-", width=3, command=self.remove_gif).pack(pady=2)

        self.frame_info_label = tk.Label(self.root, text="No GIF loaded")
        self.frame_info_label.pack(pady=2)

        self.canvas = tk.Canvas(self.root, bg="gray")
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind("<Button-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)

        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=10)

        tk.Button(control_frame, text="Open BG Image", command=self.open_bg_image).pack(
            side=tk.LEFT, padx=5
        )
        tk.Button(control_frame, text="Save GIF", command=self.save_gif).pack(
            side=tk.LEFT, padx=5
        )

        nav_frame = tk.Frame(self.root)
        nav_frame.pack(pady=5)

        tk.Button(nav_frame, text="|<", command=self.first_frame).pack(
            side=tk.LEFT, padx=2
        )
        tk.Button(nav_frame, text="<", command=self.prev_frame).pack(
            side=tk.LEFT, padx=2
        )
        tk.Button(nav_frame, text=">", command=self.next_frame).pack(
            side=tk.LEFT, padx=2
        )
        tk.Button(nav_frame, text=">|", command=self.last_frame).pack(
            side=tk.LEFT, padx=2
        )

        self.gif_listbox.bind("<Delete>", lambda e: self.remove_gif())

    def open_bg_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp *.gif")]
        )
        if file_path:
            self.bg_image = Image.open(file_path)
            self.canvas_width = self.bg_image.width
            self.canvas_height = self.bg_image.height
            self.canvas.config(width=self.canvas_width, height=self.canvas_height)
            self.bg_tk = ImageTk.PhotoImage(self.bg_image)
            self.redraw_canvas()

    def open_gifs(self):
        file_paths = filedialog.askopenfilenames(filetypes=[("GIF files", "*.gif")])
        for file_path in file_paths:
            gif = Image.open(file_path)
            frames = []
            durations = []

            try:
                while True:
                    duration = gif.info.get("duration", 100)
                    durations.append(duration)
                    frames.append(gif.copy())
                    gif.seek(gif.tell() + 1)
            except EOFError:
                pass

            gif_name = os.path.basename(file_path)

            aspect_ratio = frames[0].width / frames[0].height

            gif_data = {
                "name": gif_name,
                "frames": frames,
                "durations": durations,
                "x": 100 + len(self.loaded_gifs) * 20,
                "y": 100 + len(self.loaded_gifs) * 20,
                "width": 200,
                "height": int(200 / aspect_ratio),
            }

            self.loaded_gifs.append(gif_data)
            self.gif_listbox.insert(tk.END, gif_name)

        if self.current_gif_index == -1 and self.loaded_gifs:
            self.gif_listbox.selection_set(0)
            self.current_gif_index = 0
            self.current_frame = 0

        if not self.bg_image and self.loaded_gifs:
            first_gif = self.loaded_gifs[0]
            self.canvas_width = first_gif["frames"][0].width
            self.canvas_height = first_gif["frames"][0].height
            self.canvas.config(width=self.canvas_width, height=self.canvas_height)

        self.update_frame_info()
        self.redraw_canvas()

    def on_gif_select(self, event):
        selection = self.gif_listbox.curselection()
        if selection:
            self.current_gif_index = selection[0]
            self.current_frame = 0
            self.update_frame_info()
            self.redraw_canvas()

    def remove_gif(self):
        selection = self.gif_listbox.curselection()
        if selection:
            idx = selection[0]
            self.gif_listbox.delete(idx)
            self.loaded_gifs.pop(idx)

            if self.loaded_gifs:
                if idx >= len(self.loaded_gifs):
                    idx = len(self.loaded_gifs) - 1
                self.gif_listbox.selection_set(idx)
                self.current_gif_index = idx
            else:
                self.current_gif_index = -1

            self.update_frame_info()
            self.redraw_canvas()

    def get_current_gif(self):
        if 0 <= self.current_gif_index < len(self.loaded_gifs):
            return self.loaded_gifs[self.current_gif_index]
        return None

    def get_overlay_rect(self):
        gif = self.get_current_gif()
        if gif is None:
            return (0, 0, 0, 0)
        return (
            gif["x"],
            gif["y"],
            gif["x"] + gif["width"],
            gif["y"] + gif["height"],
        )

    def on_mouse_down(self, event):
        rect = self.get_overlay_rect()
        self.start_x = event.x
        self.start_y = event.y

        gif = self.get_current_gif()
        if gif is None:
            return

        margin = 10

        if abs(event.x - rect[2]) < margin and abs(event.y - rect[3]) < margin:
            self.resizing = True
            self.start_width = gif["width"]
            self.start_height = gif["height"]
        else:
            self.dragging = True

    def on_mouse_drag(self, event):
        gif = self.get_current_gif()
        if gif is None:
            return

        if self.dragging:
            dx = event.x - self.start_x
            dy = event.y - self.start_y
            gif["x"] += dx
            gif["y"] += dy
            self.start_x = event.x
            self.start_y = event.y
            self.redraw_canvas()

        elif self.resizing:
            dx = event.x - self.start_x
            aspect_ratio = gif["frames"][0].width / gif["frames"][0].height

            new_width = max(10, self.start_width + dx)
            new_height = int(new_width / aspect_ratio)

            gif["width"] = new_width
            gif["height"] = new_height
            self.start_width = new_width

            self.redraw_canvas()

    def on_mouse_up(self, event):
        self.dragging = False
        self.resizing = False

    def redraw_canvas(self):
        self.canvas.delete("all")

        if hasattr(self, "bg_tk"):
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.bg_tk)

        for i, gif_data in enumerate(self.loaded_gifs):
            if gif_data["frames"]:
                is_selected = i == self.current_gif_index
                frame = gif_data["frames"][self.current_frame % len(gif_data["frames"])]
                resized = frame.resize(
                    (gif_data["width"], gif_data["height"]), Image.LANCZOS
                )
                tk_img = ImageTk.PhotoImage(resized)

                if not hasattr(self, "gif_images"):
                    self.gif_images = []
                while len(self.gif_images) <= i:
                    self.gif_images.append(None)
                self.gif_images[i] = tk_img

                self.canvas.create_image(
                    gif_data["x"],
                    gif_data["y"],
                    anchor=tk.NW,
                    image=tk_img,
                )

                if is_selected:
                    color = "red"
                    dash = (5, 5)
                else:
                    color = "blue"
                    dash = ()

                self.canvas.create_rectangle(
                    gif_data["x"],
                    gif_data["y"],
                    gif_data["x"] + gif_data["width"],
                    gif_data["y"] + gif_data["height"],
                    outline=color,
                    dash=dash,
                )

                self.canvas.create_oval(
                    gif_data["x"] + gif_data["width"] - 8,
                    gif_data["y"] + gif_data["height"] - 8,
                    gif_data["x"] + gif_data["width"] + 2,
                    gif_data["y"] + gif_data["height"] + 2,
                    fill=color,
                    outline=color,
                )

        if not hasattr(self, "gif_images"):
            self.gif_images = []

    def update_frame_info(self):
        gif = self.get_current_gif()
        if gif:
            total_frames = len(gif["frames"])
            self.frame_info_label.config(
                text=f"GIF: {gif['name']} | Frame: {self.current_frame + 1}/{total_frames}"
            )
        else:
            self.frame_info_label.config(text="No GIF loaded")

    def first_frame(self):
        if self.loaded_gifs:
            self.current_frame = 0
            self.update_frame_info()
            self.redraw_canvas()

    def prev_frame(self):
        if self.loaded_gifs:
            gif = self.get_current_gif()
            if gif:
                self.current_frame = (self.current_frame - 1) % len(gif["frames"])
                self.update_frame_info()
                self.redraw_canvas()

    def next_frame(self):
        if self.loaded_gifs:
            gif = self.get_current_gif()
            if gif:
                self.current_frame = (self.current_frame + 1) % len(gif["frames"])
                self.update_frame_info()
                self.redraw_canvas()

    def last_frame(self):
        if self.loaded_gifs:
            gif = self.get_current_gif()
            if gif:
                self.current_frame = len(gif["frames"]) - 1
                self.update_frame_info()
                self.redraw_canvas()

    def save_gif(self):
        if not self.bg_image or not self.loaded_gifs:
            messagebox.showwarning(
                "Warning", "Please open a background image and at least one GIF first."
            )
            return

        save_path = filedialog.asksaveasfilename(
            defaultextension=".gif", filetypes=[("GIF files", "*.gif")]
        )
        if not save_path:
            return

        try:
            max_frames = max(len(g["frames"]) for g in self.loaded_gifs)

            output_frames = []

            bg_rgba = self.bg_image.convert("RGBA")

            for frame_idx in range(max_frames):
                bg_copy = bg_rgba.copy()

                for gif_data in self.loaded_gifs:
                    frames = gif_data["frames"]
                    frame = frames[frame_idx % len(frames)]
                    frame_rgba = frame.convert("RGBA")

                    resized_frame = frame_rgba.resize(
                        (gif_data["width"], gif_data["height"]), Image.LANCZOS
                    )

                    bg_copy.paste(
                        resized_frame,
                        (gif_data["x"], gif_data["y"]),
                        resized_frame,
                    )

                output_frames.append(bg_copy)

            avg_duration = sum(
                sum(g["durations"]) / len(g["durations"]) for g in self.loaded_gifs
            ) / len(self.loaded_gifs)

            with imageio.get_writer(
                save_path, mode="I", duration=avg_duration, loop=0
            ) as writer:
                for frame in output_frames:
                    writer.append_data(frame)

            messagebox.showinfo("Success", f"GIF saved to {save_path}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save GIF: {str(e)}")


if __name__ == "__main__":
    import os

    root = tk.Tk()
    root.geometry("800x600")
    app = GifOverlayApp(root)
    root.mainloop()
