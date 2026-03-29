from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler, ContextTypes
from reportlab.lib.pagesizes import A4, A5, letter, landscape
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import black, blue, red, green, white, HexColor
import os
from datetime import datetime
import arabic_reshaper
from bidi.algorithm import get_display

TOKEN = "8600568196:AAEtXclYUZ4jevA5ANCV4C7hWbw9T6n9EkA"

# ✅ مسار الخط العربي
FONT_PATH = "arial.ttf"

# تسجيل الخط العربي
try:
    pdfmetrics.registerFont(TTFont('ArabicFont', FONT_PATH))
    print("✅ تم تحميل الخط العربي")
    ARABIC_FONT_AVAILABLE = True
except Exception as e:
    print(f"⚠️ لم يتم العثور على الخط العربي: {e}")
    ARABIC_FONT_AVAILABLE = False

# إعدادات حجم الخط
FONT_SIZES = {
    "صغير": 10,
    "متوسط": 14,
    "كبير": 18,
    "عملاق": 24
}

# إعدادات اتجاه الصفحة
PAGE_ORIENTATIONS = {
    "عمودي": "portrait",
    "أفقي": "landscape"
}

# إعدادات لون النص
TEXT_COLORS = {
    "أسود": black,
    "أزرق": blue,
    "أحمر": red,
    "أخضر": green
}

# إعدادات لون الخلفية
BG_COLORS = {
    "أبيض": white,
    "أصفر فاتح": HexColor("#FFF9C4"),
    "أزرق فاتح": HexColor("#E3F2FD"),
    "أخضر فاتح": HexColor("#E8F5E9")
}

# مجلد مؤقت للملفات
TEMP_FOLDER = "temp_texts"
os.makedirs(TEMP_FOLDER, exist_ok=True)

# تخزين نصوص المستخدم وإعداداته
user_texts = {}
user_settings = {}

def fix_arabic_text(text):
    """إصلاح النص العربي ليظهر بالاتجاه الصحيح"""
    if not text:
        return text
    try:
        reshaped_text = arabic_reshaper.reshape(text)
        bidi_text = get_display(reshaped_text)
        return bidi_text
    except:
        return text

