"""
نماذج قاعدة البيانات
Database Models
"""
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from .extensions import db, login_manager


class User(UserMixin, db.Model):
    """
    نموذج المستخدم
    يحتوي على معلومات المستخدم واللغة المفضلة
    """
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    preferred_language = db.Column(db.String(10), default='en', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_online = db.Column(db.Boolean, default=False)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    
    # العلاقات
    sent_messages = db.relationship('Message', foreign_keys='Message.sender_id', backref='sender', lazy='dynamic')
    received_messages = db.relationship('Message', foreign_keys='Message.receiver_id', backref='receiver', lazy='dynamic')
    
    def set_password(self, password):
        """تشفير كلمة المرور"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """التحقق من كلمة المرور"""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


class Message(db.Model):
    """
    نموذج الرسالة
    يحتوي على النص الأصلي والمترجم
    """
    __tablename__ = 'messages'
    
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    receiver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # نوع الرسالة: text, image, voice, emoji
    message_type = db.Column(db.String(20), default='text', nullable=False)
    
    # النص الأصلي المرسل
    original_content = db.Column(db.Text, nullable=False)
    # اللغة الأصلية للرسالة
    original_language = db.Column(db.String(10), nullable=True)
    
    # النص المترجم (إذا تمت الترجمة)
    translated_content = db.Column(db.Text, nullable=True)
    # اللغة المترجم إليها
    translated_language = db.Column(db.String(10), nullable=True)
    
    # مسار الملف (للصور والصوت)
    file_path = db.Column(db.String(500), nullable=True)
    # النص المستخرج من الصورة (OCR)
    extracted_text = db.Column(db.Text, nullable=True)
    # مدة الصوت بالثواني
    audio_duration = db.Column(db.Float, nullable=True)
    # مسار الصوت المترجم (TTS)
    translated_audio_path = db.Column(db.String(500), nullable=True)
    
    # هل تمت قراءة الرسالة؟
    is_read = db.Column(db.Boolean, default=False)
    # هل تم حذف الرسالة؟
    is_deleted = db.Column(db.Boolean, default=False)
    # هل تم تعديل الرسالة؟
    is_edited = db.Column(db.Boolean, default=False)
    # وقت التعديل
    edited_at = db.Column(db.DateTime, nullable=True)
    
    # وقت الإرسال
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f'<Message {self.id}: {self.sender_id} -> {self.receiver_id}>'
    
    def to_dict(self):
        """تحويل الرسالة إلى قاموس للإرسال عبر SocketIO"""
        return {
            'id': self.id,
            'sender_id': self.sender_id,
            'sender_username': self.sender.username if self.sender else None,
            'receiver_id': self.receiver_id,
            'message_type': self.message_type,
            'original_content': self.original_content,
            'translated_content': self.translated_content,
            'file_path': self.file_path,
            'extracted_text': self.extracted_text,
            'audio_duration': self.audio_duration,
            'translated_audio_path': self.translated_audio_path,
            'timestamp': self.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'timestamp_display': self.timestamp.strftime('%H:%M'),
            'is_read': self.is_read,
            'is_deleted': self.is_deleted,
            'is_edited': self.is_edited,
            'edited_at': self.edited_at.strftime('%Y-%m-%d %H:%M:%S') if self.edited_at else None
        }


class Notification(db.Model):
    """
    نموذج الإشعارات
    """
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    type = db.Column(db.String(50), nullable=False)  # message, mention, etc.
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=True)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    related_message_id = db.Column(db.Integer, db.ForeignKey('messages.id'), nullable=True)
    
    user = db.relationship('User', backref='notifications')
    
    def to_dict(self):
        return {
            'id': self.id,
            'type': self.type,
            'title': self.title,
            'content': self.content,
            'is_read': self.is_read,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }


class Conversation(db.Model):
    """
    نموذج المحادثة
    لتتبع المحادثات بين المستخدمين
    """
    __tablename__ = 'conversations'
    
    id = db.Column(db.Integer, primary_key=True)
    user1_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user2_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    last_message_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # العلاقات
    user1 = db.relationship('User', foreign_keys=[user1_id])
    user2 = db.relationship('User', foreign_keys=[user2_id])
    
    def __repr__(self):
        return f'<Conversation {self.user1_id} <-> {self.user2_id}>'


@login_manager.user_loader
def load_user(user_id):
    """تحميل المستخدم من قاعدة البيانات"""
    try:
        uid = int(user_id)
    except (TypeError, ValueError):
        return None

    return User.query.filter_by(id=uid).first()
