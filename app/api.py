"""
REST API للتطبيق - متوافق مع الواجهة الأمامية React
REST API for React Frontend
"""
from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
from datetime import datetime, timedelta
import jwt

from .extensions import db
from .models import User
from .utils import translate_text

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

@api.route('/login', methods=['POST'])
def login():
    """
    تسجيل الدخول
    POST /login
    Body: { "email": "", "password": "" }
    """
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400
    
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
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


@api.route('/register', methods=['POST'])
def register():
    """
    تسجيل مستخدم جديد
    POST /register
    Body: { "email": "", "password": "" }
    """
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400
    
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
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
        preferred_language='en'
    )
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Registration successful',
        'user': {
            'id': user.id,
            'email': user.email,
            'username': user.username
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
    data = request.get_json()
    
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