def create_pdf_from_text(text, filename, user_id):
    """تحويل النص إلى PDF مع دعم العربية وترقيم الصفحات والإعدادات"""
    # الحصول على إعدادات المستخدم
    settings = user_settings.get(user_id, {
        'size': 'متوسط',
        'orientation': 'عمودي',
        'text_color': 'أسود',
        'bg_color': 'أبيض'
    })
    
    font_size = FONT_SIZES.get(settings['size'], 14)
    orientation = settings['orientation']
    text_color = TEXT_COLORS.get(settings['text_color'], black)
    bg_color = BG_COLORS.get(settings['bg_color'], white)
    
    # تحديد حجم الصفحة حسب الاتجاه
    if orientation == "أفقي":
        pagesize = landscape(A4)
        width, height = pagesize
    else:
        pagesize = A4
        width, height = pagesize
    
    pdf_path = os.path.join(TEMP_FOLDER, filename)
    c = canvas.Canvas(pdf_path, pagesize=pagesize)
    
    # تعيين لون الخلفية
    c.setFillColor(bg_color)
    c.rect(0, 0, width, height, fill=1)
    
    # تعيين لون النص
    c.setFillColor(text_color)
    
    # استخدام الخط العربي إذا كان متوفراً
    if ARABIC_FONT_AVAILABLE:
        c.setFont('ArabicFont', font_size)
    else:
        c.setFont('Helvetica', font_size)
    
    # إصلاح النص العربي
    fixed_text = fix_arabic_text(text)
    
    # معالجة النص
    lines = fixed_text.split('\n')
    y = height - 50
    line_height = font_size + 4
    page_number = 1
    
    for line in lines:
        # تقسيم الأسطر الطويلة
        max_chars = 85 if orientation == "عمودي" else 120
        wrapped_lines = [line[i:i+max_chars] for i in range(0, len(line), max_chars)]
        
        for wrapped_line in wrapped_lines:
            if y < 50:
                # إضافة رقم الصفحة قبل إنشاء صفحة جديدة
                c.setFillColor(black)
                c.drawString(width - 80, 30, f"صفحة {page_number}")
                c.showPage()
                page_number += 1
                # إعادة تعيين الإعدادات للصفحة الجديدة
                c.setFillColor(bg_color)
                c.rect(0, 0, width, height, fill=1)
                c.setFillColor(text_color)
                if ARABIC_FONT_AVAILABLE:
                    c.setFont('ArabicFont', font_size)
                else:
                    c.setFont('Helvetica', font_size)
                y = height - 50
            
            # رسم النص
            if ARABIC_FONT_AVAILABLE:
                text_width = c.stringWidth(wrapped_line, 'ArabicFont', font_size)
                c.drawString(width - text_width - 50, y, wrapped_line)
            else:
                c.drawString(50, y, wrapped_line)
            y -= line_height
    
    # إضافة رقم الصفحة للصفحة الأخيرة
    c.setFillColor(black)
    c.drawString(width - 80, 30, f"صفحة {page_number}")
    c.save()
    return pdf_path

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """رسالة الترحيب"""
    keyboard = [
        [InlineKeyboardButton("📚 دمج نصوص → PDF واحد", callback_data="multiple")],
        [InlineKeyboardButton("⚙️ الإعدادات", callback_data="settings")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "🌟 *مرحباً بك في بوت دمج النصوص إلى PDF!* 🌟\n\n"
        "✅ *يدعم اللغة العربية بالكامل (من اليمين لليسار)*\n"
        "✅ *ترقيم الصفحات تلقائياً*\n"
        "✅ *تحديد حجم الخط*\n"
        "✅ *تحديد اتجاه الصفحة (عمودي/أفقي)*\n"
        "✅ *تحديد لون النص*\n"
        "✅ *تحديد لون الخلفية*\n\n"
        "📌 *الأوامر:*\n"
        "/start - عرض القائمة\n"
        "/cancel - إلغاء العملية\n\n"
        "✨ *اختر الخدمة:*",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def settings_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """عرض إعدادات المستخدم"""
    user_id = update.effective_user.id
    query = update.callback_query
    await query.answer()
    
    # إعدادات المستخدم الحالية
    if user_id not in user_settings:
        user_settings[user_id] = {
            'size': 'متوسط',
            'orientation': 'عمودي',
            'text_color': 'أسود',
            'bg_color': 'أبيض'
        }
    
    settings = user_settings[user_id]
    
    keyboard = [
        [InlineKeyboardButton(f"📏 حجم الخط: {settings['size']}", callback_data="change_size")],
        [InlineKeyboardButton(f"🔄 اتجاه الصفحة: {settings['orientation']}", callback_data="change_orientation")],
        [InlineKeyboardButton(f"🎨 لون النص: {settings['text_color']}", callback_data="change_text_color")],
        [InlineKeyboardButton(f"🖼️ لون الخلفية: {settings['bg_color']}", callback_data="change_bg_color")],
        [InlineKeyboardButton("🔙 رجوع", callback_data="back_to_main")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "⚙️ *الإعدادات*\n\n"
        f"📏 *حجم الخط:* {settings['size']}\n"
        f"🔄 *اتجاه الصفحة:* {settings['orientation']}\n"
        f"🎨 *لون النص:* {settings['text_color']}\n"
        f"🖼️ *لون الخلفية:* {settings['bg_color']}\n\n"
        "اختر الإعداد الذي تريد تغييره:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def change_size(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تغيير حجم الخط"""
    query = update.callback_query
    await query.answer()
    
    keyboard = []
    for size_name in FONT_SIZES.keys():
        keyboard.append([InlineKeyboardButton(size_name, callback_data=f"set_size_{size_name}")])
    keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data="settings")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "📏 *اختر حجم الخط:*\n\n"
        "صغير (10) - مناسب للنصوص الطويلة\n"
        "متوسط (14) - الحجم الافتراضي\n"
        "كبير (18) - للعناوين والقراءة السهلة\n"
        "عملاق (24) - للعناوين الرئيسية",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def set_size(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تعيين حجم الخط المختار"""
    user_id = update.effective_user.id
    query = update.callback_query
    size_name = query.data.replace("set_size_", "")
    
    if size_name in FONT_SIZES:
        if user_id not in user_settings:
            user_settings[user_id] = {'size': 'متوسط', 'orientation': 'عمودي', 'text_color': 'أسود', 'bg_color': 'أبيض'}
        user_settings[user_id]['size'] = size_name
        
        await query.answer(f"✅ تم تعيين حجم الخط: {size_name}")
        await settings_menu(update, context)
    else:
        await query.answer("❌ حجم غير صحيح", show_alert=True)

async def change_orientation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تغيير اتجاه الصفحة"""
    query = update.callback_query
    await query.answer()
    
    keyboard = []
    for orientation_name in PAGE_ORIENTATIONS.keys():
        keyboard.append([InlineKeyboardButton(orientation_name, callback_data=f"set_orientation_{orientation_name}")])
    keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data="settings")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "🔄 *اختر اتجاه الصفحة:*\n\n"
        "عمودي - مناسب للنصوص العادية\n"
        "أفقي - مناسب للجداول والنصوص الطويلة",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def set_orientation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تعيين اتجاه الصفحة المختار"""
    user_id = update.effective_user.id
    query = update.callback_query
    orientation_name = query.data.replace("set_orientation_", "")
    
    if orientation_name in PAGE_ORIENTATIONS:
        if user_id not in user_settings:
            user_settings[user_id] = {'size': 'متوسط', 'orientation': 'عمودي', 'text_color': 'أسود', 'bg_color': 'أبيض'}
        user_settings[user_id]['orientation'] = orientation_name
        
        await query.answer(f"✅ تم تعيين اتجاه الصفحة: {orientation_name}")
        await settings_menu(update, context)
    else:
        await query.answer("❌ اتجاه غير صحيح", show_alert=True)

async def change_text_color(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تغيير لون النص"""
    query = update.callback_query
    await query.answer()
    
    keyboard = []
    for color_name in TEXT_COLORS.keys():
        keyboard.append([InlineKeyboardButton(color_name, callback_data=f"set_text_color_{color_name}")])
    keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data="settings")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "🎨 *اختر لون النص:*\n\n"
        "أسود - للقراءة الواضحة\n"
        "أزرق - للعناوين\n"
        "أحمر - للتنبيهات\n"
        "أخضر - للنصوص الإضافية",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def set_text_color(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تعيين لون النص المختار"""
    user_id = update.effective_user.id
    query = update.callback_query
    color_name = query.data.replace("set_text_color_", "")
    
    if color_name in TEXT_COLORS:
        if user_id not in user_settings:
            user_settings[user_id] = {'size': 'متوسط', 'orientation': 'عمودي', 'text_color': 'أسود', 'bg_color': 'أبيض'}
        user_settings[user_id]['text_color'] = color_name
        
        await query.answer(f"✅ تم تعيين لون النص: {color_name}")
        await settings_menu(update, context)
    else:
        await query.answer("❌ لون غير صحيح", show_alert=True)

async def change_bg_color(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تغيير لون الخلفية"""
    query = update.callback_query
    await query.answer()
    
    keyboard = []
    for color_name in BG_COLORS.keys():
        keyboard.append([InlineKeyboardButton(color_name, callback_data=f"set_bg_color_{color_name}")])
    keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data="settings")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "🖼️ *اختر لون الخلفية:*\n\n"
        "أبيض - الوضع العادي\n"
        "أصفر فاتح - للقراءة المريحة\n"
        "أزرق فاتح - للتصميم\n"
        "أخضر فاتح - للاسترخاء",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def set_bg_color(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تعيين لون الخلفية المختار"""
    user_id = update.effective_user.id
    query = update.callback_query
    color_name = query.data.replace("set_bg_color_", "")
    
    if color_name in BG_COLORS:
        if user_id not in user_settings:
            user_settings[user_id] = {'size': 'متوسط', 'orientation': 'عمودي', 'text_color': 'أسود', 'bg_color': 'أبيض'}
        user_settings[user_id]['bg_color'] = color_name
        
        await query.answer(f"✅ تم تعيين لون الخلفية: {color_name}")
        await settings_menu(update, context)
    else:
        await query.answer("❌ لون غير صحيح", show_alert=True)

async def back_to_main(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """العودة إلى القائمة الرئيسية"""
    user_id = update.effective_user.id
    query = update.callback_query
    await query.answer()
    
    keyboard = [
        [InlineKeyboardButton("📚 دمج نصوص → PDF واحد", callback_data="multiple")],
        [InlineKeyboardButton("⚙️ الإعدادات", callback_data="settings")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "🌟 *مرحباً بك في بوت دمج النصوص إلى PDF!* 🌟\n\n"
        "✅ *يدعم اللغة العربية بالكامل*\n"
        "✅ *ترقيم الصفحات تلقائياً*\n"
        "✅ *تحديد حجم الخط*\n"
        "✅ *تحديد اتجاه الصفحة*\n"
        "✅ *تحديد لون النص*\n"
        "✅ *تحديد لون الخلفية*\n\n"
        "✨ *اختر الخدمة:*",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إلغاء العملية الحالية"""
    user_id = update.effective_user.id
    if user_id in user_texts:
        for txt_path in user_texts[user_id]:
            if os.path.exists(txt_path):
                os.remove(txt_path)
        del user_texts[user_id]
    
    context.user_data['mode'] = None
    
    await update.message.reply_text(
        "❌ *تم إلغاء العملية.*\n\n"
        "يمكنك البدء من جديد باستخدام /start",
        parse_mode='Markdown'
    )

async def start_multiple(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """بدء وضع دمج عدة نصوص"""
    user_id = update.effective_user.id
    user_texts[user_id] = []
    context.user_data['mode'] = 'multiple'
    
    await update.callback_query.answer()
    await update.callback_query.edit_message_text(
        "📚 *وضع دمج النصوص*\n\n"
        "📝 *أرسل النص الأول*\n\n"
        "✅ *يدعم اللغة العربية بالكامل*\n"
        "✅ *سيتم ترقيم الصفحات تلقائياً*\n"
        "✅ *سيتم تطبيق إعداداتك (حجم الخط، اتجاه الصفحة، الألوان)*",
        parse_mode='Markdown'
    )

async def show_buttons(update: Update, user_id: int):
    """عرض الأزرار بعد استلام النص"""
    count = len(user_texts[user_id])
    keyboard = [
        [
            InlineKeyboardButton("➕ إضافة نص آخر", callback_data="add_more"),
            InlineKeyboardButton("✅ إنشاء PDF", callback_data="create_pdf")
        ],
        [
            InlineKeyboardButton("❌ إلغاء", callback_data="cancel_process")
        ]
    ]
    await update.message.reply_text(
        f"✅ *تم استلام النص رقم {count}*",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة النص المرسل"""
    user_id = update.effective_user.id
    mode = context.user_data.get('mode')
    
    if not mode or mode != 'multiple':
        await update.message.reply_text(
            "⚠️ *الرجاء البدء أولاً من القائمة الرئيسية*\n\n"
            "استخدم /start ثم اختر 'دمج نصوص'",
            parse_mode='Markdown'
        )
        return
    
    text = update.message.text
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    txt_path = os.path.join(TEMP_FOLDER, f"text_{user_id}_{timestamp}.txt")
    
    with open(txt_path, 'w', encoding='utf-8') as f:
        f.write(text)
    
    if user_id not in user_texts:
        user_texts[user_id] = []
    user_texts[user_id].append(txt_path)
    
    await show_buttons(update, user_id)

async def add_more(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة طلب إضافة نص آخر"""
    user_id = update.effective_user.id
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        "📝 *أرسل النص التالي*\n\n"
        "✅ *يدعم اللغة العربية*",
        parse_mode='Markdown'
    )

async def create_pdf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دمج النصوص في PDF واحد وإرساله"""
    user_id = update.effective_user.id
    query = update.callback_query
    await query.answer()
    
    if user_id not in user_texts or not user_texts[user_id]:
        await query.edit_message_text(
            "❌ *لم ترسل أي نصوص بعد!*",
            parse_mode='Markdown'
        )
        return
    
    await query.edit_message_text("🔄 *جاري دمج النصوص...*\n\n⏱️ يرجى الانتظار", parse_mode='Markdown')
    
    # قراءة جميع النصوص
    all_text = ""
    for i, txt_path in enumerate(user_texts[user_id]):
        with open(txt_path, 'r', encoding='utf-8') as f:
            all_text += f.read()
            if i < len(user_texts[user_id]) - 1:
                all_text += "\n\n" + "─"*50 + "\n\n"
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_path = create_pdf_from_text(all_text, f"merged_{user_id}_{timestamp}.pdf", user_id)
    
    # الحصول على الإعدادات للعرض في الرسالة
    settings = user_settings.get(user_id, {
        'size': 'متوسط',
        'orientation': 'عمودي',
        'text_color': 'أسود',
        'bg_color': 'أبيض'
    })
    
    # إرسال PDF
    await context.bot.send_document(
        chat_id=user_id,
        document=open(pdf_path, "rb"),
        filename=f"merged_texts_{timestamp}.pdf",
        caption=f"✅ *تم دمج {len(user_texts[user_id])} نص في ملف PDF واحد!*\n\n"
                f"📏 *حجم الخط:* {settings['size']}\n"
                f"🔄 *اتجاه الصفحة:* {settings['orientation']}\n"
                f"🎨 *لون النص:* {settings['text_color']}\n"
                f"🖼️ *لون الخلفية:* {settings['bg_color']}\n"
                f"📄 *تم ترقيم الصفحات تلقائياً*",
        parse_mode='Markdown'
    )
    
    # تنظيف الملفات المؤقتة
    for txt_path in user_texts[user_id]:
        if os.path.exists(txt_path):
            os.remove(txt_path)
    os.remove(pdf_path)
    
    del user_texts[user_id]
    context.user_data['mode'] = None

async def cancel_process(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """إلغاء العملية من خلال الأزرار"""
    user_id = update.effective_user.id
    query = update.callback_query
    await query.answer()
    
    if user_id in user_texts:
        for txt_path in user_texts[user_id]:
            if os.path.exists(txt_path):
                os.remove(txt_path)
        del user_texts[user_id]
    
    context.user_data['mode'] = None
    
    await query.edit_message_text(
        "❌ *تم إلغاء العملية.*\n\n"
        "يمكنك البدء من جديد باستخدام /start",
        parse_mode='Markdown'
    )

def main():
    """تشغيل البوت"""
    print("✅ بوت دمج النصوص إلى PDF يعمل...")
    print("📚 استخدم /start للقائمة الرئيسية")
    print("🌐 يدعم اللغة العربية (من اليمين لليسار)")
    print("📄 يدعم ترقيم الصفحات تلقائياً")
    print("📏 يدعم تحديد حجم الخط")
    print("🔄 يدعم تحديد اتجاه الصفحة (عمودي/أفقي)")
    print("🎨 يدعم تحديد لون النص")
    print("🖼️ يدعم تحديد لون الخلفية")
    
    application = Application.builder().token(TOKEN).build()
    
    # أوامر عامة
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("cancel", cancel))
    
    # معالجة النصوص
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    
    # معالجة الأزرار
    application.add_handler(CallbackQueryHandler(start_multiple, pattern="^multiple$"))
    application.add_handler(CallbackQueryHandler(settings_menu, pattern="^settings$"))
    application.add_handler(CallbackQueryHandler(change_size, pattern="^change_size$"))
    application.add_handler(CallbackQueryHandler(set_size, pattern="^set_size_"))
    application.add_handler(CallbackQueryHandler(change_orientation, pattern="^change_orientation$"))
    application.add_handler(CallbackQueryHandler(set_orientation, pattern="^set_orientation_"))
    application.add_handler(CallbackQueryHandler(change_text_color, pattern="^change_text_color$"))
    application.add_handler(CallbackQueryHandler(set_text_color, pattern="^set_text_color_"))
    application.add_handler(CallbackQueryHandler(change_bg_color, pattern="^change_bg_color$"))
    application.add_handler(CallbackQueryHandler(set_bg_color, pattern="^set_bg_color_"))
    application.add_handler(CallbackQueryHandler(back_to_main, pattern="^back_to_main$"))
    application.add_handler(CallbackQueryHandler(add_more, pattern="^add_more$"))
    application.add_handler(CallbackQueryHandler(create_pdf, pattern="^create_pdf$"))
    application.add_handler(CallbackQueryHandler(cancel_process, pattern="^cancel_process$"))
    
    application.run_polling()

if __name__ == "__main__":
    main()