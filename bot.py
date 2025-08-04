import zipfile
import py7zr
import os
import urllib.request
import tempfile
import patoolib
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters

DOWNLOAD_PATH = "extracted_files"
user_files = {}

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    msg = update.message.text.strip()

    if msg.endswith('.zip') or msg.endswith('.7z') or msg.endswith('.rar'):
        if msg.endswith('.zip'):
            file_format = 'zip'
        elif msg.endswith('.7z'):
            file_format = '7z'
        else:
            file_format = 'rar'

        await update.message.reply_text("جاري تحميل الملف وفك الضغط...")

        try:
            req = urllib.request.Request(
                msg,
                headers={'User-Agent': 'Mozilla/5.0'}
            )

            with tempfile.NamedTemporaryFile(delete=False) as temp_file:
                with urllib.request.urlopen(req) as response:
                    chunk_size = 1024 * 1024
                    while True:
                        chunk = response.read(chunk_size)
                        if not chunk:
                            break
                        temp_file.write(chunk)
                temp_file_path = temp_file.name

            user_path = os.path.join(DOWNLOAD_PATH, str(user_id))
            os.makedirs(user_path, exist_ok=True)

            extracted_files = []

            if file_format == 'zip':
                with zipfile.ZipFile(temp_file_path, 'r') as zip_ref:
                    zip_ref.extractall(user_path)
                    extracted_files = zip_ref.namelist()
            elif file_format == '7z':
                with py7zr.SevenZipFile(temp_file_path, mode='r') as z:
                    z.extractall(user_path)
                    extracted_files = z.getnames()
            else:  # rar
                patoolib.extract_archive(temp_file_path, outdir=user_path)
                for root, dirs, files in os.walk(user_path):
                    for f in files:
                        rel_path = os.path.relpath(os.path.join(root, f), user_path)
                        extracted_files.append(rel_path)

            os.remove(temp_file_path)

            if extracted_files:
                user_files[user_id] = {str(i+1): os.path.join(user_path, f) for i, f in enumerate(extracted_files)}
                msg_list = "تم فك الضغط. أرسل رقم الملف لتحميله:\n\n"
                for i, name in enumerate(extracted_files, 1):
                    msg_list += f"{i}. {name}\n"
                await update.message.reply_text(msg_list)
            else:
                await update.message.reply_text("لم يتم العثور على أي ملفات.")

        except Exception as e:
            await update.message.reply_text(f"حدث خطأ: {e}")

    elif msg.isdigit() and user_id in user_files and msg in user_files[user_id]:
        file_path = user_files[user_id][msg]
        if os.path.exists(file_path):
            await update.message.reply_document(document=open(file_path, 'rb'))
        else:
            await update.message.reply_text("الملف غير موجود.")
    else:
        await update.message.reply_text("أرسل رابط .zip أو .7z أو .rar لفك الضغط، أو رقم ملف لتحميله.")

def main():
    app = ApplicationBuilder().token("7759135596:AAH0O2eHwJ6UJp0GeRU2kh8VPZ8PkXtlG60").build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()

if __name__ == '__main__':
    main()
