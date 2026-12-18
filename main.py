
import os
import asyncio
import tempfile
import subprocess

from PIL import Image, ImageEnhance, ImageFilter
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)
import imageio_ffmpeg

TOKEN = os.getenv("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to SRX AI Editor!\n\n"
        "📸 Send a photo for HD enhancement.\n"
        "🎬 Send a video for compression.\n\n"
        "Commands:\n/start - Start Bot\n/help - Help"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📸 Photo: Send any photo for enhancement.\n"
        "🎬 Video: Send a video for compression.\n"
        "Your SRX AI Editor is ready!"
    )

async def edit_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = await update.message.reply_text("✨ Enhancing your photo...")

    try:
        photo = update.message.photo[-1]
        file = await context.bot.get_file(photo.file_id)

        with tempfile.TemporaryDirectory() as folder:
            source = os.path.join(folder, "input.jpg")
            output = os.path.join(folder, "enhanced.jpg")

            await file.download_to_drive(source)

            image = Image.open(source).convert("RGB")
            image = ImageEnhance.Color(image).enhance(1.12)
            image = ImageEnhance.Contrast(image).enhance(1.12)
            image = ImageEnhance.Sharpness(image).enhance(1.4)
            image = image.filter(ImageFilter.UnsharpMask(1, 120, 3))
            image.save(output, quality=95)

            with open(output, "rb") as result:
                await update.message.reply_photo(
                    photo=result,
                    caption="✅ Photo enhanced by SRX AI Editor!"
                )

        await msg.delete()

    except Exception:
        await msg.edit_text("Sorry! Photo editing failed. Try another photo.")

async def edit_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = await update.message.reply_text("🎬 Compressing your video...")

    try:
        video = update.message.video
        file = await context.bot.get_file(video.file_id)

        with tempfile.TemporaryDirectory() as folder:
            source = os.path.join(folder, "input.mp4")
            output = os.path.join(folder, "compressed.mp4")

            await file.download_to_drive(source)

            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

            process = await asyncio.create_subprocess_exec(
                ffmpeg, "-y", "-i", source,
                "-vcodec", "libx264",
                "-crf", "28",
                "-preset", "ultrafast",
                "-acodec", "aac",
                "-b:a", "128k",
                "-movflags", "+faststart",
                output,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.PIPE
            )

            _, error = await process.communicate()

            if process.returncode != 0:
                raise Exception("Video conversion failed")

            if os.path.getsize(output) > 49 * 1024 * 1024:
                await msg.edit_text("Video is too large to send back.")
                return

            with open(output, "rb") as result:
                await update.message.reply_video(
                    video=result,
                    caption="✅ Video compressed by SRX AI Editor!"
                )

        await msg.delete()

    except Exception:
        await msg.edit_text("Sorry! Video editing failed. Try a smaller video.")

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is missing")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.PHOTO, edit_photo))
    app.add_handler(MessageHandler(filters.VIDEO, edit_video))

    print("SRX AI Editor is running!")
    app.run_polling()

if __name__ == "__main__":
    main()
  
