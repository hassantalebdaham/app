"""
الإضافات المشتركة
Shared Extensions - لتجنب الاستيراد الدائري
"""
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO
from flask_login import LoginManager

# قاعدة البيانات
db = SQLAlchemy()

# مدير الاتصال الفوري
socketio = SocketIO()

# مدير تسجيل الدخول
login_manager = LoginManager()
