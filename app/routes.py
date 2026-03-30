"""
مسارات التطبيق الرئيسية
Application Routes (Views)
"""
import os
from datetime import datetime
from functools import wraps
from urllib.parse import urlparse, urljoin
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, send_from_directory, current_app, session
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_
from werkzeug.security import check_password_hash
from .extensions import db
from .models import User, Message, Conversation, Notification
from .utils import (
    translate_message_for_receiver, save_uploaded_file, extract_text_from_image,
    allowed_file, get_audio_duration, search_messages, UPLOAD_FOLDER,
    add_translated_text_to_image, translate_text, extract_text_from_audio,
    generate_tts_audio_from_text
)
from config import Config

main = Blueprint('main', __name__)


def _is_safe_next_url(target):
    """Allow only local relative redirects to prevent open redirect and login loops."""
    if not target:
        return False

    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))

    if test_url.scheme not in ('http', 'https'):
        return False

    if ref_url.netloc != test_url.netloc:
        return False

    blocked_paths = {
        url_for('main.login'),
        url_for('main.register'),
        url_for('main.logout'),
    }
    return test_url.path not in blocked_paths


def _extract_login_payload():
    """Unify JSON and form payloads for login endpoint."""
    payload = request.get_json(silent=True) if request.is_json else None
    if isinstance(payload, dict):
        return payload
    return request.form


def _resolve_post_login_redirect(payload):
    """Resolve next redirect safely, defaulting to chat dashboard."""
    next_page = request.args.get('next') or payload.get('next')
    if _is_safe_next_url(next_page):
        return next_page
    return url_for('main.chat')


# ==================== Decorator للتحقق من تسجيل الدخول في API ====================

