"""
أحداث SocketIO للدردشة الفورية
SocketIO Events for Real-time Chat
مع دعم تطبيق الموبايل
"""
from datetime import datetime
from flask import request
from flask_login import current_user
from flask_socketio import emit, join_room, leave_room
from .extensions import socketio, db
from .models import User, Message, Notification
from .utils import translate_message_for_receiver, extract_text_from_image, add_translated_text_to_image, translate_text, extract_text_from_audio, generate_tts_audio_from_text


# تخزين المستخدمين المتصلين (user_id -> session_id)
connected_users = {}

# تخزين عكسي لجلسات الموبايل (session_id -> user_id)
mobile_sessions = {}


def get_current_user_for_socket():
    """
    جلب المستخدم الحالي - يدعم الويب والموبايل
    للويب: يستخدم flask_login current_user
    للموبايل: يستخدم mobile_sessions
    """
    # أولاً جرب flask_login
    if current_user.is_authenticated:
        return current_user
    
    # ثانياً جرب mobile_sessions
    sid = request.sid
    if sid in mobile_sessions:
        user_id = mobile_sessions[sid]
        return User.query.get(user_id)
    
    return None


@socketio.on('join')
def handle_mobile_join(data):
    """
    حدث انضمام لتطبيق الموبايل
    يستقبل user_id ويسجل الجلسة
    """
    user_id = data.get('user_id')
    if not user_id:
        emit('error', {'message': 'user_id مطلوب'})
        return
    
    user = User.query.get(user_id)
    if not user:
        emit('error', {'message': 'المستخدم غير موجود'})
        return
    
    sid = request.sid
    
    # تخزين الجلسة
    mobile_sessions[sid] = user_id
    connected_users[user_id] = sid
    
    # تحديث حالة المستخدم
    user.is_online = True
    user.last_seen = datetime.utcnow()
    db.session.commit()
    
    # انضمام للغرفة الشخصية
    join_room(f'user_{user_id}')
    
    # إعلام الجميع
    emit('user_online', {
        'user_id': user_id,
        'username': user.username
    }, broadcast=True)
    
    # تأكيد الانضمام
    emit('joined', {
        'success': True,
        'user_id': user_id,
        'username': user.username
    })
    
    print(f"✓ [موبايل] المستخدم {user.username} متصل الآن")


@socketio.on('connect')
def handle_connect():
    """
    معالجة اتصال مستخدم جديد
    """
    if current_user.is_authenticated:
        # إضافة المستخدم للقائمة المتصلة
        connected_users[current_user.id] = request.sid
        
        # تحديث حالة المستخدم في قاعدة البيانات
        current_user.is_online = True
        current_user.last_seen = datetime.utcnow()
        db.session.commit()
        
        # انضمام المستخدم لغرفته الخاصة
        join_room(f'user_{current_user.id}')
        
        # إعلام جميع المستخدمين بأن هذا المستخدم متصل
        emit('user_online', {
            'user_id': current_user.id,
            'username': current_user.username
        }, broadcast=True)
        
        print(f"✓ المستخدم {current_user.username} متصل الآن")
    else:
        # للموبايل - انتظار حدث join
        print(f"⏳ جلسة جديدة {request.sid} - انتظار المصادقة")


@socketio.on('disconnect')
def handle_disconnect():
    """
    معالجة قطع اتصال المستخدم
    """
    sid = request.sid
    
    # التحقق من جلسة الموبايل أولاً
    if sid in mobile_sessions:
        user_id = mobile_sessions[sid]
        user = User.query.get(user_id)
        if user:
            user.is_online = False
            user.last_seen = datetime.utcnow()
            db.session.commit()
            
            emit('user_offline', {
                'user_id': user_id,
                'username': user.username
            }, broadcast=True)
            
            print(f"✗ [موبايل] المستخدم {user.username} غير متصل الآن")
        
        # تنظيف
        del mobile_sessions[sid]
        if user_id in connected_users:
            del connected_users[user_id]
        return
    
    # للويب
    if current_user.is_authenticated:
        # إزالة المستخدم من القائمة المتصلة
        if current_user.id in connected_users:
            del connected_users[current_user.id]
        
        # تحديث حالة المستخدم
        current_user.is_online = False
        current_user.last_seen = datetime.utcnow()
        db.session.commit()
        
        # إعلام جميع المستخدمين
        emit('user_offline', {
            'user_id': current_user.id,
            'username': current_user.username
        }, broadcast=True)
        
        print(f"✗ المستخدم {current_user.username} غير متصل الآن")


