import AsyncStorage from '@react-native-async-storage/async-storage';
import * as DocumentPicker from 'expo-document-picker';
import * as ImagePicker from 'expo-image-picker';
import { useLocalSearchParams, useRouter } from 'expo-router';
import React, { useCallback, useEffect, useState } from 'react';
import {
  FlatList,
  Image,
  KeyboardAvoidingView,
  Linking,
  Modal,
  Platform,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useLanguage } from '@/context/LanguageContext';
import {
  DEFAULT_API_BASE_URL,
  getConversationMessages,
  sendMessageToUser,
  uploadAudioForChat,
  uploadImageForChat,
} from '@/services/api';

type ChatMessage = {
  id: number;
  sender_id: number;
  receiver_id: number;
  message_type?: 'text' | 'image' | 'voice' | string;
  original_content: string;
  translated_content?: string;
  file_path?: string;
  extracted_text?: string;
  audio_duration?: number;
  translated_audio_path?: string;
  timestamp?: string;
};

type StoredUser = { id: number; username: string };

const TOKEN_KEY = 'authToken';
const USER_KEY = 'authUser';

export default function ChatWindowScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ userId: string }>();
  const userId = Number(params.userId);
  const { appLanguage, t, isRTL } = useLanguage();

  const [me, setMe] = useState<StoredUser | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [openedImage, setOpenedImage] = useState<string | null>(null);

  const buildMediaUrl = (path?: string) => {
    if (!path) {
      return '';
    }
    if (path.startsWith('http://') || path.startsWith('https://')) {
      return path;
    }
    return `${DEFAULT_API_BASE_URL}${path}`;
  };

  const loadConversation = useCallback(async () => {
    const token = await AsyncStorage.getItem(TOKEN_KEY);
    const meRaw = await AsyncStorage.getItem(USER_KEY);
    if (!token || !meRaw) {
      router.replace('/login');
      return;
    }

    const meData = JSON.parse(meRaw) as StoredUser;
    setMe(meData);

    const result = await getConversationMessages(token, userId);
    if (result.success && result.messages) {
      setMessages(result.messages.slice().reverse());
    }
  }, [router, userId]);

  useEffect(() => {
    loadConversation();
  }, [loadConversation]);

  useEffect(() => {
    const interval = setInterval(() => {
      loadConversation();
    }, 3000);

    return () => clearInterval(interval);
  }, [loadConversation]);

  const sendMessage = async () => {
    if (!text.trim()) {
      return;
    }

    const token = await AsyncStorage.getItem(TOKEN_KEY);
    if (!token) {
      router.replace('/login');
      return;
    }

    setLoading(true);
    try {
      const result = await sendMessageToUser(token, {
        receiver_id: userId,
        content: text.trim(),
        target_language: appLanguage,
        message_type: 'text',
      });

      if (result.success) {
        setText('');
        await loadConversation();
      }
    } finally {
      setLoading(false);
    }
  };

  const sendImageMessage = async () => {
    const token = await AsyncStorage.getItem(TOKEN_KEY);
    if (!token) {
      router.replace('/login');
      return;
    }

    const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!permission.granted) {
      return;
    }

    const selected = await ImagePicker.launchImageLibraryAsync({
      allowsEditing: false,
      quality: 0.8,
      mediaTypes: ['images'],
    });

    if (selected.canceled || !selected.assets?.length) {
      return;
    }

    setLoading(true);
    try {
      const uploaded = await uploadImageForChat(token, {
        uri: selected.assets[0].uri,
        target_language: appLanguage,
      });

      const content = uploaded.translated_text || uploaded.extracted_text || '[Image]';

      await sendMessageToUser(token, {
        receiver_id: userId,
        content,
        target_language: appLanguage,
        message_type: 'image',
        file_path: uploaded.file_path,
        extracted_text: uploaded.extracted_text,
      });

      await loadConversation();
    } finally {
      setLoading(false);
    }
  };

  const sendAudioMessage = async () => {
    const token = await AsyncStorage.getItem(TOKEN_KEY);
    if (!token) {
      router.replace('/login');
      return;
    }

    const picked = await DocumentPicker.getDocumentAsync({
      type: ['audio/*'],
      multiple: false,
      copyToCacheDirectory: true,
    });

    if (picked.canceled || !picked.assets?.length) {
      return;
    }

    setLoading(true);
    try {
      const uploaded = await uploadAudioForChat(token, {
        uri: picked.assets[0].uri,
        source_language: appLanguage,
        target_language: appLanguage,
      });

      const content = uploaded.translated_text || uploaded.extracted_text || '[Voice message]';

      await sendMessageToUser(token, {
        receiver_id: userId,
        content,
        target_language: appLanguage,
        message_type: 'voice',
        file_path: uploaded.file_path,
        extracted_text: uploaded.extracted_text,
        audio_duration: uploaded.duration,
      });

      await loadConversation();
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.container}>
        <Text style={[styles.title, { textAlign: isRTL ? 'right' : 'left' }]}>{t('chat')}</Text>
        <FlatList
          data={messages}
          keyExtractor={(item) => String(item.id)}
          contentContainerStyle={styles.list}
          renderItem={({ item }) => {
            const mine = me?.id === item.sender_id;
            const isImage = item.message_type === 'image';
            const isVoice = item.message_type === 'voice';
            const mediaUrl = buildMediaUrl(item.file_path);
            const translatedAudioUrl = buildMediaUrl(item.translated_audio_path);
            const hasTranslatedText =
              !!item.translated_content && item.translated_content.trim() !== item.original_content.trim();

            return (
              <View style={[styles.bubble, mine ? styles.mine : styles.theirs]}>
                {isImage && mediaUrl ? (
                  <TouchableOpacity onPress={() => setOpenedImage(mediaUrl)} activeOpacity={0.9}>
                    <Image source={{ uri: mediaUrl }} style={styles.imageMessage} />
                  </TouchableOpacity>
                ) : null}
                {isVoice && mediaUrl ? (
                  <TouchableOpacity style={styles.voiceChip} onPress={() => Linking.openURL(mediaUrl)}>
                    <Text style={styles.voiceChipText}>
                      Open voice ({item.audio_duration ? `${Math.round(item.audio_duration)}s` : 'audio'})
                    </Text>
                  </TouchableOpacity>
                ) : null}
                {isVoice && translatedAudioUrl ? (
                  <TouchableOpacity style={styles.voiceChipTranslated} onPress={() => Linking.openURL(translatedAudioUrl)}>
                    <Text style={styles.voiceChipTranslatedText}>Open translated voice</Text>
                  </TouchableOpacity>
                ) : null}

                {hasTranslatedText ? <Text style={styles.content}>{item.translated_content}</Text> : null}
                <Text style={hasTranslatedText ? styles.originalSubText : styles.content}>{item.original_content}</Text>
                {!!item.extracted_text ? <Text style={styles.extracted}>OCR/STT: {item.extracted_text}</Text> : null}
              </View>
            );
          }}
        />

        <Modal visible={!!openedImage} transparent animationType="fade" onRequestClose={() => setOpenedImage(null)}>
          <View style={styles.imageModalBackdrop}>
            <TouchableOpacity style={styles.imageModalCloseZone} onPress={() => setOpenedImage(null)} />
            {openedImage ? <Image source={{ uri: openedImage }} style={styles.imageModal} resizeMode="contain" /> : null}
          </View>
        </Modal>

        <View style={styles.composer}>
          <TouchableOpacity style={styles.mediaButton} onPress={sendImageMessage} disabled={loading}>
            <Text style={styles.mediaButtonText}>Image</Text>
          </TouchableOpacity>
          <TouchableOpacity style={styles.mediaButton} onPress={sendAudioMessage} disabled={loading}>
            <Text style={styles.mediaButtonText}>Voice</Text>
          </TouchableOpacity>
          <TextInput
            value={text}
            onChangeText={setText}
            placeholder={t('enterText')}
            style={styles.input}
            textAlign={isRTL ? 'right' : 'left'}
          />
          <TouchableOpacity style={styles.sendButton} onPress={sendMessage} disabled={loading}>
            <Text style={styles.sendText}>{loading ? '...' : t('send')}</Text>
          </TouchableOpacity>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f4f6fb',
  },
  title: {
    fontSize: 22,
    fontWeight: '700',
    color: '#132743',
    margin: 14,
  },
  list: {
    paddingHorizontal: 12,
    paddingBottom: 10,
  },
  bubble: {
    padding: 10,
    borderRadius: 12,
    marginBottom: 8,
    maxWidth: '82%',
  },
  mine: {
    alignSelf: 'flex-end',
    backgroundColor: '#0a7ea4',
  },
  theirs: {
    alignSelf: 'flex-start',
    backgroundColor: '#ffffff',
  },
  content: {
    color: '#132743',
    fontSize: 15,
  },
  extracted: {
    marginTop: 4,
    color: '#587086',
    fontSize: 12,
  },
  translated: {
    marginTop: 6,
    color: '#6a7f92',
    fontSize: 13,
  },
  originalSubText: {
    marginTop: 4,
    color: '#9aa8b4',
    fontSize: 12,
  },
  imageMessage: {
    width: 220,
    height: 180,
    borderRadius: 10,
    marginBottom: 8,
    backgroundColor: '#e8edf3',
  },
  voiceChip: {
    backgroundColor: '#e6f4fe',
    borderRadius: 8,
    paddingVertical: 6,
    paddingHorizontal: 10,
    marginBottom: 8,
  },
  voiceChipText: {
    color: '#0a5f7d',
    fontWeight: '600',
  },
  voiceChipTranslated: {
    backgroundColor: '#eaf7e8',
    borderRadius: 8,
    paddingVertical: 6,
    paddingHorizontal: 10,
    marginBottom: 8,
  },
  voiceChipTranslatedText: {
    color: '#2f6a2f',
    fontWeight: '600',
  },
  composer: {
    flexDirection: 'row',
    padding: 10,
    borderTopWidth: 1,
    borderTopColor: '#d8dde6',
    gap: 8,
  },
  mediaButton: {
    backgroundColor: '#d9ecf8',
    borderRadius: 10,
    paddingHorizontal: 10,
    justifyContent: 'center',
  },
  mediaButtonText: {
    color: '#0a5f7d',
    fontWeight: '700',
    fontSize: 12,
  },
  input: {
    flex: 1,
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#d8dde6',
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
  },
  sendButton: {
    backgroundColor: '#0a7ea4',
    borderRadius: 10,
    paddingHorizontal: 14,
    justifyContent: 'center',
  },
  sendText: {
    color: '#fff',
    fontWeight: '700',
  },
  imageModalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.86)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  imageModalCloseZone: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
  },
  imageModal: {
    width: '94%',
    height: '74%',
    borderRadius: 10,
  },
});
