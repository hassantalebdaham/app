"""
إعدادات التطبيق
Application Configuration
"""
import os

class Config:
    # المفتاح السري للجلسات - يجب تغييره في الإنتاج
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-change-in-production'
    
    # إعدادات قاعدة البيانات SQLite
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///chat_app.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # إعدادات رفع الملفات
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB حد أقصى
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'instance', 'uploads')
    
    # اللغات المدعومة في التطبيق
    SUPPORTED_LANGUAGES = {
        'ar': 'العربية',
        'en': 'English',
        'fr': 'Français',
        'es': 'Español',
        'de': 'Deutsch',
        'tr': 'Türkçe',
        'zh-CN': '中文',
        'ja': '日本語',
        'ko': '한국어',
        'ru': 'Русский'
    }
    
    # اللغة الافتراضية
    DEFAULT_LANGUAGE = 'ar'
