"""
خدمة الترجمة باستخدام الذكاء الاصطناعي
Translation Service using AI (deep-translator)
"""
import os
import uuid
from deep_translator import GoogleTranslator
from langdetect import detect, LangDetectException

# إعدادات المجلدات
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance', 'uploads')
ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
ALLOWED_AUDIO_EXTENSIONS = {'mp3', 'wav', 'ogg', 'webm', 'm4a'}

# التأكد من وجود مجلدات التحميل
os.makedirs(os.path.join(UPLOAD_FOLDER, 'images'), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_FOLDER, 'audio'), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_FOLDER, 'translated_images'), exist_ok=True)


def generate_tts_audio_from_text(text, language='en'):
    """
    Generate translated speech audio from plain text.

    Returns:
        Relative uploads path (e.g. /uploads/audio/tts_xxx.mp3) or None.
    """
    if not text or not str(text).strip():
        return None

    try:
        # gTTS is optional at runtime; if missing we keep chat flow working.
        from gtts import gTTS

        lang_map = {
            'ar': 'ar',
            'en': 'en',
            'fr': 'fr',
            'es': 'es',
            'de': 'de',
            'tr': 'tr',
            'ru': 'ru',
            'zh-CN': 'zh-CN',
            'zh': 'zh-CN',
            'ja': 'ja',
            'ko': 'ko',
        }
        tts_lang = lang_map.get((language or '').strip(), 'en')

        filename = f"tts_{uuid.uuid4().hex}.mp3"
        file_path = os.path.join(UPLOAD_FOLDER, 'audio', filename)

        speech = gTTS(text=str(text).strip(), lang=tts_lang, slow=False)
        speech.save(file_path)

        print(f"🔊 تم إنشاء الصوت المترجم: {file_path}")
        return f"/uploads/audio/{filename}"
    except Exception as error:
        print(f"⚠️ تعذر إنشاء صوت مترجم: {error}")
        return None


def allowed_file(filename, file_type='image'):
    """التحقق من امتداد الملف"""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    if file_type == 'image':
        return ext in ALLOWED_IMAGE_EXTENSIONS
    elif file_type == 'audio':
        return ext in ALLOWED_AUDIO_EXTENSIONS
    return False


def save_uploaded_file(file, file_type='image'):
    """حفظ ملف مرفوع وإرجاع المسار"""
    if not file:
        return None
    
    # إنشاء اسم فريد للملف
    ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else 'jpg'
    unique_filename = f"{uuid.uuid4().hex}.{ext}"
    
    # تحديد المجلد
    subfolder = 'images' if file_type == 'image' else 'audio'
    file_path = os.path.join(UPLOAD_FOLDER, subfolder, unique_filename)
    
    # حفظ الملف
    file.save(file_path)
    
    # إرجاع المسار النسبي للاستخدام في URL
    return f"/uploads/{subfolder}/{unique_filename}"


