"""
نقطة بداية التطبيق
Application Entry Point
"""
from app import create_app, socketio

app = create_app()

if __name__ == '__main__':
    print("=" * 50)
    print("  تطبيق المحادثة الذكية مع الترجمة الفورية")
    print("  Smart Chat App with Auto Translation")
    print("=" * 50)
    print("\n🚀 الخادم يعمل على: http://0.0.0.0:5005")
    print("📱 للوصول من الجوال: http://192.168.1.101:5005")
    print("📝 اضغط Ctrl+C للإيقاف\n")
    
    # تشغيل الخادم - تعطيل debug و use_reloader لتجنب خطأ WinError 10048
    socketio.run(app, debug=False, use_reloader=False, host='0.0.0.0', port=5005)