def api_login_required(f):
    """Decorator للتحقق من تسجيل الدخول في API - يرجع JSON بدلاً من إعادة توجيه"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            mobile_user_id = request.headers.get('X-User-Id')
            if mobile_user_id:
                try:
                    mobile_user = User.query.get(int(mobile_user_id))
                    if mobile_user:
                        login_user(mobile_user, remember=True)
                except Exception:
                    pass

        if not current_user.is_authenticated:
            return jsonify({
                'success': False,
                'error': 'unauthorized',
                'message': 'يجب تسجيل الدخول للوصول إلى هذا المورد'
            }), 401
        return f(*args, **kwargs)
    return decorated_function


# ==================== الصفحة الرئيسية ====================

@main.route('/')
def index():
    """الصفحة الرئيسية"""
    if current_user.is_authenticated:
        return redirect(url_for('main.chat'))
    return redirect(url_for('main.login'))


# ==================== التسجيل والدخول ====================

@main.route('/register', methods=['GET', 'POST'])
def register():
    """صفحة إنشاء حساب جديد"""
    if current_user.is_authenticated:
        return redirect(url_for('main.chat'))
    
    if request.method == 'POST':
        try:
            json_payload = request.get_json(silent=True) or {}
            print(request.get_json(silent=True))
            print(f"Syncing User with Lang: {json_payload.get('language')}")
            payload = request.get_json(silent=True) if request.is_json else None
            if not isinstance(payload, dict):
                payload = request.form

            username = str(payload.get('username', '')).strip()
            email = str(payload.get('email', '')).strip()
            password = str(payload.get('password', ''))
            confirm_password = str(payload.get('confirm_password', ''))
            preferred_language = str(
                payload.get('preferred_language') or
                payload.get('language') or
                Config.DEFAULT_LANGUAGE
            )
            if preferred_language not in Config.SUPPORTED_LANGUAGES:
                preferred_language = Config.DEFAULT_LANGUAGE
        
            # التحقق من البيانات
            errors = []
        
            if not username or len(username) < 3:
                errors.append('اسم المستخدم يجب أن يكون 3 أحرف على الأقل')
        
            if not email or '@' not in email:
                errors.append('البريد الإلكتروني غير صالح')
        
            if not password or len(password) < 6:
                errors.append('كلمة المرور يجب أن تكون 6 أحرف على الأقل')
        
            if password != confirm_password:
                errors.append('كلمتا المرور غير متطابقتين')
        
            if User.query.filter_by(username=username).first():
                errors.append('اسم المستخدم موجود بالفعل')
        
            if User.query.filter_by(email=email).first():
                errors.append('البريد الإلكتروني مستخدم بالفعل')
        
            if errors:
                if request.is_json:
                    return jsonify({
                        'success': False,
                        'error': errors[0],
                        'errors': errors
                    }), 400
                for error in errors:
                    flash(error, 'danger')
                return render_template('register.html', languages=Config.SUPPORTED_LANGUAGES)
        
            # إنشاء المستخدم
            user = User(
                username=username,
                email=email,
                preferred_language=preferred_language
            )
            user.set_password(password)
        
            db.session.add(user)
            try:
                db.session.commit()
            except IntegrityError as error:
                db.session.rollback()
                error_text = str(getattr(error, 'orig', error)).lower()
                if 'email' in error_text:
                    message = 'Email already taken'
                elif 'username' in error_text:
                    message = 'Username already taken'
                else:
                    message = 'Duplicate account data'

                if request.is_json:
                    return jsonify({
                        'success': False,
                        'error': message
                    }), 409

                flash(message, 'danger')
                return render_template('register.html', languages=Config.SUPPORTED_LANGUAGES)

            if request.is_json:
                login_user(user, remember=True)
                return jsonify({
                    'success': True,
                    'message': 'Registration successful',
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'preferred_language': user.preferred_language,
                    }
                }), 201
        
            flash('تم إنشاء الحساب بنجاح! يمكنك الآن تسجيل الدخول', 'success')
            return redirect(url_for('main.login'))
        except Exception as e:
            db.session.rollback()
            if request.is_json:
                return jsonify({'error': str(e)}), 400
            flash(str(e), 'danger')
            return render_template('register.html', languages=Config.SUPPORTED_LANGUAGES)

    
    return render_template('register.html', languages=Config.SUPPORTED_LANGUAGES)
@main.route('/login', methods=['GET', 'POST'])
def login():
    """صفحة تسجيل الدخول"""
    if current_user.is_authenticated:
        return redirect(url_for('main.chat'))
    
    if request.method == 'POST':
        payload = _extract_login_payload()

        login_identifier = str(payload.get('username') or payload.get('email') or '').strip()
        password = str(payload.get('password', ''))
        remember_raw = payload.get('remember', False)
        remember = str(remember_raw).strip().lower() in {'1', 'true', 'yes', 'on'} if isinstance(remember_raw, str) else bool(remember_raw)
        preferred_language = str(payload.get('preferred_language') or payload.get('language') or '').strip()

        if not login_identifier or not password:
            if request.is_json:
                return jsonify({
                    'success': False,
                    'error': 'missing_credentials',
                    'message': 'اسم المستخدم/البريد وكلمة المرور مطلوبة'
                }), 400
            flash('يرجى إدخال اسم المستخدم أو البريد الإلكتروني وكلمة المرور', 'danger')
            return render_template('login.html', languages=Config.SUPPORTED_LANGUAGES)
        
        user = User.query.filter(
            or_(User.username == login_identifier, User.email == login_identifier.lower())
        ).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=remember)
            from flask import session
            session.permanent = True
            user.is_online = True
            user.last_seen = datetime.utcnow()

            if preferred_language and preferred_language in Config.SUPPORTED_LANGUAGES:
                user.preferred_language = preferred_language

            db.session.commit()
            flash(f'مرحباً {user.username}!', 'success')
            print(f"User {user.username} logged in successfully!")

            if request.is_json:
                return jsonify({
                    'success': True,
                    'message': 'Login successful',
                    'redirect_url': url_for('main.chat'),
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'preferred_language': user.preferred_language,
                    }
                }), 200

            session.permanent = True
            return redirect(url_for('main.chat'))
        else:
            if request.is_json:
                return jsonify({
                    'success': False,
                    'error': 'invalid_credentials',
                    'message': 'اسم المستخدم أو كلمة المرور غير صحيحة'
                }), 401
            flash('اسم المستخدم أو كلمة المرور غير صحيحة', 'danger')

    return render_template('login.html', languages=Config.SUPPORTED_LANGUAGES)


@main.route('/logout')
@login_required
def logout():
    """تسجيل الخروج"""
    current_user.is_online = False
    db.session.commit()
    logout_user()
    flash('تم تسجيل الخروج بنجاح', 'info')
    return redirect(url_for('main.login'))


# ==================== صفحة الدردشة ====================

@main.route('/chat')
@login_required
def chat():
    """صفحة الدردشة الرئيسية"""
    # جلب قائمة المستخدمين (باستثناء المستخدم الحالي)
    users = User.query.filter(User.id != current_user.id).all()
    return render_template('chat.html', users=users, languages=Config.SUPPORTED_LANGUAGES)


@main.route('/chat/<int:user_id>')
@login_required
def chat_with_user(user_id):
    """صفحة الدردشة مع مستخدم محدد"""
    other_user = User.query.get_or_404(user_id)
    
    if other_user.id == current_user.id:
        flash('لا يمكنك الدردشة مع نفسك!', 'warning')
        return redirect(url_for('main.chat'))
    
    # جلب الرسائل بين المستخدمين
    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
    ).order_by(Message.timestamp.asc()).all()
    
    # تحديث الرسائل كمقروءة
    unread_messages = Message.query.filter_by(
        sender_id=user_id,
        receiver_id=current_user.id,
        is_read=False
    ).all()
    
    for msg in unread_messages:
        msg.is_read = True
    db.session.commit()
    
    # جلب قائمة المستخدمين
    users = User.query.filter(User.id != current_user.id).all()
    
    return render_template(
        'chat.html',
        users=users,
        other_user=other_user,
        messages=messages,
        languages=Config.SUPPORTED_LANGUAGES
    )


# ==================== API Endpoints ====================

@main.route('/api/users')
@api_login_required
def get_users():
    """جلب قائمة المستخدمين"""
    users = User.query.filter(User.id != current_user.id).all()
    return jsonify([{
        'id': u.id,
        'username': u.username,
        'is_online': u.is_online,
        'preferred_language': u.preferred_language
    } for u in users])


@main.route('/api/messages/<int:user_id>')
@login_required
def get_messages(user_id):
    """جلب الرسائل مع مستخدم محدد"""
    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
    ).order_by(Message.timestamp.asc()).all()
    
    return jsonify([msg.to_dict() for msg in messages])


@main.route('/api/update_language', methods=['POST'])
@login_required
def update_language():
    """تحديث اللغة المفضلة للمستخدم"""
    data = request.get_json(silent=True) or {}
    new_language = data.get('language')
    
    if new_language and new_language in Config.SUPPORTED_LANGUAGES:
        current_user.preferred_language = new_language
        db.session.commit()
        return jsonify({'success': True, 'message': 'تم تحديث اللغة بنجاح'})
    
    return jsonify({'success': False, 'message': 'اللغة غير مدعومة'}), 400


@main.route('/api/unread_count')
@login_required
def unread_count():
    """عدد الرسائل غير المقروءة"""
    count = Message.query.filter_by(
        receiver_id=current_user.id,
        is_read=False,
        is_deleted=False
    ).count()
    return jsonify({'count': count})


# ==================== رفع الملفات ====================

import mimetypes

@main.route('/uploads/<path:filename>')
def uploaded_file(filename):
    """خدمة الملفات المرفوعة - بدون حماية للوصول من الموبايل"""
    # تحديد نوع الملف بناءً على الامتداد
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    mime_map = {
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'png': 'image/png',
        'gif': 'image/gif',
        'webp': 'image/webp',
        'webm': 'audio/webm',
        'm4a': 'audio/mp4',
        'mp3': 'audio/mpeg',
        'wav': 'audio/wav',
        'ogg': 'audio/ogg',
        'mp4': 'audio/mp4',
        'caf': 'audio/x-caf',
    }
    mimetype = mime_map.get(ext)
    
    if not mimetype:
        mimetype, _ = mimetypes.guess_type(filename)
    if not mimetype:
        mimetype = 'application/octet-stream'
    
    return send_from_directory(UPLOAD_FOLDER, filename, mimetype=mimetype)


@main.route('/api/upload/image', methods=['POST'])
@api_login_required
def upload_image():
    """رفع صورة"""
    if 'image' not in request.files:
        return jsonify({'success': False, 'message': 'لم يتم إرسال صورة'}), 400
    
    file = request.files['image']
    
    if file.filename == '':
        return jsonify({'success': False, 'message': 'لم يتم اختيار ملف'}), 400
    
    if not allowed_file(file.filename, 'image'):
        return jsonify({'success': False, 'message': 'نوع الملف غير مدعوم'}), 400
    
    file_path = save_uploaded_file(file, 'image')
    
    if file_path:
        extracted_text = extract_text_from_image(file_path)
        target_language = str(request.form.get('target_language') or current_user.preferred_language or 'en').strip().lower()
        translated_text = None

        if extracted_text and target_language in Config.SUPPORTED_LANGUAGES:
            try:
                translated_text = translate_text(
                    extracted_text,
                    source_lang='auto',
                    target_lang=target_language,
                ).get('translated_text')
            except Exception:
                translated_text = None

        return jsonify({
            'success': True,
            'file_path': file_path,
            'extracted_text': extracted_text,
            'translated_text': translated_text,
        })
    
    return jsonify({'success': False, 'message': 'فشل في رفع الصورة'}), 500


@main.route('/api/upload/audio', methods=['POST'])
@api_login_required
def upload_audio():
    """رفع ملف صوتي"""
    if 'audio' not in request.files:
        return jsonify({'success': False, 'message': 'لم يتم إرسال ملف صوتي'}), 400
    
    file = request.files['audio']
    
    if file.filename == '':
        return jsonify({'success': False, 'message': 'لم يتم اختيار ملف'}), 400
    
    file_path = save_uploaded_file(file, 'audio')
    
    if file_path:
        duration = get_audio_duration(file_path)
        source_language = str(request.form.get('source_language') or current_user.preferred_language or 'en').strip().lower()
        target_language = str(request.form.get('target_language') or current_user.preferred_language or 'en').strip().lower()

        transcript_result = extract_text_from_audio(file_path, language=source_language)
        extracted_text = transcript_result.get('text') if isinstance(transcript_result, dict) else None
        translated_text = None

        if extracted_text and target_language in Config.SUPPORTED_LANGUAGES:
            try:
                translated_text = translate_text(
                    extracted_text,
                    source_lang='auto',
                    target_lang=target_language,
                ).get('translated_text')
            except Exception:
                translated_text = None

        translated_audio_path = generate_tts_audio_from_text(translated_text, target_language) if translated_text else None

        return jsonify({
            'success': True,
            'file_path': file_path,
            'duration': duration,
            'extracted_text': extracted_text,
            'translated_text': translated_text,
            'translated_audio_path': translated_audio_path,
        })
    
    return jsonify({'success': False, 'message': 'فشل في رفع الملف الصوتي'}), 500


# ==================== البحث في الرسائل ====================

@main.route('/api/search/<int:user_id>')
@login_required
def search_in_messages(user_id):
    """البحث في الرسائل مع مستخدم معين"""
    query = request.args.get('q', '').strip()
    
    if not query or len(query) < 2:
        return jsonify({'success': False, 'message': 'يجب أن يكون البحث حرفين على الأقل'}), 400
    
    messages = search_messages(current_user.id, user_id, query)
    
    return jsonify({
        'success': True,
        'count': len(messages),
        'messages': [msg.to_dict() for msg in messages]
    })


# ==================== تعديل وحذف الرسائل ====================

@main.route('/api/message/<int:message_id>', methods=['PUT'])
@login_required
def edit_message(message_id):
    """تعديل رسالة"""
    message = Message.query.get_or_404(message_id)
    
    # التحقق من أن المستخدم هو مرسل الرسالة
    if message.sender_id != current_user.id:
        return jsonify({'success': False, 'message': 'لا يمكنك تعديل هذه الرسالة'}), 403
    
    # التحقق من أن الرسالة ليست محذوفة
    if message.is_deleted:
        return jsonify({'success': False, 'message': 'الرسالة محذوفة'}), 400
    
    # التحقق من نوع الرسالة (لا يمكن تعديل الصور والصوت)
    if message.message_type != 'text':
        return jsonify({'success': False, 'message': 'لا يمكن تعديل هذا النوع من الرسائل'}), 400
    
    data = request.get_json(silent=True) or {}
    new_content = data.get('content', '').strip()
    
    if not new_content:
        return jsonify({'success': False, 'message': 'محتوى الرسالة مطلوب'}), 400
    
    # تحديث الرسالة
    message.original_content = new_content
    message.is_edited = True
    message.edited_at = datetime.utcnow()
    
    # إعادة الترجمة
    receiver = User.query.get(message.receiver_id)
    if receiver:
        from .utils import translate_message_for_receiver
        translation_result = translate_message_for_receiver(
            message_text=new_content,
            sender_language=current_user.preferred_language,
            receiver_language=receiver.preferred_language
        )
        message.translated_content = translation_result['translated']
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': message.to_dict()
    })


@main.route('/api/message/<int:message_id>', methods=['DELETE'])
@login_required
def delete_message(message_id):
    """حذف رسالة"""
    message = Message.query.get_or_404(message_id)
    
    # التحقق من أن المستخدم هو مرسل الرسالة
    if message.sender_id != current_user.id:
        return jsonify({'success': False, 'message': 'لا يمكنك حذف هذه الرسالة'}), 403
    
    # حذف ناعم (soft delete)
    message.is_deleted = True
    message.original_content = 'تم حذف هذه الرسالة'
    message.translated_content = 'This message was deleted'
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message_id': message_id
    })


# ==================== الإشعارات ====================

@main.route('/api/notifications')
@login_required
def get_notifications():
    """جلب الإشعارات"""
    notifications = Notification.query.filter_by(
        user_id=current_user.id
    ).order_by(Notification.created_at.desc()).limit(50).all()
    
    return jsonify({
        'success': True,
        'notifications': [n.to_dict() for n in notifications]
    })


@main.route('/api/notifications/unread_count')
@login_required
def notifications_unread_count():
    """عدد الإشعارات غير المقروءة"""
    count = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).count()
    return jsonify({'count': count})


@main.route('/api/notifications/mark_read', methods=['POST'])
@login_required
def mark_notifications_read():
    """تحديد الإشعارات كمقروءة"""
    data = request.get_json(silent=True) or {}
    notification_ids = data.get('ids', [])
    
    if notification_ids:
        Notification.query.filter(
            Notification.id.in_(notification_ids),
            Notification.user_id == current_user.id
        ).update({Notification.is_read: True}, synchronize_session=False)
    else:
        # تحديد الكل كمقروء
        Notification.query.filter_by(
            user_id=current_user.id,
            is_read=False
        ).update({Notification.is_read: True}, synchronize_session=False)
    
    db.session.commit()
    
    return jsonify({'success': True})


# ====================================================================================
# ==================== REST API Endpoints (JSON Responses) ====================
# ====================================================================================


# ==================== API Auth ====================

@main.route('/api/auth/register', methods=['POST'])
def api_register():
    """API: إنشاء حساب جديد"""
    try:
        json_payload = request.get_json(silent=True) or {}
        print(request.get_json(silent=True))
        print(f"Syncing User with Lang: {json_payload.get('language')}")
        accept_language = request.headers.get('Accept-Language', 'en')
        client_language = accept_language.split(',')[0].split('-')[0].lower() if accept_language else 'en'

        def msg(en_text, ar_text):
            return ar_text if client_language == 'ar' else en_text

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            data = request.form.to_dict(flat=True)

        if not data:
            return jsonify({
                'success': False,
                'error': 'invalid_request',
                'message': msg('Request body is required as JSON or Form Data', 'البيانات مطلوبة بصيغة JSON أو Form Data')
            }), 400

        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        confirm_password = data.get('confirm_password', '')
        preferred_language = data.get('preferred_language') or data.get('language') or Config.DEFAULT_LANGUAGE
        if preferred_language not in Config.SUPPORTED_LANGUAGES:
            preferred_language = Config.DEFAULT_LANGUAGE

        # التحقق من البيانات
        errors = []

        if not username or len(username) < 3:
            errors.append(msg('Username must be at least 3 characters', 'اسم المستخدم يجب أن يكون 3 أحرف على الأقل'))

        if not email or '@' not in email:
            errors.append(msg('Invalid email address', 'البريد الإلكتروني غير صالح'))

        if not password or len(password) < 6:
            errors.append(msg('Password must be at least 6 characters', 'كلمة المرور يجب أن تكون 6 أحرف على الأقل'))

        if password != confirm_password:
            errors.append(msg('Passwords do not match', 'كلمتا المرور غير متطابقتين'))

        if User.query.filter_by(username=username).first():
            errors.append(msg('Username already exists', 'اسم المستخدم موجود بالفعل'))

        if User.query.filter_by(email=email).first():
            errors.append(msg('Email already exists', 'البريد الإلكتروني مستخدم بالفعل'))

        if errors:
            return jsonify({
                'success': False,
                'error': 'validation_error',
                'message': errors[0],
                'errors': errors
            }), 400

        # إنشاء المستخدم
        user = User(
            username=username,
            email=email,
            preferred_language=preferred_language
        )
        user.set_password(password)
        user.is_online = True  # تسجيل الدخول تلقائي بعد إنشاء الحساب

        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError as error:
            db.session.rollback()
            error_text = str(getattr(error, 'orig', error)).lower()

            if 'email' in error_text:
                email_msg = msg('Email already exists', 'البريد الإلكتروني مستخدم بالفعل')
                return jsonify({
                    'success': False,
                    'error': 'email_exists',
                    'message': email_msg,
                    'errors': [email_msg]
                }), 409

            if 'username' in error_text:
                username_msg = msg('Username already exists', 'اسم المستخدم موجود بالفعل')
                return jsonify({
                    'success': False,
                    'error': 'username_exists',
                    'message': username_msg,
                    'errors': [username_msg]
                }), 409

            duplicate_msg = msg(
                'Account could not be created because this data already exists',
                'تعذر إنشاء الحساب لأن هذه البيانات موجودة بالفعل'
            )
            return jsonify({
                'success': False,
                'error': 'duplicate_entry',
                'message': duplicate_msg,
                'errors': [duplicate_msg]
            }), 409

        # تسجيل الدخول للمستخدم الجديد تلقائياً
        login_user(user, remember=True)

        return jsonify({
            'success': True,
            'message': msg('Account created successfully', 'تم إنشاء الحساب بنجاح'),
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'preferred_language': user.preferred_language,
                'is_online': user.is_online
            }
        }), 201
    except Exception as error:
        db.session.rollback()
        current_app.logger.exception('api_register failed: %s', error)
        return jsonify({'error': str(error)}), 400


@main.route('/api/auth/login', methods=['POST'])
def api_login():
    """API: تسجيل الدخول"""
    try:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            data = request.form.to_dict(flat=True)

        if not data:
            return jsonify({
                'success': False,
                'error': 'invalid_request',
                'message': 'البيانات مطلوبة بصيغة JSON أو Form Data'
            }), 400

        username = data.get('username', '').strip()
        password = data.get('password', '')
        remember = data.get('remember', False)
        preferred_language = data.get('preferred_language') or data.get('language')
        if preferred_language and preferred_language not in Config.SUPPORTED_LANGUAGES:
            preferred_language = Config.DEFAULT_LANGUAGE

        if not username or not password:
            return jsonify({
                'success': False,
                'error': 'missing_credentials',
                'message': 'اسم المستخدم وكلمة المرور مطلوبان'
            }), 400

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user, remember=bool(remember))
            user.is_online = True

            if preferred_language and preferred_language in Config.SUPPORTED_LANGUAGES:
                user.preferred_language = preferred_language

            db.session.commit()

            return jsonify({
                'success': True,
                'message': f'مرحباً {user.username}!',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'preferred_language': user.preferred_language,
                    'is_online': user.is_online
                }
            })

        return jsonify({
            'success': False,
            'error': 'invalid_credentials',
            'message': 'اسم المستخدم أو كلمة المرور غير صحيحة'
        }), 401
    except Exception as error:
        db.session.rollback()
        current_app.logger.exception('api_login failed: %s', error)
        return jsonify({
            'success': False,
            'error': 'server_error',
            'message': 'حدث خطأ أثناء تسجيل الدخول'
        }), 500


@main.route('/api/auth/logout', methods=['POST'])
@api_login_required
def api_logout():
    """API: تسجيل الخروج"""
    current_user.is_online = False
    db.session.commit()
    logout_user()
    
    return jsonify({
        'success': True,
        'message': 'تم تسجيل الخروج بنجاح'
    })


@main.route('/api/auth/me', methods=['GET'])
@api_login_required
def api_get_current_user():
    """API: جلب معلومات المستخدم الحالي"""
    return jsonify({
        'success': True,
        'user': {
            'id': current_user.id,
            'username': current_user.username,
            'email': current_user.email,
            'preferred_language': current_user.preferred_language,
            'is_online': current_user.is_online,
            'created_at': current_user.created_at.isoformat() if current_user.created_at else None
        }
    })


@main.route('/api/auth/update_profile', methods=['PUT'])
@api_login_required
def api_update_profile():
    """API: تحديث الملف الشخصي"""
    data = request.get_json(silent=True) or {}
    
    if not data:
        return jsonify({
            'success': False,
            'error': 'invalid_request',
            'message': 'البيانات مطلوبة بصيغة JSON'
        }), 400
    
    # تحديث اللغة المفضلة
    if 'preferred_language' in data:
        new_language = data['preferred_language']
        if new_language in Config.SUPPORTED_LANGUAGES:
            current_user.preferred_language = new_language
        else:
            return jsonify({
                'success': False,
                'error': 'invalid_language',
                'message': 'اللغة غير مدعومة'
            }), 400
    
    # تحديث البريد الإلكتروني
    if 'email' in data:
        new_email = data['email'].strip()
        if '@' not in new_email:
            return jsonify({
                'success': False,
                'error': 'invalid_email',
                'message': 'البريد الإلكتروني غير صالح'
            }), 400
        
        existing_user = User.query.filter_by(email=new_email).first()
        if existing_user and existing_user.id != current_user.id:
            return jsonify({
                'success': False,
                'error': 'email_exists',
                'message': 'البريد الإلكتروني مستخدم بالفعل'
            }), 400
        
        current_user.email = new_email
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'تم تحديث الملف الشخصي',
        'user': {
            'id': current_user.id,
            'username': current_user.username,
            'email': current_user.email,
            'preferred_language': current_user.preferred_language
        }
    })


@main.route('/api/auth/change_password', methods=['POST'])
@api_login_required
def api_change_password():
    """API: تغيير كلمة المرور"""
    data = request.get_json(silent=True) or {}
    
    if not data:
        return jsonify({
            'success': False,
            'error': 'invalid_request',
            'message': 'البيانات مطلوبة بصيغة JSON'
        }), 400
    
    current_password = data.get('current_password', '')
    new_password = data.get('new_password', '')
    confirm_password = data.get('confirm_password', '')
    
    if not current_user.check_password(current_password):
        return jsonify({
            'success': False,
            'error': 'invalid_password',
            'message': 'كلمة المرور الحالية غير صحيحة'
        }), 400
    
    if len(new_password) < 6:
        return jsonify({
            'success': False,
            'error': 'weak_password',
            'message': 'كلمة المرور يجب أن تكون 6 أحرف على الأقل'
        }), 400
    
    if new_password != confirm_password:
        return jsonify({
            'success': False,
            'error': 'password_mismatch',
            'message': 'كلمتا المرور غير متطابقتين'
        }), 400
    
    current_user.set_password(new_password)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'تم تغيير كلمة المرور بنجاح'
    })


# ==================== API Users ====================

@main.route('/api/users/<int:user_id>', methods=['GET'])
@api_login_required
def api_get_user(user_id):
    """API: جلب معلومات مستخدم معين"""
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({
            'success': False,
            'error': 'not_found',
            'message': 'المستخدم غير موجود'
        }), 404
    
    return jsonify({
        'success': True,
        'user': {
            'id': user.id,
            'username': user.username,
            'preferred_language': user.preferred_language,
            'is_online': user.is_online
        }
    })


@main.route('/api/users/online', methods=['GET'])
@api_login_required
def api_get_online_users():
    """API: جلب المستخدمين المتصلين"""
    users = User.query.filter(
        User.id != current_user.id,
        User.is_online == True
    ).all()
    
    return jsonify({
        'success': True,
        'count': len(users),
        'users': [{
            'id': u.id,
            'username': u.username,
            'preferred_language': u.preferred_language
        } for u in users]
    })


# ==================== API Messages ====================

@main.route('/api/messages/all', methods=['GET'])
@api_login_required
def api_get_all_messages():
    """API: جلب جميع رسائل المستخدم الحالي"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    
    messages = Message.query.filter(
        (Message.sender_id == current_user.id) | 
        (Message.receiver_id == current_user.id)
    ).filter_by(is_deleted=False).order_by(
        Message.timestamp.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'success': True,
        'total': messages.total,
        'page': messages.page,
        'pages': messages.pages,
        'per_page': per_page,
        'messages': [msg.to_dict() for msg in messages.items]
    })


