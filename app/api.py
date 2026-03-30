"""
REST API للتطبيق - متوافق مع الواجهة الأمامية React
REST API for React Frontend
"""
from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
from datetime import datetime, timedelta
import jwt
from sqlalchemy import or_, and_

from .extensions import db
from .models import User, Message
from .utils import (
    translate_text,
    allowed_file,
    save_uploaded_file,
    extract_text_from_image,
    extract_text_from_audio,
    get_audio_duration,
    generate_tts_audio_from_text,
)
from config import Config

api = Blueprint('api', __name__)

# مفتاح سري للـ JWT - يجب تغييره في الإنتاج
SECRET_KEY = 'your-secret-key-change-in-production-2026'


# ==================== JWT Helper Functions ====================

def generate_token(user_id):
    """إنشاء JWT Token"""
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(days=30),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, SECRET_KEY, algorithm='HS256')


def token_required(f):
    """ديكوراتور للتحقق من الـ Token"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({'success': False, 'error': 'Token is required'}), 401
        
        try:
            # إزالة "Bearer " من بداية الـ Token
            if token.startswith('Bearer '):
                token = token[7:]
            
            data = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            current_user = User.query.get(data['user_id'])
            
            if not current_user:
                return jsonify({'success': False, 'error': 'User not found'}), 401
                
        except jwt.ExpiredSignatureError:
            return jsonify({'success': False, 'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'success': False, 'error': 'Invalid token'}), 401
        
        return f(current_user, *args, **kwargs)
    return decorated


# ==================== Auth Endpoints ====================

@api.route('/api/login', methods=['POST'])
@api.route('/api/mobile/login', methods=['POST'])
def login():
    """
    تسجيل الدخول
    POST /login
    Body: { "email": "", "password": "" }
    """
    data = request.get_json(silent=True)
    
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400
    
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    incoming_language = (data.get('preferred_language') or data.get('language') or '').strip().lower()
    
    if not email or not password:
        return jsonify({'success': False, 'error': 'Email and password are required'}), 400
    
    # البحث عن المستخدم بالبريد الإلكتروني أو اسم المستخدم
    user = User.query.filter(
        (User.email == email) | (User.username == email)
    ).first()
    
    if not user:
        return jsonify({'success': False, 'error': 'Invalid email or password'}), 401
    
    if not user.check_password(password):
        return jsonify({'success': False, 'error': 'Invalid email or password'}), 401
    
    # تحديث حالة الاتصال
    user.is_online = True
    user.last_seen = datetime.utcnow()
    if incoming_language and incoming_language in Config.SUPPORTED_LANGUAGES:
        user.preferred_language = incoming_language
    db.session.commit()
    
    # إنشاء Token
    token = generate_token(user.id)
    
    return jsonify({
        'success': True,
        'message': 'Login successful',
        'token': token,
        'user': {
            'id': user.id,
            'email': user.email,
            'username': user.username,
            'preferred_language': user.preferred_language
        }
    })


@api.route('/api/register', methods=['POST'])
@api.route('/api/mobile/register', methods=['POST'])
def register():
    """
    تسجيل مستخدم جديد
    POST /register
    Body: { "email": "", "password": "" }
    """
    data = request.get_json(silent=True)
    print(f"Syncing User with Lang: {(data or {}).get('language')}")
    
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400
    
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    incoming_language = (data.get('preferred_language') or data.get('language') or 'en').strip().lower()
    
    if not email or not password:
        return jsonify({'success': False, 'error': 'Email and password are required'}), 400
    
    # التحقق من صحة البريد الإلكتروني
    if '@' not in email or '.' not in email:
        return jsonify({'success': False, 'error': 'Invalid email format'}), 400
    
    # التحقق من طول كلمة المرور
    if len(password) < 6:
        return jsonify({'success': False, 'error': 'Password must be at least 6 characters'}), 400
    
    # التحقق من عدم وجود المستخدم
    if User.query.filter_by(email=email).first():
        return jsonify({'success': False, 'error': 'Email already registered'}), 400
    
    # إنشاء اسم مستخدم من البريد الإلكتروني
    username = email.split('@')[0]
    base_username = username
    counter = 1
    while User.query.filter_by(username=username).first():
        username = f"{base_username}{counter}"
        counter += 1
    
    # إنشاء المستخدم
    user = User(
        username=username,
        email=email,
        preferred_language=incoming_language if incoming_language in Config.SUPPORTED_LANGUAGES else 'en'
    )
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()

    token = generate_token(user.id)
    
    return jsonify({
        'success': True,
        'message': 'Registration successful',
        'token': token,
        'user': {
            'id': user.id,
            'email': user.email,
            'username': user.username,
            'preferred_language': user.preferred_language
        }
    }), 201


# ==================== Translation Endpoint ====================

@api.route('/translate', methods=['POST'])
@token_required
def translate(current_user):
    """
    ترجمة نص
    POST /translate
    Body: { "text": "", "language": "" }
    Headers: Authorization: Bearer <token>
    """
    data = request.get_json(silent=True)
    
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400
    
    text = data.get('text', '').strip()
    target_language = data.get('language', 'en')
    
    if not text:
        return jsonify({'success': False, 'error': 'Text is required'}), 400
    
    # قائمة اللغات المدعومة
    supported_languages = ['ar', 'en', 'fr', 'de', 'es', 'tr', 'ru', 'zh-CN', 'ja', 'ko']
    
    if target_language not in supported_languages:
        return jsonify({'success': False, 'error': f'Unsupported language: {target_language}'}), 400
    
    try:
        # إجراء الترجمة
        result = translate_text(text, source_lang='auto', target_lang=target_language)
        
        return jsonify({
            'success': True,
            'original_text': text,
            'translated_text': result.get('translated_text', text),
            'source_language': result.get('source_language', 'auto'),
            'target_language': target_language
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Translation failed: {str(e)}'
        }), 500


# ==================== User Profile Endpoint ====================

@api.route('/api/auth/me', methods=['GET'])
@token_required
def get_profile(current_user):
    """جلب معلومات المستخدم الحالي"""
    return jsonify({
        'success': True,
        'user': {
            'id': current_user.id,
            'email': current_user.email,
            'username': current_user.username,
            'preferred_language': current_user.preferred_language
        }
    })


@api.route('/api/users', methods=['GET'])
@token_required
def get_users(current_user):
    """جلب قائمة المستخدمين"""
    users = User.query.filter(User.id != current_user.id).all()
    return jsonify({
        'success': True,
        'users': [{
            'id': u.id,
            'username': u.username,
            'preferred_language': u.preferred_language,
            'is_online': u.is_online
        } for u in users]
    })


@api.route('/api/sessions', methods=['GET'])
@api.route('/api/mobile/sessions', methods=['GET'])
@token_required
def get_sessions(current_user):
    """جلب قائمة جلسات الدردشة للمستخدم الحالي"""
    users = User.query.filter(User.id != current_user.id).all()

    sessions = []
    for u in users:
        last_message = Message.query.filter(
            or_(
                and_(Message.sender_id == current_user.id, Message.receiver_id == u.id),
                and_(Message.sender_id == u.id, Message.receiver_id == current_user.id),
            )
        ).order_by(Message.timestamp.desc()).first()

        sessions.append({
            'user_id': u.id,
            'username': u.username,
            'preferred_language': u.preferred_language,
            'is_online': u.is_online,
            'last_message': last_message.original_content if last_message else '',
            'last_message_at': last_message.timestamp.strftime('%Y-%m-%d %H:%M:%S') if last_message else None,
        })

    sessions.sort(key=lambda s: s['last_message_at'] or '', reverse=True)

    return jsonify({'success': True, 'sessions': sessions})


@api.route('/api/messages/conversation/<int:user_id>', methods=['GET'])
@api.route('/api/mobile/messages/conversation/<int:user_id>', methods=['GET'])
@token_required
def get_conversation_messages(current_user, user_id):
    """جلب الرسائل بين المستخدم الحالي ومستخدم آخر"""
    other_user = User.query.get(user_id)
    if not other_user:
        return jsonify({'success': False, 'error': 'User not found'}), 404

    messages = Message.query.filter(
        or_(
            and_(Message.sender_id == current_user.id, Message.receiver_id == user_id),
            and_(Message.sender_id == user_id, Message.receiver_id == current_user.id),
        )
    ).order_by(Message.timestamp.asc()).all()

    Message.query.filter_by(
        sender_id=user_id,
        receiver_id=current_user.id,
        is_read=False,
    ).update({Message.is_read: True}, synchronize_session=False)
    db.session.commit()

    return jsonify({'success': True, 'messages': [m.to_dict() for m in messages]})


@api.route('/api/messages/send', methods=['POST'])
@api.route('/api/mobile/messages/send', methods=['POST'])
@token_required
def send_message(current_user):
    """إرسال رسالة من المستخدم الحالي"""
    data = request.get_json(silent=True) or {}
    receiver_id = data.get('receiver_id')
    content = str(data.get('content', '')).strip()
    message_type = str(data.get('message_type') or 'text').strip().lower()
    file_path = str(data.get('file_path') or '').strip() or None
    extracted_text = str(data.get('extracted_text') or '').strip() or None
    audio_duration = data.get('audio_duration')
    target_language = str(data.get('target_language') or current_user.preferred_language).strip()

    if not receiver_id:
        return jsonify({'success': False, 'error': 'receiver_id is required'}), 400

    receiver = User.query.get(receiver_id)
    if not receiver:
        return jsonify({'success': False, 'error': 'Receiver not found'}), 404

    if message_type not in ('text', 'image', 'voice'):
        return jsonify({'success': False, 'error': 'Unsupported message_type'}), 400

    if message_type == 'text' and not content:
        return jsonify({'success': False, 'error': 'Message content is required'}), 400

    if message_type in ('image', 'voice') and not file_path:
        return jsonify({'success': False, 'error': 'file_path is required for media messages'}), 400

    # Determine translatable source text based on message type.
    translatable_source = content
    if message_type in ('image', 'voice'):
        translatable_source = extracted_text or content or ''

    if message_type in ('image', 'voice') and not content:
        content = f"[{message_type}]"

    translated_text = translatable_source or content
    translated_language = target_language
    translated_audio_path = None
    if (
        translatable_source
        and target_language
        and target_language in Config.SUPPORTED_LANGUAGES
        and target_language != current_user.preferred_language
    ):
        try:
            translate_result = translate_text(translatable_source, source_lang='auto', target_lang=target_language)
            translated_text = translate_result.get('translated_text', translatable_source)
            translated_language = target_language
        except Exception:
            translated_text = translatable_source

    if message_type == 'voice' and translated_text:
        translated_audio_path = generate_tts_audio_from_text(translated_text, translated_language)

    message = Message(
        sender_id=current_user.id,
        receiver_id=receiver.id,
        message_type=message_type,
        original_content=content,
        translated_content=translated_text,
        original_language=current_user.preferred_language,
        translated_language=translated_language,
        file_path=file_path,
        extracted_text=extracted_text,
        audio_duration=float(audio_duration) if audio_duration is not None else None,
        translated_audio_path=translated_audio_path,
    )

    db.session.add(message)
    db.session.commit()

    return jsonify({'success': True, 'message': message.to_dict()}), 201


@api.route('/api/upload/image', methods=['POST'])
@api.route('/api/mobile/upload/image', methods=['POST'])
@token_required
def upload_image(current_user):
    """رفع صورة مع OCR وترجمة النص المستخرج"""
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'image is required'}), 400

    file = request.files['image']
    if not file or not file.filename:
        return jsonify({'success': False, 'error': 'No image selected'}), 400

    if not allowed_file(file.filename, 'image'):
        return jsonify({'success': False, 'error': 'Unsupported image type'}), 400

    saved_path = save_uploaded_file(file, 'image')
    if not saved_path:
        return jsonify({'success': False, 'error': 'Failed to save image'}), 500

    extracted_text = extract_text_from_image(saved_path)
    target_language = str(request.form.get('target_language') or current_user.preferred_language).strip().lower()
    translated_text = None

    if extracted_text and target_language in Config.SUPPORTED_LANGUAGES:
        try:
            translated_text = translate_text(extracted_text, source_lang='auto', target_lang=target_language).get('translated_text')
        except Exception:
            translated_text = None

    return jsonify({
        'success': True,
        'file_path': saved_path,
        'extracted_text': extracted_text,
        'translated_text': translated_text,
    })


@api.route('/api/upload/audio', methods=['POST'])
@api.route('/api/mobile/upload/audio', methods=['POST'])
@token_required
def upload_audio(current_user):
    """رفع ملف صوتي مع محاولة نسخ صوت وترجمته"""
    if 'audio' not in request.files:
        return jsonify({'success': False, 'error': 'audio is required'}), 400

    file = request.files['audio']
    if not file or not file.filename:
        return jsonify({'success': False, 'error': 'No audio selected'}), 400

    if not allowed_file(file.filename, 'audio'):
        return jsonify({'success': False, 'error': 'Unsupported audio type'}), 400

    saved_path = save_uploaded_file(file, 'audio')
    if not saved_path:
        return jsonify({'success': False, 'error': 'Failed to save audio'}), 500

    source_language = str(request.form.get('source_language') or current_user.preferred_language).strip().lower() or 'en'
    target_language = str(request.form.get('target_language') or current_user.preferred_language).strip().lower() or 'en'

    transcript_result = extract_text_from_audio(saved_path, language=source_language)
    extracted_text = transcript_result.get('text') if isinstance(transcript_result, dict) else None
    translated_text = None

    if extracted_text and target_language in Config.SUPPORTED_LANGUAGES:
        try:
            translated_text = translate_text(extracted_text, source_lang='auto', target_lang=target_language).get('translated_text')
        except Exception:
            translated_text = None

    translated_audio_path = generate_tts_audio_from_text(translated_text, target_language) if translated_text else None

    return jsonify({
        'success': True,
        'file_path': saved_path,
        'duration': get_audio_duration(saved_path),
        'extracted_text': extracted_text,
        'translated_text': translated_text,
        'translated_audio_path': translated_audio_path,
    })


@api.route('/api/language', methods=['PUT'])
@api.route('/api/mobile/language', methods=['PUT'])
@token_required
def update_language(current_user):
    """تحديث اللغة المفضلة للمستخدم"""
    data = request.get_json(silent=True) or {}
    new_language = str(data.get('preferred_language') or data.get('language') or '').strip().lower()

    if not new_language:
        return jsonify({'success': False, 'error': 'language is required'}), 400

    if new_language not in Config.SUPPORTED_LANGUAGES:
        return jsonify({'success': False, 'error': 'Unsupported language'}), 400

    current_user.preferred_language = new_language
    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Language updated successfully',
        'preferred_language': current_user.preferred_language,
    })