@socketio.on('join_chat')
def handle_join_chat(data):
    """
    انضمام لمحادثة مع مستخدم معين
    """
    sender = get_current_user_for_socket()
    if not sender:
        emit('error', {'message': 'غير مصادق'})
        return
        
    other_user_id = data.get('user_id')
    
    if other_user_id:
        # إنشاء معرف فريد للغرفة بين المستخدمين
        room = get_room_id(sender.id, other_user_id)
        join_room(room)
        
        print(f"المستخدم {sender.username} انضم للغرفة {room}")
        
        emit('joined_chat', {
            'room': room,
            'with_user': other_user_id
        })


@socketio.on('leave_chat')
def handle_leave_chat(data):
    """
    مغادرة المحادثة
    """
    sender = get_current_user_for_socket()
    if not sender:
        return
        
    other_user_id = data.get('user_id')
    
    if other_user_id:
        room = get_room_id(sender.id, other_user_id)
        leave_room(room)
        print(f"المستخدم {sender.username} غادر الغرفة {room}")


@socketio.on('send_message')
def handle_send_message(data):
    """
    معالجة إرسال رسالة جديدة
    هذا هو الحدث الرئيسي الذي يتم فيه:
    1. استلام الرسالة من المرسل
    2. ترجمتها إلى لغة المستقبل
    3. حفظها في قاعدة البيانات
    4. إرسالها للمستقبل
    """
    sender = get_current_user_for_socket()
    if not sender:
        emit('error', {'message': 'غير مصادق - يرجى تسجيل الدخول'})
        return
    
    receiver_id = data.get('receiver_id')
    message_content = data.get('message', '').strip()
    message_type = data.get('type', 'text')  # text, image, voice, emoji
    file_path = data.get('file_path')
    extracted_text = data.get('extracted_text')
    audio_duration = data.get('audio_duration')
    
    if not receiver_id:
        emit('error', {'message': 'بيانات الرسالة غير مكتملة'})
        return
    
    # التحقق من المحتوى حسب نوع الرسالة
    if message_type == 'text' and not message_content:
        emit('error', {'message': 'بيانات الرسالة غير مكتملة'})
        return
    
    if message_type in ['image', 'voice'] and not file_path:
        emit('error', {'message': 'مسار الملف مطلوب'})
        return
    
    # جلب المستقبل من قاعدة البيانات
    receiver = User.query.get(receiver_id)
    if not receiver:
        emit('error', {'message': 'المستخدم غير موجود'})
        return
    
    # ============= الترجمة الذكية =============
    translated_content = None
    translation_result = None
    
    # للرسائل النصية والإيموجي
    if message_type in ['text', 'emoji'] and message_content:
        translation_result = translate_message_for_receiver(
            message_text=message_content,
            sender_language=sender.preferred_language,
            receiver_language=receiver.preferred_language
        )
        translated_content = translation_result['translated']
    
    # للصور مع نص مستخرج - إنشاء صورة مترجمة
    translated_image_path = None
    if message_type == 'image' and extracted_text:
        translation_result = translate_message_for_receiver(
            message_text=extracted_text,
            sender_language=sender.preferred_language,
            receiver_language=receiver.preferred_language
        )
        translated_content = translation_result['translated']
        
        # إنشاء صورة مع النص المترجم
        if translated_content and translated_content != extracted_text:
            translated_image_path = add_translated_text_to_image(
                file_path,
                extracted_text,
                translated_content
            )
            print(f"📷 تم إنشاء صورة مترجمة: {translated_image_path}")
    
    # للرسائل الصوتية - استخراج النص وترجمته
    voice_extracted_text = None
    translated_audio_path = None
    if message_type == 'voice' and file_path:
        # استخراج النص من الصوت
        voice_result = extract_text_from_audio(
            file_path, 
            language=sender.preferred_language
        )
        
        if voice_result['success'] and voice_result['text']:
            voice_extracted_text = voice_result['text']
            extracted_text = voice_extracted_text  # تحديث extracted_text للحفظ في قاعدة البيانات
            
            # ترجمة النص المستخرج
            translation_result = translate_message_for_receiver(
                message_text=voice_extracted_text,
                sender_language=sender.preferred_language,
                receiver_language=receiver.preferred_language
            )
            translated_content = translation_result['translated']
            if translated_content:
                translated_audio_path = generate_tts_audio_from_text(
                    translated_content,
                    translation_result.get('to_lang') or receiver.preferred_language
                )
            print(f"🎤 تم استخراج النص من الصوت: {voice_extracted_text[:100]}...")
            print(f"🔄 الترجمة: {translated_content[:100] if translated_content else 'لا توجد ترجمة'}...")
    
    # إنشاء الرسالة وحفظها
    # تحديد المحتوى الأصلي حسب نوع الرسالة
    if message_type == 'image':
        original_content = extracted_text if extracted_text else '📷 صورة'
    elif message_type == 'voice':
        original_content = '🎤 رسالة صوتية'
    else:
        original_content = message_content
    
    # استخدام مسار الصورة المترجمة إذا كانت موجودة
    final_file_path = translated_image_path if translated_image_path else file_path
    
    message = Message(
        sender_id=sender.id,
        receiver_id=receiver_id,
        message_type=message_type,
        original_content=original_content,
        original_language=translation_result['from_lang'] if translation_result else None,
        translated_content=translated_content,
        translated_language=translation_result['to_lang'] if translation_result else None,
        file_path=final_file_path,
        extracted_text=extracted_text,
        audio_duration=audio_duration,
        translated_audio_path=translated_audio_path,
    )
    
    db.session.add(message)
    db.session.commit()
    
    # إنشاء إشعار للمستقبل
    notification = Notification(
        user_id=receiver_id,
        type='message',
        title=f'رسالة جديدة من {sender.username}',
        content=message_content[:100] if message_content else ('صورة' if message_type == 'image' else 'رسالة صوتية'),
        related_message_id=message.id
    )
    db.session.add(notification)
    db.session.commit()
    
    # تحضير بيانات الرسالة للإرسال
    # للمرسل: عرض الصورة الأصلية
    message_data_sender = {
        'id': message.id,
        'sender_id': sender.id,
        'sender_username': sender.username,
        'receiver_id': receiver_id,
        'message_type': message_type,
        'original_content': message_content if message_content else (extracted_text if extracted_text else ''),
        'translated_content': translated_content,
        'was_translated': translation_result['was_translated'] if translation_result else False,
        'file_path': file_path,  # الصورة الأصلية للمرسل
        'extracted_text': extracted_text,
        'audio_duration': audio_duration,
        'translated_audio_path': translated_audio_path,
        'timestamp': message.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
        'timestamp_display': message.timestamp.strftime('%H:%M')
    }
    
    # للمستقبل: عرض الصورة المترجمة إذا وجدت
    message_data_receiver = {
        'id': message.id,
        'sender_id': sender.id,
        'sender_username': sender.username,
        'receiver_id': receiver_id,
        'message_type': message_type,
        'original_content': message_content if message_content else (extracted_text if extracted_text else ''),
        'translated_content': translated_content,
        'was_translated': translation_result['was_translated'] if translation_result else False,
        'file_path': final_file_path,  # الصورة المترجمة للمستقبل
        'original_file_path': file_path,  # الصورة الأصلية أيضاً
        'extracted_text': extracted_text,
        'audio_duration': audio_duration,
        'translated_audio_path': translated_audio_path,
        'timestamp': message.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
        'timestamp_display': message.timestamp.strftime('%H:%M')
    }
    
    # إرسال الرسالة للمرسل (تأكيد الإرسال)
    emit('message_sent', message_data_sender)
    
    # إرسال الرسالة للمستقبل
    room = get_room_id(sender.id, receiver_id)
    emit('new_message', message_data_receiver, room=room, include_self=False)
    
    # إرسال إشعار للمستقبل (في حال كان في صفحة أخرى)
    emit('notification', {
        'type': 'new_message',
        'from_user': sender.username,
        'from_user_id': sender.id,
        'message_type': message_type,
        'message_preview': message_content[:50] + '...' if message_content and len(message_content) > 50 else message_content or ('صورة 📷' if message_type == 'image' else '🎤 صوت')
    }, room=f'user_{receiver_id}')
    
    print(f"📨 رسالة من {sender.username} إلى {receiver.username}")
    if message_content:
        print(f"   الأصل: {message_content}")
    if translated_content:
        print(f"   الترجمة: {translated_content}")


