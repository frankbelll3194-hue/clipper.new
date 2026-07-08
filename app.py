import customtkinter as ctk
from tkinter import filedialog
from PIL import Image, ImageTk, ImageDraw, ImageFont
import os
import time
import subprocess
import traceback
from clipper import run_clipper
import threading
import json
import psutil

selected_video = ""
selected_logo = ""
preview_logo_x = 160
preview_logo_y = 20
dragging_logo = False
PERFORMANCE_FILE = "performance_history.json"


def add_log(message):
    def update_ui():
        log_box.insert("end", f"{message}\n")
        log_box.see("end")
    app.after(0, update_ui)


def choose_video():
    global selected_video
    file_path = filedialog.askopenfilename(filetypes=[("Video Files", "*.mp4 *.mov *.mkv")])
    if file_path:
        selected_video = file_path
        video_label.configure(text=os.path.basename(file_path))


def choose_logo():
    global selected_logo
    file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg")])
    if file_path:
        selected_logo = file_path
        logo_label.configure(text=os.path.basename(file_path))
        update_logo_preview()


def update_logo_preview(*args):
    preview = Image.new("RGB", (220, 390), (0, 0, 0))
    draw = ImageDraw.Draw(preview)
    draw.rectangle((0, 90, 220, 310), fill=(40, 40, 40))

    # Logo preview
    if selected_logo and os.path.exists(selected_logo):
        try:
            logo = Image.open(selected_logo).convert("RGBA")
            logo_size = int(logo_size_slider.get())
            preview_scale = 220 / 720
            preview_logo_size = int(logo_size * preview_scale)
            logo = logo.resize((preview_logo_size, preview_logo_size))
            preview.paste(logo, (int(preview_logo_x), int(preview_logo_y)), logo)
        except:
            pass

    # === ON-SCREEN TEXT PREVIEW (Top) ===
    try:
        onscreen_size = int(on_screen_size_slider.get() * (220 / 720))
    except:
        onscreen_size = 22

    try:
        onscreen_font = ImageFont.truetype("assets/fonts/Montserrat-ExtraBold.ttf", onscreen_size)
    except:
        onscreen_font = ImageFont.load_default()

    onscreen_text = "Viral Moment"
    bbox = draw.textbbox((0, 0), onscreen_text, font=onscreen_font)
    on_w = bbox[2] - bbox[0]
    on_x = (220 - on_w) / 2
    draw.text((on_x, 100), onscreen_text, font=onscreen_font, fill=(255, 255, 255))

    # === SUBTITLE PREVIEW (Dynamic Height) ===
    sub_text = "Amazing Moment 🔥"
    try:
        font_size = int(subtitle_font_size_slider.get() * (220 / 720))
    except:
        font_size = 18

    try:
        preview_font = ImageFont.truetype("assets/fonts/Montserrat-ExtraBold.ttf", font_size)
    except:
        preview_font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), sub_text, font=preview_font)
    text_w = bbox[2] - bbox[0]
    sub_x = (220 - text_w) / 2

    # Dynamic subtitle Y position from slider
    try:
        preview_sub_y = int(subtitle_y_slider.get() * (390 / 1080))
    except:
        preview_sub_y = 330

    if subtitle_bg.get():
        draw.rounded_rectangle((sub_x - 10, preview_sub_y - 5, sub_x + text_w + 10, preview_sub_y + 25), radius=6, fill=(0, 0, 0, 180))

    text_color = (255, 255, 255)
    style = subtitle_style.get()
    if style == "MrBeast":
        text_color = (255, 255, 0)
    elif style == "TikTok":
        text_color = (0, 255, 180)
    elif style == "Podcast":
        text_color = (255, 220, 0)

    draw.text((sub_x, preview_sub_y), sub_text, font=preview_font, fill=text_color)

    preview_tk = ImageTk.PhotoImage(preview)
    preview_label.configure(image=preview_tk)
    preview_label.image = preview_tk


def start_drag(event):
    global dragging_logo
    dragging_logo = True


def drag_logo(event):
    global preview_logo_x, preview_logo_y
    if not dragging_logo:
        return
    preview_logo_x = event.x
    preview_logo_y = event.y
    update_logo_preview()


def stop_drag(event):
    global dragging_logo
    dragging_logo = False