@main.route('/api/messages/conversation/<int:user_id>', methods=['GET'])
@api_login_required
def api_get_conversation(user_id):
    """API: جلب رسائل المحادثة مع مستخدم معين"""
    other_user = User.query.get(user_id)
    
    if not other_user:
        return jsonify({
            'success': False,
            'error': 'not_found',
            'message': 'المستخدم غير موجود'
        }), 404
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    
    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
    ).filter_by(is_deleted=False).order_by(
        Message.timestamp.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    # تحديث الرسائل كمقروءة
    Message.query.filter_by(
        sender_id=user_id,
        receiver_id=current_user.id,
        is_read=False
    ).update({Message.is_read: True}, synchronize_session=False)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'other_user': {
            'id': other_user.id,
            'username': other_user.username,
            'is_online': other_user.is_online,
            'preferred_language': other_user.preferred_language
        },
        'total': messages.total,
        'page': messages.page,
        'pages': messages.pages,
        'per_page': per_page,
        'messages': [msg.to_dict() for msg in messages.items]
    })


@main.route('/api/messages/send', methods=['POST'])
@api_login_required
def api_send_message():
    """API: إرسال رسالة جديدة"""
    data = request.get_json(silent=True) or {}
    
    if not data:
        return jsonify({
            'success': False,
            'error': 'invalid_request',
            'message': 'البيانات مطلوبة بصيغة JSON'
        }), 400
    
    receiver_id = data.get('receiver_id')
    content = data.get('content', '').strip()
    message_type = data.get('message_type', 'text')
    file_path = data.get('file_path')
    extracted_text = data.get('extracted_text')
    audio_duration = data.get('audio_duration')
    
    if not receiver_id:
        return jsonify({
            'success': False,
            'error': 'missing_receiver',
            'message': 'يجب تحديد المستقبل'
        }), 400
    
    receiver = User.query.get(receiver_id)
    if not receiver:
        return jsonify({
            'success': False,
            'error': 'receiver_not_found',
            'message': 'المستقبل غير موجود'
        }), 404
    
    if message_type in ['image', 'voice'] and not file_path:
        return jsonify({
            'success': False,
            'error': 'missing_file_path',
            'message': 'مسار الملف مطلوب للصور والصوت'
        }), 400

    if message_type in ['text', 'emoji'] and not content:
        return jsonify({
            'success': False,
            'error': 'empty_content',
            'message': 'محتوى الرسالة مطلوب'
        }), 400
    
    translated_audio_path = None

    # تحديد النص المصدر للترجمة حسب نوع الرسالة
    source_text = content
    if message_type == 'image':
        source_text = (extracted_text or '').strip()
    elif message_type == 'voice':
        if not extracted_text and file_path:
            voice_result = extract_text_from_audio(file_path, language=current_user.preferred_language)
            extracted_text = voice_result.get('text') if isinstance(voice_result, dict) else None
        source_text = (extracted_text or '').strip()

    translation_result = {
        'translated': None,
        'source_lang': current_user.preferred_language,
        'target_lang': receiver.preferred_language,
        'was_translated': False,
    }
    if source_text:
        translation_result = translate_message_for_receiver(
            message_text=source_text,
            sender_language=current_user.preferred_language,
            receiver_language=receiver.preferred_language,
        )

    if message_type == 'voice' and translation_result.get('translated'):
        translated_audio_path = generate_tts_audio_from_text(
            translation_result['translated'],
            translation_result.get('target_lang') or receiver.preferred_language,
        )

    original_content = content
    if message_type == 'image':
        original_content = extracted_text or '📷 صورة'
    elif message_type == 'voice':
        original_content = extracted_text or '🎤 رسالة صوتية'
    
    # إنشاء الرسالة
    message = Message(
        sender_id=current_user.id,
        receiver_id=receiver_id,
        original_content=original_content,
        translated_content=translation_result['translated'],
        original_language=translation_result['source_lang'],
        translated_language=translation_result['target_lang'],
        was_translated=translation_result['was_translated'],
        message_type=message_type,
        file_path=file_path,
        extracted_text=extracted_text,
        audio_duration=audio_duration,
        translated_audio_path=translated_audio_path,
    )
    
    db.session.add(message)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': message.to_dict()
    }), 201