@socketio.on('typing')
def handle_typing(data):
    """
    إشعار بأن المستخدم يكتب
    """
    sender = get_current_user_for_socket()
    if not sender:
        return
        
    receiver_id = data.get('receiver_id')
    
    if receiver_id:
        room = get_room_id(sender.id, receiver_id)
        emit('user_typing', {
            'user_id': sender.id,
            'username': sender.username
        }, room=room, include_self=False)


@socketio.on('stop_typing')
def handle_stop_typing(data):
    """
    إشعار بتوقف المستخدم عن الكتابة
    """
    sender = get_current_user_for_socket()
    if not sender:
        return
        
    receiver_id = data.get('receiver_id')
    
    if receiver_id:
        room = get_room_id(sender.id, receiver_id)
        emit('user_stopped_typing', {
            'user_id': sender.id
        }, room=room, include_self=False)


@socketio.on('mark_read')
def handle_mark_read(data):
    """
    تحديد الرسائل كمقروءة
    """
    reader = get_current_user_for_socket()
    if not reader:
        return
        
    sender_id = data.get('sender_id')
    
    if sender_id:
        messages = Message.query.filter_by(
            sender_id=sender_id,
            receiver_id=reader.id,
            is_read=False
        ).all()
        
        for msg in messages:
            msg.is_read = True
        
        db.session.commit()
        
        # إعلام المرسل بأن رسائله قُرئت
        emit('messages_read', {
            'reader_id': reader.id,
            'reader_username': reader.username
        }, room=f'user_{sender_id}')


