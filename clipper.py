import os
os.environ["VOSK_LOG_LEVEL"] = "-1"

from PIL import Image, ImageDraw, ImageFont
import numpy as np
from moviepy.editor import (
    VideoFileClip, CompositeVideoClip, ImageClip
)
from proglog import ProgressBarLogger
from faster_whisper import WhisperModel
import torch

# ---------------- SILENT LOGGER ----------------
class SilentLogger(ProgressBarLogger):
    def callback(self, **changes):
        pass

silent_logger = SilentLogger()

def should_highlight(word):
    word = word.lower().strip()
    highlight_words = ["crazy", "insane", "destroyed", "million", "secret", "viral",
                       "money", "bro", "wait", "what", "dangerous", "warning",
                       "shocking", "truth", "exposed", "fire", "killed", "best", "worst", "wow"]
    if word in highlight_words or len(word) >= 8:
        return True
    return False

def generate_smart_title(words):
    if not words:
        return "Viral Moment 🔥"
    text = " ".join([w["word"] for w in words[:15]]).lower()
    impact_phrases = ["you won't believe", "this is crazy", "wait what", "mind blowing",
                      "secret revealed", "shocking truth", "million dollar", "insane"]
    for phrase in impact_phrases:
        if phrase in text:
            return phrase.title() + " 🔥"
    words_list = [w["word"] for w in words if len(w["word"]) > 3][:6]
    if words_list:
        return " ".join(words_list[:5]).title() + " 🔥"
    return "Must Watch Clip 🔥"

