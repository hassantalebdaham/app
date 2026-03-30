"""
تهيئة تطبيق Flask
Flask Application Factory
"""
import logging
from logging import StreamHandler
from flask import Flask
from flask import jsonify, request, session, redirect, url_for
from flask_cors import CORS
from sqlalchemy import inspect, text
from werkzeug.exceptions import HTTPException
from .extensions import db, socketio, login_manager
from config import Config


def ensure_preferred_language_column(app):
    """Add users.preferred_language when upgrading an old database schema."""
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()

    if 'users' not in tables:
        return

    existing_columns = {column['name'] for column in inspector.get_columns('users')}
    if 'preferred_language' in existing_columns:
        return

    app.logger.warning('Detected missing users.preferred_language column; applying schema patch.')
    db.session.execute(
        text("ALTER TABLE users ADD COLUMN preferred_language VARCHAR(10) NOT NULL DEFAULT 'en'")
    )
    db.session.commit()
    app.logger.info('Schema patch applied: users.preferred_language added successfully.')


def ensure_translated_audio_column(app):
    """Add messages.translated_audio_path when upgrading older schemas."""
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()

    if 'messages' not in tables:
        return

    existing_columns = {column['name'] for column in inspector.get_columns('messages')}
    if 'translated_audio_path' in existing_columns:
        return

    app.logger.warning('Detected missing messages.translated_audio_path column; applying schema patch.')
    db.session.execute(
        text("ALTER TABLE messages ADD COLUMN translated_audio_path VARCHAR(500)")
    )
    db.session.commit()
    app.logger.info('Schema patch applied: messages.translated_audio_path added successfully.')


def create_app(config_class=Config):
    """
    إنشاء وتهيئة تطبيق Flask
    """
    app = Flask(__name__)
    app.config.from_object(config_class)
    # Ensure Flask session signing key is always set from one stable source.
    app.secret_key = app.config.get('SECRET_KEY')
    app.permanent_session_lifetime = app.config.get('PERMANENT_SESSION_LIFETIME')

    # إعداد logging للطباعة الفورية في التيرمينال
    if not app.logger.handlers:
        stream_handler = StreamHandler()
        stream_handler.setLevel(logging.INFO)
        app.logger.addHandler(stream_handler)
    app.logger.setLevel(logging.INFO)

    # تفعيل CORS لسماح آمن لواجهات localhost والموبايل أثناء التطوير.
    CORS(
        app,
        resources={r"/*": {"origins": app.config.get('CORS_ALLOWED_ORIGINS', [])}},
        supports_credentials=True,
    )
    
    # تهيئة الإضافات
    db.init_app(app)
    socketio.init_app(app, cors_allowed_origins='*')
    login_manager.init_app(app)
    
    # إعدادات تسجيل الدخول
    login_manager.login_view = 'main.login'
    login_manager.login_message = 'يرجى تسجيل الدخول للوصول إلى هذه الصفحة'
    login_manager.login_message_category = 'warning'

    @login_manager.unauthorized_handler
    def unauthorized():
        # Keep API behavior JSON-friendly and keep browser UX on redirect to login.
        if request.path.startswith('/api/'):
            return jsonify({'success': False, 'error': 'unauthorized'}), 401
        return redirect(url_for('main.login', next=request.full_path if request.query_string else request.path))
    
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
        ensure_preferred_language_column(app)
        ensure_translated_audio_column(app)

    @app.before_request
    def persist_session():
        # Keep authenticated sessions alive across navigation unless expired.
        session.permanent = True

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if isinstance(error, HTTPException):
            return error

        app.logger.exception('Unhandled server exception: %s', error)

        if request.path.startswith('/api/'):
            return jsonify({
                'success': False,
                'error': 'server_error',
                'message': 'حدث خطأ داخلي في الخادم'
            }), 500

        return 'Internal Server Error', 500
    
    return app
