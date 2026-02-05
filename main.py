import tkinter as tk
from tkinter import filedialog, messagebox, Listbox, SINGLE
from PIL import Image, ImageTk
import imageio
import os


class GifOverlayApp:
    def __init__(self, root):
        self.root = root
        self.root.title("GIF Overlay Tool")

        self.bg_original = None
        self.bg_display = None
        self.bg_display_w = 0
        self.bg_display_h = 0
        self.scale_to_original = 1.0

        self.loaded_gifs = []
        self.current_gif_index = -1
        self.current_frame = 0

        self.dragging = False
        self.resizing = False
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.drag_gif_x = 0
        self.drag_gif_y = 0
        self.resize_start_w = 0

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

    def scale_display_to_original(self, display_coord):
        return int(display_coord / self.scale_to_original)

    def scale_original_to_display(self, original_coord):
        return int(original_coord * self.scale_to_original)

    def open_bg_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp *.gif")]
        )
        if file_path:
            self.bg_original = Image.open(file_path)

            max_w, max_h = 800, 600
            img_w, img_h = self.bg_original.width, self.bg_original.height

            scale_w = max_w / img_w if img_w > max_w else 1.0
            scale_h = max_h / img_h if img_h > max_h else 1.0
            self.scale_to_original = min(scale_w, scale_h)

            self.bg_display_w = int(img_w * self.scale_to_original)
            self.bg_display_h = int(img_h * self.scale_to_original)

            resized = self.bg_original.resize(
                (self.bg_display_w, self.bg_display_h), Image.LANCZOS
            )
            self.bg_display = ImageTk.PhotoImage(resized)

            self.canvas.config(width=self.bg_display_w, height=self.bg_display_h)

            for gif in self.loaded_gifs:
                gif["x"] = self.scale_original_to_display(gif.get("orig_x", gif["x"]))
                gif["y"] = self.scale_original_to_display(gif.get("orig_y", gif["y"]))
                gif["width"] = self.scale_original_to_display(
                    gif.get("orig_width", gif["width"])
                )
                gif["height"] = int(
                    gif["width"] * (gif["frames"][0].height / gif["frames"][0].width)
                )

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

            if self.bg_original:
                initial_w = self.scale_original_to_display(200)
            else:
                initial_w = 200

            aspect_ratio = frames[0].width / frames[0].height

            gif_data = {
                "name": gif_name,
                "frames": frames,
                "durations": durations,
                "x": 50 + len(self.loaded_gifs) * 30,
                "y": 50 + len(self.loaded_gifs) * 30,
                "width": initial_w,
                "height": int(initial_w / aspect_ratio),
            }

            self.loaded_gifs.append(gif_data)
            self.gif_listbox.insert(tk.END, gif_name)

        if self.current_gif_index == -1 and self.loaded_gifs:
            self.gif_listbox.selection_set(0)
            self.current_gif_index = 0
            self.current_frame = 0

        if not self.bg_original and self.loaded_gifs:
            first_gif = self.loaded_gifs[0]
            first_frame = first_gif["frames"][0]
            self.canvas.config(
                width=min(first_frame.width, 800), height=min(first_frame.height, 600)
            )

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

    def on_mouse_down(self, event):
        gif = self.get_current_gif()
        if gif is None:
            return

        self.drag_start_x = event.x
        self.drag_start_y = event.y
        self.drag_gif_x = gif["x"]
        self.drag_gif_y = gif["y"]
        self.resize_start_w = gif["width"]

        margin = 10
        x2 = gif["x"] + gif["width"]
        y2 = gif["y"] + gif["height"]

        if abs(event.x - x2) < margin and abs(event.y - y2) < margin:
            self.resizing = True
        else:
            self.dragging = True

    def on_mouse_drag(self, event):
        gif = self.get_current_gif()
        if gif is None:
            return

        if self.dragging:
            dx = event.x - self.drag_start_x
            dy = event.y - self.drag_start_y
            gif["x"] = self.drag_gif_x + dx
            gif["y"] = self.drag_gif_y + dy
            self.redraw_canvas()

        elif self.resizing:
            dx = event.x - self.drag_start_x
            aspect_ratio = gif["frames"][0].width / gif["frames"][0].height
            new_width = max(10, self.resize_start_w + dx)
            new_height = int(new_width / aspect_ratio)
            gif["width"] = new_width
            gif["height"] = new_height
            self.redraw_canvas()

    def on_mouse_up(self, event):
        self.dragging = False
        self.resizing = False

    def redraw_canvas(self):
        self.canvas.delete("all")

        if self.bg_display:
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.bg_display)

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
                    gif_data["x"], gif_data["y"], anchor=tk.NW, image=tk_img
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

                handle_size = 8
                self.canvas.create_oval(
                    gif_data["x"] + gif_data["width"] - handle_size,
                    gif_data["y"] + gif_data["height"] - handle_size,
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
        if not self.bg_original or not self.loaded_gifs:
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
            bg_rgba = self.bg_original.convert("RGBA")

            for frame_idx in range(max_frames):
                bg_copy = bg_rgba.copy()

                for gif_data in self.loaded_gifs:
                    frames = gif_data["frames"]
                    frame = frames[frame_idx % len(frames)]
                    frame_rgba = frame.convert("RGBA")

                    orig_x = self.scale_display_to_original(gif_data["x"])
                    orig_y = self.scale_display_to_original(gif_data["y"])
                    orig_w = self.scale_display_to_original(gif_data["width"])
                    orig_h = self.scale_display_to_original(gif_data["height"])

                    resized_frame = frame_rgba.resize((orig_w, orig_h), Image.LANCZOS)
                    bg_copy.paste(resized_frame, (orig_x, orig_y), resized_frame)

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
    root = tk.Tk()
    root.geometry("800x600")
    app = GifOverlayApp(root)
    root.mainloop()