def create_subtitle_clips(words_data, subtitle_y_offset=880):
    subtitle_clips = []
    if not words_data:
        return subtitle_clips
    chunk_size = 3
    grouped = [words_data[i:i+chunk_size] for i in range(0, len(words_data), chunk_size)]

    for group in grouped:
        group_words = [w["word"] for w in group]
        start_time = group[0]["start"]
        end_time = group[-1]["end"]
        duration = min(end_time - start_time, 3.5)
        if duration <= 0: continue

        img = Image.new("RGBA", (720, 260), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        font_size = SUBTITLE_FONT_SIZE
        try:
            font = ImageFont.truetype("assets/fonts/Montserrat-ExtraBold.ttf", font_size)
        except:
            font = ImageFont.load_default()

        max_chars = 18
        lines, current = [], ""
        for word in group_words:
            test = (current + " " + word).strip()
            if len(test) <= max_chars:
                current = test
            else:
                if current: lines.append(current)
                current = word
        if current: lines.append(current)

        line_y = 80
        for line in lines:
            line_words = line.split()
            word_sizes, total_width = [], 0
            for word in line_words:
                bbox = draw.textbbox((0, 0), word, font=font)
                w = bbox[2] - bbox[0]
                word_sizes.append(w)
                total_width += w + 20
            total_width -= 20
            line_x = (720 - total_width) / 2

            if SUBTITLE_BACKGROUND:
                draw.rounded_rectangle((line_x - 30, line_y - 4, line_x + total_width + 30, line_y + 70),
                                       radius=24, fill=(0, 0, 0, 180))

            for idx, word in enumerate(line_words):
                for dx in range(-4, 5):
                    for dy in range(-4, 5):
                        draw.text((line_x + dx, line_y + dy), word, font=font, fill=(10, 10, 10))
                color = (255, 255, 255)
                if should_highlight(word):
                    if SUBTITLE_STYLE == "MrBeast": color = (255, 255, 0)
                    elif SUBTITLE_STYLE == "TikTok": color = (0, 255, 180)
                    else: color = (255, 220, 0)
                draw.text((line_x, line_y + 2), word, font=font, fill=color)
                line_x += word_sizes[idx] + 20
            line_y += 95

        np_img = np.array(img)
        txt_clip = ImageClip(np_img).set_start(start_time).set_duration(duration).set_position(("center", subtitle_y_offset))
        subtitle_clips.append(txt_clip)
    return subtitle_clips

def create_on_screen_title(text, style="Bold", size=72):
    img = Image.new("RGBA", (720, 120), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("assets/fonts/Montserrat-ExtraBold.ttf", size)
    except:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    x = (720 - text_width) / 2

    if style == "Neon Glow":
        for offset in range(6, 0, -1):
            draw.text((x, 30), text, font=font, fill=(0, 255, 200))
        draw.text((x, 30), text, font=font, fill=(255, 255, 255))
    elif style == "Outline":
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                draw.text((x + dx, 30 + dy), text, font=font, fill=(0, 0, 0))
        draw.text((x, 30), text, font=font, fill=(255, 255, 0))
    else:
        draw.text((x, 30), text, font=font, fill=(255, 255, 255))

    np_img = np.array(img)
    return ImageClip(np_img).set_duration(3.5).set_position(("center", 80))

whisper_device = "cuda" if torch.cuda.is_available() else "cpu"
whisper_compute_type = "float16" if whisper_device == "cuda" else "int8"
whisper_model = WhisperModel("tiny", device=whisper_device, compute_type=whisper_compute_type)

OUTPUT_DIR = "clips"
TEMP_DIR = "temp"
os.makedirs(TEMP_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

SUBTITLE_STYLE = "TikTok"
SUBTITLE_BACKGROUND = True
SUBTITLE_FONT_SIZE = 58
SUBTITLE_Y_OFFSET = 880
ON_SCREEN_TEXT_STYLE = "Bold"
ON_SCREEN_TEXT_SIZE = 72

def run_clipper(
    video_path,
    start_time=0,
    end_time=None,
    num_clips=5,
    subtitle_style="TikTok",
    subtitle_bg=True,
    subtitle_font_size=58,
    logo_path=None,
    logo_size=120,
    logo_position_x=570,
    logo_position_y=80,
    quality="Fast",
    custom_titles=None,
    on_screen_text_style="Bold",
    on_screen_text_size=72,
    subtitle_y_offset=880,
    video_mode="Vertical",
):
    global SUBTITLE_STYLE, SUBTITLE_BACKGROUND, SUBTITLE_FONT_SIZE
    global SUBTITLE_Y_OFFSET, ON_SCREEN_TEXT_STYLE, ON_SCREEN_TEXT_SIZE

    SUBTITLE_STYLE = subtitle_style
    SUBTITLE_BACKGROUND = subtitle_bg
    SUBTITLE_FONT_SIZE = subtitle_font_size
    SUBTITLE_Y_OFFSET = subtitle_y_offset
    ON_SCREEN_TEXT_STYLE = on_screen_text_style
    ON_SCREEN_TEXT_SIZE = on_screen_text_size

    print("🎬 Starting AI Clipper with Smart Titles...")

    video = VideoFileClip(video_path)
    duration = video.duration
    if end_time is None or end_time > duration:
        end_time = duration

    temp_audio = os.path.join(TEMP_DIR, "full_transcript.wav")
    video.audio.write_audiofile(temp_audio, verbose=False, logger=silent_logger)
    segments, _ = whisper_model.transcribe(temp_audio, word_timestamps=True)

    all_words = []
    for segment in segments:
        for word in segment.words:
            all_words.append({"word": word.word, "start": word.start, "end": word.end})

    clip_duration = (end_time - start_time) / num_clips
    clips_data = []

    for i in range(num_clips):
        clip_start = start_time + i * clip_duration
        clip_end = clip_start + clip_duration
        clip_words = [w for w in all_words if clip_start <= w["start"] < clip_end]
        smart_title = generate_smart_title(clip_words)
        clips_data.append({"start": clip_start, "end": clip_end, "title": smart_title})

    for idx, clip_info in enumerate(clips_data):
        subclip = video.subclip(clip_info["start"], clip_info["end"])
        subs = create_subtitle_clips(
            [{"word": w["word"], "start": w["start"] - clip_info["start"], "end": w["end"] - clip_info["start"]}
             for w in all_words if clip_info["start"] <= w["start"] < clip_info["end"]],
            subtitle_y_offset=SUBTITLE_Y_OFFSET
        )
        title_clip = create_on_screen_title(clip_info["title"], style=ON_SCREEN_TEXT_STYLE, size=ON_SCREEN_TEXT_SIZE)
        final = CompositeVideoClip([subclip] + subs + [title_clip])

        if logo_path and os.path.exists(logo_path):
            logo = ImageClip(logo_path).resize(width=logo_size).set_position((logo_position_x, logo_position_y))
            final = CompositeVideoClip([final, logo])

        output_path = os.path.join(OUTPUT_DIR, f"clip_{idx+1}.mp4")
        final.write_videofile(output_path, codec="libx264", audio_codec="aac", logger=None)
        print(f"✅ Saved: {output_path}")

    video.close()
    print("🎉 All clips generated with smart titles!")