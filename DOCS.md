# 📱 تطبيق المحادثة الذكية مع الترجمة الفورية

## Smart Messaging Application with Automatic Translation

---

## 📋 فهرس المحتويات

1. [نظرة عامة](#نظرة-عامة)
2. [المميزات الرئيسية](#المميزات-الرئيسية)
3. [هيكلية المشروع](#هيكلية-المشروع)
4. [المتطلبات التقنية](#المتطلبات-التقنية)
5. [التثبيت والتشغيل](#التثبيت-والتشغيل)
6. [شرح قاعدة البيانات](#شرح-قاعدة-البيانات)
7. [شرح الكود التفصيلي](#شرح-الكود-التفصيلي)
8. [واجهة برمجة التطبيقات (API)](#واجهة-برمجة-التطبيقات-api)
9. [الأخطاء الشائعة وحلولها](#الأخطاء-الشائعة-وحلولها)
10. [التطوير المستقبلي](#التطوير-المستقبلي)

---

## 🌟 نظرة عامة

### وصف المشروع

تطبيق محادثة ذكي يتيح للمستخدمين التواصل الفوري مع بعضهم البعض بلغات مختلفة. يقوم التطبيق بترجمة الرسائل تلقائياً إلى اللغة المفضلة للمستقبل باستخدام تقنيات الذكاء الاصطناعي.

### الفكرة الأساسية

- **المستخدم أ** يتحدث العربية ويختارها كلغة مفضلة
- **المستخدم ب** يتحدث الإنجليزية ويختارها كلغة مفضلة
- عندما يرسل **المستخدم أ** رسالة بالعربية → يستلمها **المستخدم ب** مترجمة للإنجليزية تلقائياً
- والعكس صحيح

### التقنيات المستخدمة

| التقنية | الوصف |
|---------|-------|
| **Flask** | إطار العمل الخلفي (Backend Framework) |
| **Flask-SocketIO** | الاتصال الفوري (Real-time Communication) |
| **Flask-SQLAlchemy** | إدارة قاعدة البيانات (ORM) |
| **Flask-Login** | إدارة جلسات المستخدمين |
| **deep-translator** | مكتبة الترجمة المجانية |
| **langdetect** | اكتشاف لغة النص تلقائياً |
| **SQLite** | قاعدة البيانات |
| **Bootstrap 5 RTL** | تصميم الواجهة |

---

## ✨ المميزات الرئيسية

### 1. نظام المستخدمين
- ✅ تسجيل حساب جديد مع اختيار اللغة المفضلة
- ✅ تسجيل الدخول والخروج
- ✅ تغيير اللغة المفضلة من الإعدادات
- ✅ عرض حالة الاتصال (متصل/غير متصل)

### 2. الدردشة الفورية
- ✅ إرسال واستلام الرسائل في الوقت الفعلي
- ✅ مؤشر "يكتب..." عند الطرف الآخر
- ✅ علامات القراءة (✓ مرسل، ✓✓ مقروء)
- ✅ حفظ تاريخ المحادثات

### 3. الترجمة الذكية
- ✅ اكتشاف لغة الرسالة تلقائياً
- ✅ ترجمة فورية إلى لغة المستقبل
- ✅ عرض النص الأصلي مع الترجمة
- ✅ دعم 10+ لغات

### 4. اللغات المدعومة

| الرمز | اللغة |
|-------|-------|
| ar | العربية |
| en | English |
| fr | Français |
| es | Español |
| de | Deutsch |
| tr | Türkçe |
| zh-CN | 中文 |
| ja | 日本語 |
| ko | 한국어 |
| ru | Русский |

---

## 📁 هيكلية المشروع

```
chating/
├── app/
│   ├── __init__.py          # تهيئة التطبيق (Application Factory)
│   ├── extensions.py         # الإضافات المشتركة (db, socketio, login_manager)
│   ├── models.py             # نماذج قاعدة البيانات (User, Message, Conversation)
│   ├── routes.py             # مسارات HTTP (login, register, chat)
│   ├── events.py             # أحداث SocketIO (send_message, typing, etc.)
│   ├── utils.py              # خدمة الترجمة
│   ├── static/
│   │   └── css/
│   │       └── style.css     # أنماط CSS
│   └── templates/
│       ├── base.html         # القالب الأساسي
│       ├── login.html        # صفحة تسجيل الدخول
│       ├── register.html     # صفحة التسجيل
│       └── chat.html         # صفحة الدردشة
├── config.py                 # إعدادات التطبيق
├── run.py                    # نقطة بداية التشغيل
├── requirements.txt          # المكتبات المطلوبة
└── DOCS.md                   # هذا الملف (التوثيق)
```

---

## 🛠 المتطلبات التقنية

### متطلبات النظام
- Python 3.8 أو أحدث
- pip (مدير حزم Python)
- متصفح حديث (Chrome, Firefox, Edge)

### المكتبات المطلوبة

```txt
Flask==3.0.0
Flask-SocketIO==5.3.6
Flask-SQLAlchemy==3.1.1
Flask-Login==0.6.3
python-socketio==5.10.0
eventlet==0.34.2
deep-translator==1.11.4
langdetect==1.0.9
Werkzeug==3.0.1
```

---

## 🚀 التثبيت والتشغيل

### الخطوة 1: إنشاء بيئة افتراضية

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### الخطوة 2: تثبيت المكتبات

```bash
pip install -r requirements.txt
```

### الخطوة 3: تشغيل التطبيق

```bash
python run.py
```

### الخطوة 4: فتح التطبيق

افتح المتصفح واذهب إلى:
```
http://127.0.0.1:5000
```

---

## 🗄 شرح قاعدة البيانات

### جدول المستخدمين (users)

| العمود | النوع | الوصف |
|--------|------|-------|
| id | Integer | المعرف الفريد (Primary Key) |
| username | String(80) | اسم المستخدم (فريد) |
| email | String(120) | البريد الإلكتروني (فريد) |
| password_hash | String(256) | كلمة المرور المشفرة |
| preferred_language | String(10) | رمز اللغة المفضلة (ar, en, etc.) |
| is_online | Boolean | حالة الاتصال |
| created_at | DateTime | تاريخ إنشاء الحساب |
| last_seen | DateTime | آخر ظهور |

### جدول الرسائل (messages)

| العمود | النوع | الوصف |
|--------|------|-------|
| id | Integer | المعرف الفريد |
| sender_id | Integer | معرف المرسل (Foreign Key → users) |
| receiver_id | Integer | معرف المستقبل (Foreign Key → users) |
| original_content | Text | النص الأصلي للرسالة |
| original_language | String(10) | لغة النص الأصلي |
| translated_content | Text | النص المترجم |
| translated_language | String(10) | اللغة المترجم إليها |
| is_read | Boolean | هل تمت القراءة؟ |
| timestamp | DateTime | وقت الإرسال |

### مخطط العلاقات (ERD)

```
┌─────────────┐       ┌─────────────┐
│    User     │       │   Message   │
├─────────────┤       ├─────────────┤
│ id (PK)     │──┐    │ id (PK)     │
│ username    │  │    │ sender_id   │──┐
│ email       │  └────│ receiver_id │──┘
│ password    │       │ original    │
│ language    │       │ translated  │
│ is_online   │       │ timestamp   │
└─────────────┘       └─────────────┘
```

---

## 📝 شرح الكود التفصيلي

### 1. تهيئة التطبيق (`app/__init__.py`)

```python
def create_app(config_class=Config):
    """
    نمط Application Factory
    يسمح بإنشاء نسخ متعددة من التطبيق (للاختبار مثلاً)
    """
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # تهيئة الإضافات
    db.init_app(app)           # قاعدة البيانات
    socketio.init_app(app)     # الاتصال الفوري
    login_manager.init_app(app) # إدارة الجلسات
    
    # تسجيل المسارات
    from .routes import main
    app.register_blueprint(main)
    
    # استيراد أحداث SocketIO
    from . import events
    
    return app
```

### 2. خدمة الترجمة (`app/utils.py`)

```python
def translate_message_for_receiver(message_text, sender_language, receiver_language):
    """
    الوظيفة الرئيسية للترجمة
    
    المدخلات:
    - message_text: نص الرسالة
    - sender_language: لغة المرسل
    - receiver_language: لغة المستقبل المفضلة
    
    المخرجات:
    - قاموس يحتوي على النص الأصلي والمترجم
    """
    # إذا كانت اللغتان متطابقتين، لا حاجة للترجمة
    if sender_language == receiver_language:
        return {
            'original': message_text,
            'translated': message_text,
            'was_translated': False
        }
    
    # إجراء الترجمة باستخدام deep-translator
    translation = GoogleTranslator(source='auto', target=receiver_language).translate(message_text)
    
    return {
        'original': message_text,
        'translated': translation,
        'was_translated': True
    }
```

### 3. حدث إرسال الرسالة (`app/events.py`)

```python
@socketio.on('send_message')
def handle_send_message(data):
    """
    المنطق الرئيسي لإرسال الرسائل:
    
    1. استلام الرسالة من المرسل
    2. جلب لغة المستقبل من قاعدة البيانات
    3. ترجمة الرسالة
    4. حفظ الرسالة (الأصل + الترجمة)
    5. إرسال للمستقبل عبر WebSocket
    """
    receiver = User.query.get(data['receiver_id'])
    
    # الترجمة الذكية
    translation_result = translate_message_for_receiver(
        message_text=data['message'],
        sender_language=current_user.preferred_language,
        receiver_language=receiver.preferred_language
    )
    
    # حفظ في قاعدة البيانات
    message = Message(
        sender_id=current_user.id,
        receiver_id=receiver.id,
        original_content=data['message'],
        translated_content=translation_result['translated']
    )
    db.session.add(message)
    db.session.commit()
    
    # إرسال للمستقبل
    emit('new_message', message_data, room=room)
```

### 4. كود JavaScript للعميل

```javascript
// الاتصال بالخادم
const socket = io();

// استلام رسالة جديدة
socket.on('new_message', function(data) {
    // إضافة الرسالة للمحادثة
    addMessageToChat(data, 'received');
});

// إرسال رسالة
function sendMessage(receiverId, message) {
    socket.emit('send_message', {
        receiver_id: receiverId,
        message: message
    });
}
```

---

## 🔌 واجهة برمجة التطبيقات (API)

### مسارات HTTP

| المسار | الطريقة | الوصف |
|--------|---------|-------|
| `/` | GET | الصفحة الرئيسية |
| `/register` | GET, POST | التسجيل |
| `/login` | GET, POST | تسجيل الدخول |
| `/logout` | GET | تسجيل الخروج |
| `/chat` | GET | قائمة المحادثات |
| `/chat/<user_id>` | GET | محادثة مع مستخدم |
| `/api/users` | GET | قائمة المستخدمين (JSON) |
| `/api/messages/<user_id>` | GET | رسائل المحادثة (JSON) |
| `/api/update_language` | POST | تحديث اللغة المفضلة |

### أحداث SocketIO

| الحدث | الاتجاه | الوصف |
|-------|---------|-------|
| `connect` | Client → Server | اتصال جديد |
| `disconnect` | Client → Server | قطع الاتصال |
| `join_chat` | Client → Server | انضمام لمحادثة |
| `send_message` | Client → Server | إرسال رسالة |
| `new_message` | Server → Client | رسالة جديدة |
| `typing` | Client → Server | مؤشر الكتابة |
| `user_online` | Server → Client | مستخدم متصل |
| `user_offline` | Server → Client | مستخدم غير متصل |

---

## ⚠️ الأخطاء الشائعة وحلولها

### 1. خطأ: ModuleNotFoundError

```
ModuleNotFoundError: No module named 'flask_socketio'
```

**الحل:**
```bash
pip install flask-socketio
```

### 2. خطأ: الترجمة بطيئة

**السبب:** المكتبة المجانية تستخدم API محدود السرعة

**الحل:**
- هذا طبيعي للمكتبات المجانية
- يمكن تخزين الترجمات المكررة (Caching)
- في الإنتاج، استخدم API مدفوع

### 3. خطأ: قاعدة البيانات لا تُنشأ

**الحل:**
```python
# في run.py أو Python shell
from app import create_app, db
app = create_app()
with app.app_context():
    db.create_all()
```

### 4. خطأ: WebSocket لا يعمل

**السبب:** قد يكون هناك Proxy يمنع WebSocket

**الحل:**
- تأكد من تثبيت `eventlet`
- استخدم `socketio.run(app)` وليس `app.run()`

---

## 🔮 التطوير المستقبلي

### تحسينات مقترحة

1. **المجموعات (Group Chat)**
   - إنشاء غرف دردشة جماعية
   - ترجمة لكل مشارك بلغته

2. **الوسائط المتعددة**
   - إرسال الصور
   - إرسال الملفات الصوتية

3. **الإشعارات**
   - إشعارات الويب (Push Notifications)
   - إشعارات البريد الإلكتروني

4. **تحسين الترجمة**
   - استخدام OpenAI GPT لترجمة أدق
   - تخزين الترجمات (Caching)

5. **الأمان**
   - تشفير الرسائل (End-to-End Encryption)
   - التحقق بخطوتين (2FA)

6. **تطبيق موبايل**
   - تطوير تطبيق Android/iOS
   - أو استخدام PWA

---

## 👨‍💻 معلومات المطور

- **اسم المشروع:** تطبيق المحادثة الذكية مع الترجمة الفورية
- **النوع:** مشروع تخرج
- **التاريخ:** يناير 2026
- **الإطار:** Flask (Python)

---

## 📄 الترخيص

هذا المشروع للأغراض التعليمية.

---

**شكراً لاستخدامك تطبيق المحادثة الذكية! 💬🌍**