@main.route('/api/messages/<int:message_id>', methods=['GET'])
@api_login_required
def api_get_message(message_id):
    """API: جلب رسالة معينة"""
    message = Message.query.get(message_id)
    
    if not message:
        return jsonify({
            'success': False,
            'error': 'not_found',
            'message': 'الرسالة غير موجودة'
        }), 404
    
    # التحقق من أن المستخدم طرف في المحادثة
    if message.sender_id != current_user.id and message.receiver_id != current_user.id:
        return jsonify({
            'success': False,
            'error': 'forbidden',
            'message': 'لا يمكنك الوصول إلى هذه الرسالة'
        }), 403
    
    return jsonify({
        'success': True,
        'message': message.to_dict()
    })


@main.route('/api/messages/mark_read', methods=['POST'])
@api_login_required
def api_mark_messages_read():
    """API: تحديد رسائل كمقروءة"""
    data = request.get_json(silent=True) or {}
    
    if not data:
        return jsonify({
            'success': False,
            'error': 'invalid_request',
            'message': 'البيانات مطلوبة بصيغة JSON'
        }), 400
    
    message_ids = data.get('message_ids', [])
    sender_id = data.get('sender_id')
    
    if message_ids:
        # تحديد رسائل محددة
        Message.query.filter(
            Message.id.in_(message_ids),
            Message.receiver_id == current_user.id
        ).update({Message.is_read: True}, synchronize_session=False)
    elif sender_id:
        # تحديد كل رسائل مرسل معين
        Message.query.filter_by(
            sender_id=sender_id,
            receiver_id=current_user.id,
            is_read=False
        ).update({Message.is_read: True}, synchronize_session=False)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'تم تحديث الرسائل'
    })