def add_translated_text_to_image(image_path, original_text, translated_text):
    """
    إضافة النص المترجم على الصورة
    
    Args:
        image_path: مسار الصورة الأصلية
        original_text: النص الأصلي
        translated_text: النص المترجم
    
    Returns:
        مسار الصورة المعدلة أو None
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
        import textwrap
        
        # المسار الكامل للصورة
        clean_path = image_path.replace('/uploads/', '')
        full_path = os.path.join(UPLOAD_FOLDER, clean_path)
        
        if not os.path.exists(full_path):
            return None
        
        # فتح الصورة
        image = Image.open(full_path)
        
        # تحويل إلى RGB إذا لزم الأمر
        if image.mode in ('RGBA', 'P'):
            image = image.convert('RGB')
        
        draw = ImageDraw.Draw(image)
        
        # محاولة تحميل خط يدعم العربية
        font_size = max(20, image.width // 30)
        try:
            # محاولة استخدام خط عربي
            arabic_fonts = [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/tahoma.ttf",
                "C:/Windows/Fonts/segoeui.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            ]
            font = None
            for font_path in arabic_fonts:
                if os.path.exists(font_path):
                    font = ImageFont.truetype(font_path, font_size)
                    break
            if not font:
                font = ImageFont.load_default()
        except:
            font = ImageFont.load_default()
        
        # تقسيم النص إلى أسطر
        max_chars = max(20, image.width // (font_size // 2))
        wrapped_text = textwrap.fill(translated_text, width=max_chars)
        lines = wrapped_text.split('\n')
        
        # حساب ارتفاع النص
        line_height = font_size + 5
        total_text_height = len(lines) * line_height + 20
        
        # إنشاء صورة جديدة بمساحة إضافية للنص
        new_height = image.height + total_text_height
        new_image = Image.new('RGB', (image.width, new_height), color=(255, 255, 255))
        new_image.paste(image, (0, 0))
        
        # رسم خلفية للنص
        draw = ImageDraw.Draw(new_image)
        draw.rectangle(
            [(0, image.height), (image.width, new_height)],
            fill=(50, 50, 50)
        )
        
        # كتابة النص المترجم
        y_position = image.height + 10
        for line in lines:
            # حساب موضع النص (من اليمين للعربية)
            try:
                bbox = draw.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
            except:
                text_width = len(line) * (font_size // 2)
            
            x_position = (image.width - text_width) // 2  # توسيط النص
            
            # رسم النص
            draw.text((x_position, y_position), line, font=font, fill=(255, 255, 255))
            y_position += line_height
        
        # حفظ الصورة المعدلة
        translated_filename = f"translated_{uuid.uuid4().hex}.jpg"
        translated_path = os.path.join(UPLOAD_FOLDER, 'translated_images', translated_filename)
        new_image.save(translated_path, 'JPEG', quality=90)
        
        print(f"✅ تم إنشاء صورة مترجمة: {translated_path}")
        
        return f"/uploads/translated_images/{translated_filename}"
        
    except Exception as e:
        print(f"❌ خطأ في إضافة النص على الصورة: {e}")
        return None


def extract_text_from_image(image_path):
    """
    استخراج النص من الصورة باستخدام OCR
    
    Args:
        image_path: مسار الصورة
    
    Returns:
        النص المستخرج أو None في حالة الفشل
    """
    try:
        import pytesseract
        from PIL import Image
        
        # تعيين مسار Tesseract على Windows
        tesseract_paths = [
            r'C:\Program Files\Tesseract-OCR\tesseract.exe',
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
            r'C:\Users\Lenovo\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'
        ]
        
        for path in tesseract_paths:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                break
        
        # المسار الكامل للصورة
        # إزالة /uploads من البداية إذا كانت موجودة
        clean_path = image_path.replace('/uploads/', '')
        full_path = os.path.join(UPLOAD_FOLDER, clean_path)
        
        print(f"🔍 محاولة استخراج النص من: {full_path}")
        
        if not os.path.exists(full_path):
            print(f"❌ الملف غير موجود: {full_path}")
            return None
        
        # فتح الصورة واستخراج النص
        image = Image.open(full_path)
        
        # تحسين الصورة للتعرف على النص
        # تحويل إلى تدرج الرمادي
        if image.mode != 'L':
            image = image.convert('L')
        
        # استخراج النص بدعم متعدد اللغات
        # محاولة مع لغات مختلفة
        try:
            # محاولة مع العربية والإنجليزية
            text = pytesseract.image_to_string(image, lang='ara+eng')
        except:
            try:
                # محاولة مع الإنجليزية فقط
                text = pytesseract.image_to_string(image, lang='eng')
            except:
                # محاولة بدون تحديد لغة
                text = pytesseract.image_to_string(image)
        
        extracted = text.strip() if text else None
        
        if extracted:
            print(f"✅ تم استخراج النص: {extracted[:100]}...")
        else:
            print("⚠️ لم يتم العثور على نص في الصورة")
        
        return extracted
        
    except Exception as e:
        print(f"❌ خطأ في استخراج النص من الصورة: {e}")
        print("💡 تأكد من تثبيت Tesseract OCR على نظامك")
        print("   Windows: https://github.com/UB-Mannheim/tesseract/wiki")
        return None


def extract_text_from_audio(audio_path, language='ar'):
    """
    استخراج النص من ملف صوتي باستخدام Speech Recognition
    
    Args:
        audio_path: مسار الملف الصوتي
        language: لغة الصوت (ar للعربية، en للإنجليزية)
    
    Returns:
        dict: {'text': النص المستخرج, 'success': True/False, 'error': رسالة الخطأ}
    """
    try:
        import speech_recognition as sr
        from pydub import AudioSegment
        import tempfile
        
        # المسار الكامل للملف
        clean_path = audio_path.replace('/uploads/', '')
        full_path = os.path.join(UPLOAD_FOLDER, clean_path)
        
        print(f"🎤 محاولة استخراج النص من الصوت: {full_path}")
        
        if not os.path.exists(full_path):
            print(f"❌ الملف غير موجود: {full_path}")
            return {'text': None, 'success': False, 'error': 'الملف غير موجود'}
        
        # تحويل الملف إلى WAV إذا لزم الأمر
        audio_extension = os.path.splitext(full_path)[1].lower()
        
        # إنشاء ملف WAV مؤقت
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_wav:
            temp_wav_path = temp_wav.name
        
        try:
            # تحويل الملف باستخدام pydub
            if audio_extension == '.webm':
                audio = AudioSegment.from_file(full_path, format='webm')
            elif audio_extension == '.mp3':
                audio = AudioSegment.from_mp3(full_path)
            elif audio_extension == '.ogg':
                audio = AudioSegment.from_ogg(full_path)
            elif audio_extension == '.m4a':
                audio = AudioSegment.from_file(full_path, format='m4a')
            elif audio_extension == '.wav':
                audio = AudioSegment.from_wav(full_path)
            else:
                # محاولة تحميل الملف بشكل عام
                audio = AudioSegment.from_file(full_path)
            
            # تصدير كـ WAV
            audio.export(temp_wav_path, format='wav')
            
            # استخدام Speech Recognition
            recognizer = sr.Recognizer()
            
            with sr.AudioFile(temp_wav_path) as source:
                # تعديل للضوضاء المحيطة
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio_data = recognizer.record(source)
            
            # تحديد اللغة للتعرف
            lang_code = 'ar-SA' if language == 'ar' else 'en-US'
            
            # محاولة التعرف على النص
            try:
                # استخدام Google Speech Recognition (مجاني)
                text = recognizer.recognize_google(audio_data, language=lang_code)
                
                if text:
                    print(f"✅ تم استخراج النص من الصوت: {text[:100]}...")
                    return {'text': text, 'success': True, 'error': None}
                else:
                    return {'text': None, 'success': False, 'error': 'لم يتم التعرف على نص'}
                    
            except sr.UnknownValueError:
                print("⚠️ لم يتم التعرف على الكلام في الملف الصوتي")
                
                # محاولة مع اللغة الأخرى
                try:
                    alt_lang = 'en-US' if language == 'ar' else 'ar-SA'
                    text = recognizer.recognize_google(audio_data, language=alt_lang)
                    if text:
                        print(f"✅ تم استخراج النص (لغة بديلة): {text[:100]}...")
                        return {'text': text, 'success': True, 'error': None}
                except:
                    pass
                
                return {'text': None, 'success': False, 'error': 'لم يتم التعرف على الكلام'}
                
            except sr.RequestError as e:
                print(f"❌ خطأ في خدمة التعرف على الكلام: {e}")
                return {'text': None, 'success': False, 'error': f'خطأ في الخدمة: {str(e)}'}
                
        finally:
            # حذف الملف المؤقت
            try:
                os.unlink(temp_wav_path)
            except:
                pass
        
    except ImportError as e:
        print(f"❌ مكتبة مفقودة: {e}")
        return {'text': None, 'success': False, 'error': 'مكتبة SpeechRecognition أو pydub غير مثبتة'}
        
    except Exception as e:
        print(f"❌ خطأ في استخراج النص من الصوت: {e}")
        return {'text': None, 'success': False, 'error': str(e)}


def detect_language(text):
    """
    اكتشاف لغة النص تلقائياً
    
    Args:
        text: النص المراد اكتشاف لغته
    
    Returns:
        رمز اللغة (مثل 'ar', 'en') أو None في حالة الفشل
    """
    try:
        if not text or len(text.strip()) < 3:
            return None
        detected = detect(text)
        return detected
    except LangDetectException:
        return None
    except Exception as e:
        print(f"خطأ في اكتشاف اللغة: {e}")
        return None


def translate_text(text, source_lang='auto', target_lang='ar'):
    """
    ترجمة النص من لغة إلى أخرى
    
    Args:
        text: النص المراد ترجمته
        source_lang: لغة المصدر ('auto' للاكتشاف التلقائي)
        target_lang: اللغة المستهدفة
    
    Returns:
        dict: يحتوي على النص المترجم ولغة المصدر المكتشفة
    """
    result = {
        'original_text': text,
        'translated_text': text,
        'source_language': source_lang,
        'target_language': target_lang,
        'success': False,
        'error': None
    }
    
    try:
        # التحقق من وجود نص
        if not text or len(text.strip()) == 0:
            result['error'] = 'النص فارغ'
            return result
        
        # اكتشاف لغة المصدر إذا كانت 'auto'
        if source_lang == 'auto':
            detected = detect_language(text)
            if detected:
                source_lang = detected
                result['source_language'] = detected
            else:
                source_lang = 'en'  # افتراضي
                result['source_language'] = 'en'
        
        # إذا كانت اللغة المصدر هي نفس اللغة المستهدفة، لا حاجة للترجمة
        if source_lang == target_lang:
            result['translated_text'] = text
            result['success'] = True
            return result
        
        # معالجة خاصة للغة الصينية
        if target_lang == 'zh-CN' or target_lang == 'zh':
            target_lang = 'zh-CN'
        if source_lang == 'zh':
            source_lang = 'zh-CN'
        
        # إجراء الترجمة
        translator = GoogleTranslator(source=source_lang, target=target_lang)
        translated = translator.translate(text)
        
        if translated:
            result['translated_text'] = translated
            result['success'] = True
        else:
            result['error'] = 'فشلت الترجمة - لم يتم إرجاع نص'
            
    except Exception as e:
        result['error'] = str(e)
        print(f"خطأ في الترجمة: {e}")
    
    return result


def translate_message_for_receiver(message_text, sender_language, receiver_language):
    """
    ترجمة رسالة من لغة المرسل إلى لغة المستقبل
    
    Args:
        message_text: نص الرسالة
        sender_language: لغة المرسل
        receiver_language: لغة المستقبل المفضلة
    
    Returns:
        dict: يحتوي على الرسالة الأصلية والمترجمة
    """
    # إذا كانت اللغتان متطابقتين، لا حاجة للترجمة
    if sender_language == receiver_language:
        return {
            'original': message_text,
            'translated': message_text,
            'was_translated': False,
            'from_lang': sender_language,
            'to_lang': receiver_language
        }
    
    # إجراء الترجمة
    translation_result = translate_text(
        text=message_text,
        source_lang='auto',  # اكتشاف تلقائي للتأكد
        target_lang=receiver_language
    )
    
    return {
        'original': message_text,
        'translated': translation_result['translated_text'],
        'was_translated': translation_result['success'],
        'from_lang': translation_result['source_language'],
        'to_lang': receiver_language,
        'error': translation_result.get('error')
    }


def get_audio_duration(audio_path):
    """
    الحصول على مدة الملف الصوتي بالثواني
    
    Args:
        audio_path: مسار الملف الصوتي
    
    Returns:
        المدة بالثواني أو None
    """
    try:
        from pydub import AudioSegment
        
        full_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance', audio_path.lstrip('/'))
        
        if not os.path.exists(full_path):
            return None
        
        audio = AudioSegment.from_file(full_path)
        return len(audio) / 1000.0  # تحويل من ميلي ثانية إلى ثواني
        
    except Exception as e:
        print(f"خطأ في الحصول على مدة الصوت: {e}")
        return None


def search_messages(user_id, other_user_id, query):
    """
    البحث في الرسائل بين مستخدمين
    
    Args:
        user_id: معرف المستخدم الحالي
        other_user_id: معرف المستخدم الآخر
        query: نص البحث
    
    Returns:
        قائمة الرسائل المطابقة
    """
    from .models import Message
    from sqlalchemy import or_, and_
    
    messages = Message.query.filter(
        and_(
            or_(
                and_(Message.sender_id == user_id, Message.receiver_id == other_user_id),
                and_(Message.sender_id == other_user_id, Message.receiver_id == user_id)
            ),
            Message.is_deleted == False,
            or_(
                Message.original_content.ilike(f'%{query}%'),
                Message.translated_content.ilike(f'%{query}%'),
                Message.extracted_text.ilike(f'%{query}%')
            )
        )
    ).order_by(Message.timestamp.desc()).all()
    
    return messages


# ==================== اختبار سريع ====================

if __name__ == '__main__':
    # اختبار الترجمة
    test_texts = [
        ("Hello, how are you?", "ar"),
        ("مرحباً، كيف حالك؟", "en"),
        ("Bonjour, comment allez-vous?", "ar"),
        ("Hola, ¿cómo estás?", "en"),
    ]
    
    print("=" * 50)
    print("اختبار خدمة الترجمة")
    print("=" * 50)
    
    for text, target in test_texts:
        result = translate_text(text, target_lang=target)
        print(f"\nالأصل: {text}")
        print(f"الترجمة إلى ({target}): {result['translated_text']}")
        print(f"اللغة المكتشفة: {result['source_language']}")
        print(f"نجاح: {result['success']}")
