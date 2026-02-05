import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import imageio


class GifOverlayApp:
    def __init__(self, root):
        self.root = root
        self.root.title("GIF Overlay Tool")

        self.bg_image = None
        self.gif_frames = []
        self.gif_durations = []
        self.current_frame = 0
        self.gif_tk_images = []

        self.overlay_x = 100
        self.overlay_y = 100
        self.overlay_width = 200
        self.overlay_height = None

        self.dragging = False
        self.resizing = False
        self.start_x = 0
        self.start_y = 0
        self.start_width = 0
        self.start_height = 0

        self.setup_ui()

    def setup_ui(self):
        self.frame_count_label = tk.Label(self.root, text="Frame: 0/0")
        self.frame_count_label.pack(pady=5)

        self.canvas = tk.Canvas(self.root, bg="gray")
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind("<Button-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)

        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10)

        tk.Button(
            btn_frame, text="Open Background Image", command=self.open_bg_image
        ).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Open GIF", command=self.open_gif).pack(
            side=tk.LEFT, padx=5
        )
        tk.Button(btn_frame, text="Save GIF", command=self.save_gif).pack(
            side=tk.LEFT, padx=5
        )

        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=5)

        tk.Button(control_frame, text="Prev Frame", command=self.prev_frame).pack(
            side=tk.LEFT, padx=5
        )
        tk.Button(control_frame, text="Next Frame", command=self.next_frame).pack(
            side=tk.LEFT, padx=5
        )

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

    def open_gif(self):
        file_path = filedialog.askopenfilename(filetypes=[("GIF files", "*.gif")])
        if file_path:
            gif = Image.open(file_path)
            self.gif_frames = []
            self.gif_durations = []

            try:
                while True:
                    duration = gif.info.get("duration", 100)
                    self.gif_durations.append(duration)
                    self.gif_frames.append(gif.copy())
                    gif.seek(gif.tell() + 1)
            except EOFError:
                pass

            if self.gif_frames:
                self.current_frame = 0
                aspect_ratio = self.gif_frames[0].width / self.gif_frames[0].height
                self.overlay_height = int(self.overlay_width / aspect_ratio)

                self.gif_tk_images = []
                for frame in self.gif_frames:
                    resized = frame.resize(
                        (self.overlay_width, self.overlay_height), Image.LANCZOS
                    )
                    self.gif_tk_images.append(ImageTk.PhotoImage(resized))

                if not self.bg_image:
                    self.canvas_width = self.gif_frames[0].width
                    self.canvas_height = self.gif_frames[0].height
                    self.canvas.config(
                        width=self.canvas_width, height=self.canvas_height
                    )

                self.frame_count_label.config(
                    text=f"Frame: {self.current_frame + 1}/{len(self.gif_frames)}"
                )
                self.redraw_canvas()

    def get_overlay_rect(self):
        if self.overlay_height is None:
            return (self.overlay_x, self.overlay_y, self.overlay_x, self.overlay_y)
        return (
            self.overlay_x,
            self.overlay_y,
            self.overlay_x + self.overlay_width,
            self.overlay_y + self.overlay_height,
        )

    def on_mouse_down(self, event):
        rect = self.get_overlay_rect()
        self.start_x = event.x
        self.start_y = event.y

        margin = 10

        if abs(event.x - rect[2]) < margin and abs(event.y - rect[3]) < margin:
            self.resizing = True
            self.start_width = self.overlay_width
            self.start_height = self.overlay_height
        else:
            self.dragging = True

    def on_mouse_drag(self, event):
        if self.dragging:
            dx = event.x - self.start_x
            dy = event.y - self.start_y
            self.overlay_x += dx
            self.overlay_y += dy
            self.start_x = event.x
            self.start_y = event.y
            self.redraw_canvas()

        elif self.resizing:
            dx = event.x - self.start_x
            aspect_ratio = (
                self.gif_frames[0].width / self.gif_frames[0].height
                if self.gif_frames
                else 1
            )

            new_width = max(10, self.start_width + dx)
            new_height = int(new_width / aspect_ratio)

            self.overlay_width = new_width
            self.overlay_height = new_height

            if self.gif_frames:
                self.gif_tk_images = []
                for frame in self.gif_frames:
                    resized = frame.resize(
                        (self.overlay_width, self.overlay_height), Image.LANCZOS
                    )
                    self.gif_tk_images.append(ImageTk.PhotoImage(resized))

            self.redraw_canvas()

    def on_mouse_up(self, event):
        self.dragging = False
        self.resizing = False

    def redraw_canvas(self):
        self.canvas.delete("all")

        if hasattr(self, "bg_tk"):
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.bg_tk)

        if (
            self.gif_tk_images
            and self.current_frame < len(self.gif_tk_images)
            and self.overlay_height is not None
        ):
            img = self.gif_tk_images[self.current_frame]
            self.canvas.create_image(
                self.overlay_x, self.overlay_y, anchor=tk.NW, image=img, tags="overlay"
            )

            self.canvas.create_rectangle(
                self.overlay_x,
                self.overlay_y,
                self.overlay_x + self.overlay_width,
                self.overlay_y + self.overlay_height,
                outline="red",
                dash=(5, 5),
                tags="overlay",
            )

            self.canvas.create_oval(
                self.overlay_x + self.overlay_width - 8,
                self.overlay_y + self.overlay_height - 8,
                self.overlay_x + self.overlay_width + 2,
                self.overlay_y + self.overlay_height + 2,
                fill="red",
                outline="red",
                tags="resize_handle",
            )

    def prev_frame(self):
        if self.gif_frames:
            self.current_frame = (self.current_frame - 1) % len(self.gif_frames)
            self.frame_count_label.config(
                text=f"Frame: {self.current_frame + 1}/{len(self.gif_frames)}"
            )
            self.redraw_canvas()

    def next_frame(self):
        if self.gif_frames:
            self.current_frame = (self.current_frame + 1) % len(self.gif_frames)
            self.frame_count_label.config(
                text=f"Frame: {self.current_frame + 1}/{len(self.gif_frames)}"
            )
            self.redraw_canvas()

    def save_gif(self):
        if not self.bg_image or not self.gif_frames:
            messagebox.showwarning(
                "Warning", "Please open both a background image and a GIF first."
            )
            return

        save_path = filedialog.asksaveasfilename(
            defaultextension=".gif", filetypes=[("GIF files", "*.gif")]
        )
        if not save_path:
            return

        try:
            output_frames = []

            aspect_ratio = self.gif_frames[0].width / self.gif_frames[0].height

            bg_rgba = self.bg_image.convert("RGBA")

            for i, frame in enumerate(self.gif_frames):
                bg_copy = bg_rgba.copy()
                frame_rgba = frame.convert("RGBA")

                resized_frame = frame_rgba.resize(
                    (self.overlay_width, self.overlay_height), Image.LANCZOS
                )

                bg_copy.paste(
                    resized_frame, (self.overlay_x, self.overlay_y), resized_frame
                )

                output_frames.append(bg_copy)

            with imageio.get_writer(
                save_path, mode="I", duration=self.gif_durations, loop=0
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
