"""
تهيئة تطبيق Flask
Flask Application Factory
"""
from flask import Flask
from flask_cors import CORS
from .extensions import db, socketio, login_manager
from config import Config


def create_app(config_class=Config):
    """
    إنشاء وتهيئة تطبيق Flask
    """
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # تفعيل CORS للسماح بطلبات React Frontend
    CORS(app, resources={
        r"/*": {
            "origins": ["http://localhost:3000", "http://127.0.0.1:3000"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    # تهيئة الإضافات
    db.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*")
    login_manager.init_app(app)
    
    # إعدادات تسجيل الدخول
    login_manager.login_view = 'main.login'
    login_manager.login_message = 'يرجى تسجيل الدخول للوصول إلى هذه الصفحة'
    login_manager.login_message_category = 'warning'
    
    # تسجيل المسارات (Blueprints)
    from .routes import main
    app.register_blueprint(main)
    
    # تسجيل API Blueprint
    from .api import api
    app.register_blueprint(api)
    
    # استيراد أحداث SocketIO
    from . import events
    
    # إنشاء جداول قاعدة البيانات
    with app.app_context():
        db.create_all()
    
    return app