def get_room_id(user1_id, user2_id):
    """
    إنشاء معرف فريد للغرفة بين مستخدمين
    الترتيب يضمن أن الغرفة واحدة بغض النظر عن من بدأ المحادثة
    """
    ids = sorted([user1_id, user2_id])
    return f'chat_{ids[0]}_{ids[1]}'


# ==================== تعديل وحذف الرسائل ====================

@socketio.on('edit_message')
def handle_edit_message(data):
    """
    تعديل رسالة
    """
    sender = get_current_user_for_socket()
    if not sender:
        emit('error', {'message': 'غير مصادق'})
        return
        
    message_id = data.get('message_id')
    new_content = data.get('content', '').strip()
    
    if not message_id or not new_content:
        emit('error', {'message': 'بيانات غير مكتملة'})
        return
    
    message = Message.query.get(message_id)
    
    if not message or message.sender_id != sender.id:
        emit('error', {'message': 'لا يمكنك تعديل هذه الرسالة'})
        return
    
    if message.is_deleted or message.message_type != 'text':
        emit('error', {'message': 'لا يمكن تعديل هذه الرسالة'})
        return
    
    # تحديث الرسالة
    message.original_content = new_content
    message.is_edited = True
    message.edited_at = datetime.utcnow()
    
    # إعادة الترجمة
    receiver = User.query.get(message.receiver_id)
    if receiver:
        translation_result = translate_message_for_receiver(
            message_text=new_content,
            sender_language=sender.preferred_language,
            receiver_language=receiver.preferred_language
        )
        message.translated_content = translation_result['translated']
    
    db.session.commit()
    
    # إرسال التحديث للطرفين
    room = get_room_id(sender.id, message.receiver_id)
    emit('message_edited', {
        'message_id': message_id,
        'new_content': new_content,
        'translated_content': message.translated_content,
        'edited_at': message.edited_at.strftime('%H:%M')
    }, room=room)
    
    emit('message_edited', {
        'message_id': message_id,
        'new_content': new_content,
        'translated_content': message.translated_content,
        'edited_at': message.edited_at.strftime('%H:%M')
    })


@socketio.on('delete_message')
def handle_delete_message(data):
    """
    حذف رسالة
    """
    sender = get_current_user_for_socket()
    if not sender:
        emit('error', {'message': 'غير مصادق'})
        return
        
    message_id = data.get('message_id')
    
    if not message_id:
        emit('error', {'message': 'معرف الرسالة مطلوب'})
        return
    
    message = Message.query.get(message_id)
    
    if not message or message.sender_id != sender.id:
        emit('error', {'message': 'لا يمكنك حذف هذه الرسالة'})
        return
    
    # حذف ناعم
    message.is_deleted = True
    message.original_content = 'تم حذف هذه الرسالة'
    message.translated_content = 'This message was deleted'
    
    db.session.commit()
    
    # إرسال التحديث للطرفين
    room = get_room_id(sender.id, message.receiver_id)
    emit('message_deleted', {
        'message_id': message_id
    }, room=room)
    
    emit('message_deleted', {
        'message_id': message_id
    })
