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
    print("\n🚀 الخادم يعمل على: http://127.0.0.1:5000")
    print("📝 اضغط Ctrl+C للإيقاف\n")
    
    # تشغيل الخادم مع دعم WebSocket
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
