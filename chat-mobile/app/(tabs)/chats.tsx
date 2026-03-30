import AsyncStorage from '@react-native-async-storage/async-storage';
import { useFocusEffect, useRouter } from 'expo-router';
import React, { useCallback, useState } from 'react';
import {
  ActivityIndicator,
  FlatList,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useLanguage } from '@/context/LanguageContext';
import { getChatSessions } from '@/services/api';

type ChatSession = {
  user_id: number;
  username: string;
  preferred_language: string;
  is_online?: boolean;
  last_message?: string;
  last_message_at?: string;
};

const TOKEN_KEY = 'authToken';

export default function ChatsTabScreen() {
  const router = useRouter();
  const { t, isRTL } = useLanguage();
  const [loading, setLoading] = useState(true);
  const [sessions, setSessions] = useState<ChatSession[]>([]);

  const loadSessions = useCallback(async () => {
    try {
      const token = await AsyncStorage.getItem(TOKEN_KEY);
      if (!token) {
        router.replace('/login');
        return;
      }

      setLoading(true);
      const result = await getChatSessions(token);
      if (result.success && result.sessions) {
        setSessions(result.sessions);
      } else {
        setSessions([]);
      }
    } catch (error) {
      console.warn('Failed to load chat sessions:', error);
      setSessions([]);
    } finally {
      setLoading(false);
    }
  }, [router]);

  useFocusEffect(
    useCallback(() => {
      loadSessions();
    }, [loadSessions])
  );

  if (loading) {
    return (
      <SafeAreaView style={styles.centered}>
        <ActivityIndicator size="large" color="#0a7ea4" />
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <Text style={[styles.title, { textAlign: isRTL ? 'right' : 'left' }]}>{t('chats')}</Text>
      <FlatList
        data={sessions}
        keyExtractor={(item) => String(item.user_id)}
        contentContainerStyle={sessions.length === 0 ? styles.emptyWrap : undefined}
        ListEmptyComponent={<Text style={styles.emptyText}>No chat sessions yet.</Text>}
        renderItem={({ item }) => (
          <TouchableOpacity
            style={styles.item}
            onPress={() =>
              router.push({
                pathname: '/chat/[userId]',
                params: { userId: String(item.user_id) },
              })
            }>
            <View style={styles.row}>
              <Text style={styles.name}>{item.username}</Text>
              <Text style={styles.online}>{item.is_online ? '● online' : '● offline'}</Text>
            </View>
            <Text numberOfLines={1} style={styles.preview}>
              {item.last_message || 'No messages yet'}
            </Text>
          </TouchableOpacity>
        )}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f4f6fb',
    padding: 16,
  },
  centered: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#f4f6fb',
  },
  title: {
    fontSize: 24,
    fontWeight: '700',
    color: '#132743',
    marginBottom: 12,
  },
  item: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 14,
    marginBottom: 10,
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  name: {
    fontSize: 16,
    fontWeight: '700',
    color: '#1f2c3a',
  },
  online: {
    fontSize: 12,
    color: '#5c6f82',
  },
  preview: {
    marginTop: 6,
    color: '#55697e',
  },
  emptyWrap: {
    flexGrow: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  emptyText: {
    color: '#5c6f82',
    fontSize: 15,
  },
});
