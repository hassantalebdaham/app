"""
مسارات التطبيق الرئيسية
Application Routes (Views)
"""
import os
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, send_from_directory
from flask_login import login_user, logout_user, login_required, current_user
from .extensions import db
from .models import User, Message, Conversation, Notification
from .utils import (
    translate_message_for_receiver, save_uploaded_file, extract_text_from_image,
    allowed_file, get_audio_duration, search_messages, UPLOAD_FOLDER,
    add_translated_text_to_image, translate_text
)
from config import Config

main = Blueprint('main', __name__)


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
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        preferred_language = request.form.get('preferred_language', 'ar')
        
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
        db.session.commit()
        
        flash('تم إنشاء الحساب بنجاح! يمكنك الآن تسجيل الدخول', 'success')
        return redirect(url_for('main.login'))
    
    return render_template('register.html', languages=Config.SUPPORTED_LANGUAGES)


@main.route('/login', methods=['GET', 'POST'])
def login():
    """صفحة تسجيل الدخول"""
    if current_user.is_authenticated:
        return redirect(url_for('main.chat'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user, remember=bool(remember))
            user.is_online = True
            db.session.commit()
            
            flash(f'مرحباً {user.username}!', 'success')
            
            next_page = request.args.get('next')
            return redirect(next_page if next_page else url_for('main.chat'))
        else:
            flash('اسم المستخدم أو كلمة المرور غير صحيحة', 'danger')
    
    return render_template('login.html')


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
@login_required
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
    data = request.get_json()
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

@main.route('/uploads/<path:filename>')
@login_required
def uploaded_file(filename):
    """خدمة الملفات المرفوعة"""
    return send_from_directory(UPLOAD_FOLDER, filename)


@main.route('/api/upload/image', methods=['POST'])
@login_required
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
        # استخراج النص من الصورة
        extracted_text = extract_text_from_image(file_path)
        
        return jsonify({
            'success': True,
            'file_path': file_path,
            'extracted_text': extracted_text
        })
    
    return jsonify({'success': False, 'message': 'فشل في رفع الصورة'}), 500


@main.route('/api/upload/audio', methods=['POST'])
@login_required
def upload_audio():
    """رفع ملف صوتي"""
    if 'audio' not in request.files:
        return jsonify({'success': False, 'message': 'لم يتم إرسال ملف صوتي'}), 400
    
    file = request.files['audio']
    
    if file.filename == '':
        return jsonify({'success': False, 'message': 'لم يتم اختيار ملف'}), 400
    
    file_path = save_uploaded_file(file, 'audio')
    
    if file_path:
        # الحصول على مدة الصوت
        duration = get_audio_duration(file_path)
        
        return jsonify({
            'success': True,
            'file_path': file_path,
            'duration': duration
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
    
    data = request.get_json()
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
    data = request.get_json()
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