def open_clips_folder():
    folder = os.path.join(os.getcwd(), "clips")
    if os.path.exists(folder):
        try:
            if os.name == 'nt':
                os.startfile(folder)
            else:
                subprocess.run(["xdg-open", folder])
        except Exception as e:
            add_log(f"Could not open clips folder: {e}")


def generate_clips():
    if not selected_video:
        status_label.configure(text="Please select video")
        return

    try:
        start_time = float(start_entry.get() or 0)
        end_time = float(end_entry.get()) if end_entry.get() else None
        clip_count = int(clips_entry.get() or 5)
    except:
        status_label.configure(text="Invalid inputs")
        return

    progress.set(0.05)
    status_label.configure(text="Processing video...")
    generate_btn.configure(state="disabled")

    def task():
        try:
            run_clipper(
                selected_video,
                start_time=start_time,
                end_time=end_time,
                num_clips=clip_count,
                subtitle_style=subtitle_style.get(),
                subtitle_bg=subtitle_bg.get(),
                subtitle_font_size=int(subtitle_font_size_slider.get()),
                logo_path=selected_logo if selected_logo else None,
                logo_size=int(logo_size_slider.get()),
                logo_position_x=preview_logo_x,
                logo_position_y=preview_logo_y,
                quality=quality_var.get(),
                on_screen_text_style=on_screen_style.get(),
                on_screen_text_size=int(on_screen_size_slider.get()),
                subtitle_y_offset=int(subtitle_y_slider.get()),
            )
            app.after(0, lambda: status_label.configure(text="Done! Clips saved in clips/"))
            add_log("✅ Clips generated successfully!")
        except Exception as e:
            app.after(0, lambda: status_label.configure(text=f"Error"))
            add_log(f"ERROR: {str(e)}")
            traceback.print_exc()
        finally:
            app.after(0, lambda: generate_btn.configure(state="normal"))

    threading.Thread(target=task, daemon=True).start()


# ---------------- GUI ----------------
ctk.set_appearance_mode("dark")
app = ctk.CTk()
app.title("AI Viral Clipper - Professional")
app.geometry("1200x900")

main_frame = ctk.CTkFrame(app)
main_frame.pack(fill="both", expand=True, padx=15, pady=15)

left_panel = ctk.CTkScrollableFrame(main_frame, width=380)
left_panel.pack(side="left", fill="y", padx=(0, 10))

# Video Selection
video_frame = ctk.CTkFrame(left_panel)
video_frame.pack(fill="x", pady=8)
ctk.CTkLabel(video_frame, text="📹 Input Video", font=("Arial", 15, "bold")).pack()
video_label = ctk.CTkLabel(video_frame, text="No video selected")
video_label.pack()
ctk.CTkButton(video_frame, text="Choose Video", command=choose_video).pack(pady=5)

# Time Range
time_frame = ctk.CTkFrame(left_panel)
time_frame.pack(fill="x", pady=8)
ctk.CTkLabel(time_frame, text="⏱ Time Range", font=("Arial", 14, "bold")).pack()
start_entry = ctk.CTkEntry(time_frame, placeholder_text="Start time (optional)")
start_entry.pack(fill="x", pady=2)
end_entry = ctk.CTkEntry(time_frame, placeholder_text="End time (optional)")
end_entry.pack(fill="x", pady=2)
clips_entry = ctk.CTkEntry(time_frame, placeholder_text="Number of clips")
clips_entry.insert(0, "5")
clips_entry.pack(fill="x", pady=2)

# Video Mode (Vertical / Square Focus)
mode_frame = ctk.CTkFrame(left_panel)
mode_frame.pack(fill="x", pady=8)
ctk.CTkLabel(mode_frame, text="📐 Video Mode", font=("Arial", 14, "bold")).pack()
video_mode = ctk.CTkOptionMenu(mode_frame, values=["Vertical", "Square Focus"])
video_mode.set("Vertical")
video_mode.pack(fill="x", pady=3)

# Subtitle Controls
sub_frame = ctk.CTkFrame(left_panel)
sub_frame.pack(fill="x", pady=8)
ctk.CTkLabel(sub_frame, text="🎨 Subtitle Style", font=("Arial", 14, "bold")).pack()
subtitle_style = ctk.CTkOptionMenu(sub_frame, values=["TikTok", "MrBeast", "Podcast", "Neon", "Minimal", "Bold Outline", "Gradient"])
subtitle_style.set("TikTok")
subtitle_style.pack(fill="x", pady=2)
subtitle_bg = ctk.CTkCheckBox(sub_frame, text="Background Box", command=update_logo_preview)
subtitle_bg.select()
subtitle_bg.pack(pady=2)