# ==================== API Search ====================

@main.route('/api/search/messages', methods=['GET'])
@api_login_required
def api_search_messages():
    """API: البحث في جميع الرسائل"""
    query = request.args.get('q', '').strip()
    user_id = request.args.get('user_id', type=int)
    
    if not query or len(query) < 2:
        return jsonify({
            'success': False,
            'error': 'invalid_query',
            'message': 'يجب أن يكون البحث حرفين على الأقل'
        }), 400
    
    if user_id:
        # البحث في محادثة معينة
        messages = search_messages(current_user.id, user_id, query)
    else:
        # البحث في جميع الرسائل
        messages = Message.query.filter(
            (Message.sender_id == current_user.id) | 
            (Message.receiver_id == current_user.id)
        ).filter(
            (Message.original_content.contains(query)) |
            (Message.translated_content.contains(query))
        ).filter_by(is_deleted=False).order_by(
            Message.timestamp.desc()
        ).limit(100).all()
    
    return jsonify({
        'success': True,
        'query': query,
        'count': len(messages),
        'messages': [msg.to_dict() for msg in messages]
    })


# ==================== API Statistics ====================

@main.route('/api/stats', methods=['GET'])
@api_login_required
def api_get_stats():
    """API: إحصائيات المستخدم"""
    sent_count = Message.query.filter_by(
        sender_id=current_user.id,
        is_deleted=False
    ).count()
    
    received_count = Message.query.filter_by(
        receiver_id=current_user.id,
        is_deleted=False
    ).count()
    
    unread_count = Message.query.filter_by(
        receiver_id=current_user.id,
        is_read=False,
        is_deleted=False
    ).count()
    
    notifications_count = Notification.query.filter_by(
        user_id=current_user.id,
        is_read=False
    ).count()
    
    contacts = User.query.filter(User.id != current_user.id).count()
    
    return jsonify({
        'success': True,
        'stats': {
            'messages_sent': sent_count,
            'messages_received': received_count,
            'unread_messages': unread_count,
            'unread_notifications': notifications_count,
            'contacts_count': contacts
        }
    })


# ==================== API Languages ====================

@main.route('/api/languages', methods=['GET'])
def api_get_languages():
    """API: جلب اللغات المدعومة"""
    return jsonify({
        'success': True,
        'languages': [
            {'code': code, 'name': name}
            for code, name in Config.SUPPORTED_LANGUAGES.items()
        ]
    })


@main.route('/api/translate', methods=['POST'])
@api_login_required
def api_translate_text():
    """API: ترجمة نص"""
    data = request.get_json(silent=True) or {}
    
    if not data:
        return jsonify({
            'success': False,
            'error': 'invalid_request',
            'message': 'البيانات مطلوبة بصيغة JSON'
        }), 400
    
    text = data.get('text', '').strip()
    source_lang = data.get('source_lang', 'auto')
    target_lang = data.get('target_lang', current_user.preferred_language)
    
    if not text:
        return jsonify({
            'success': False,
            'error': 'empty_text',
            'message': 'النص مطلوب'
        }), 400
    
    translated = translate_text(text, source_lang, target_lang)
    
    return jsonify({
        'success': True,
        'original': text,
        'translated': translated,
        'translated_text': translated,
        'source_lang': source_lang,
        'target_lang': target_lang
    })