subtitle_font_size_slider = ctk.CTkSlider(sub_frame, from_=30, to=90)
subtitle_font_size_slider.set(58)
subtitle_font_size_slider.pack(fill="x", pady=3)
ctk.CTkLabel(sub_frame, text="Subtitle Font Size").pack()

# NEW: Subtitle Height Position
subtitle_y_slider = ctk.CTkSlider(sub_frame, from_=700, to=950, command=update_logo_preview)
subtitle_y_slider.set(880)
subtitle_y_slider.pack(fill="x", pady=3)
ctk.CTkLabel(sub_frame, text="Subtitle Height Position (Y)").pack()

# On-Screen Text (NEW)
onscreen_frame = ctk.CTkFrame(left_panel)
onscreen_frame.pack(fill="x", pady=8)
ctk.CTkLabel(onscreen_frame, text="📝 On-Screen Text", font=("Arial", 14, "bold")).pack()
on_screen_style = ctk.CTkOptionMenu(onscreen_frame, values=["Bold", "Neon Glow", "Outline", "Shadow", "Minimal Clean"])
on_screen_style.set("Bold")
on_screen_style.pack(fill="x", pady=2)

on_screen_size_slider = ctk.CTkSlider(onscreen_frame, from_=40, to=120, command=update_logo_preview)
on_screen_size_slider.set(72)
on_screen_size_slider.pack(fill="x", pady=3)
ctk.CTkLabel(onscreen_frame, text="On-Screen Text Size").pack()

# Logo Controls
logo_frame = ctk.CTkFrame(left_panel)
logo_frame.pack(fill="x", pady=8)
ctk.CTkLabel(logo_frame, text="🖼️ Logo / Watermark", font=("Arial", 14, "bold")).pack()
logo_label = ctk.CTkLabel(logo_frame, text="No logo selected")
logo_label.pack()
ctk.CTkButton(logo_frame, text="Choose Logo", command=choose_logo).pack(pady=3)

logo_size_slider = ctk.CTkSlider(logo_frame, from_=40, to=300)
logo_size_slider.set(120)
logo_size_slider.pack(fill="x", pady=3)
ctk.CTkLabel(logo_frame, text="Logo Size").pack()

# Quality
quality_frame = ctk.CTkFrame(left_panel)
quality_frame.pack(fill="x", pady=8)
ctk.CTkLabel(quality_frame, text="⚡ Quality Mode", font=("Arial", 14, "bold")).pack()
quality_var = ctk.CTkOptionMenu(quality_frame, values=["Fast", "Balanced", "High Quality"])
quality_var.set("Fast")
quality_var.pack(fill="x")

# Generate Button
generate_btn = ctk.CTkButton(left_panel, text="🚀 GENERATE CLIPS", command=generate_clips, height=50, font=("Arial", 16, "bold"))
generate_btn.pack(fill="x", pady=15)

# Right Panel
right_panel = ctk.CTkFrame(main_frame)
right_panel.pack(side="right", fill="both", expand=True)

# Preview
preview_frame = ctk.CTkFrame(right_panel)
preview_frame.pack(fill="x", pady=10)
ctk.CTkLabel(preview_frame, text="👁️ Live Preview", font=("Arial", 15, "bold")).pack()

preview_label = ctk.CTkLabel(preview_frame, text="", width=220, height=390)
preview_label.pack(pady=10)
preview_label.bind("<Button-1>", start_drag)
preview_label.bind("<B1-Motion>", drag_logo)
preview_label.bind("<ButtonRelease-1>", stop_drag)

# Status
status_label = ctk.CTkLabel(right_panel, text="Ready", font=("Arial", 14))
status_label.pack(pady=5)

progress = ctk.DoubleVar()
ctk.CTkProgressBar(right_panel, variable=progress, width=500).pack(pady=5)
progress_label = ctk.CTkLabel(right_panel, text="0%")
progress_label.pack()

# Log
log_box = ctk.CTkTextbox(right_panel, height=200)
log_box.pack(fill="both", expand=True, padx=10, pady=8)

ctk.CTkButton(right_panel, text="📁 Open Clips Folder", command=open_clips_folder).pack(pady=5)

app.after(400, update_logo_preview)
app.mainloop()