import AsyncStorage from '@react-native-async-storage/async-storage';
import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useLanguage } from '@/context/LanguageContext';
import { getMyProfile } from '@/services/api';

const TOKEN_KEY = 'authToken';

type ProfileData = {
  id: number;
  email: string;
  username: string;
  preferred_language?: string;
};

export default function ProfileTabScreen() {
  const { appLanguage, isRTL } = useLanguage();
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const labels = {
    title: appLanguage === 'ar' ? 'الحساب الشخصي' : 'My Profile',
    username: appLanguage === 'ar' ? 'اسم المستخدم' : 'Username',
    email: appLanguage === 'ar' ? 'البريد الإلكتروني' : 'Email',
    language: appLanguage === 'ar' ? 'اللغة المفضلة' : 'Preferred language',
    id: appLanguage === 'ar' ? 'معرف المستخدم' : 'User ID',
    refresh: appLanguage === 'ar' ? 'تحديث' : 'Refresh',
    failed: appLanguage === 'ar' ? 'تعذر جلب البيانات' : 'Failed to load profile',
  };

  const loadProfile = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const token = await AsyncStorage.getItem(TOKEN_KEY);
      if (!token) {
        setError(labels.failed);
        return;
      }

      const result = await getMyProfile(token);
      if (result.success && result.user) {
        setProfile({
          id: result.user.id,
          email: result.user.email,
          username: result.user.username,
          preferred_language: result.user.preferred_language,
        });
      } else {
        setError(result.error || labels.failed);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : labels.failed);
    } finally {
      setLoading(false);
    }
  }, [labels.failed]);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.card}>
        <Text style={[styles.title, { textAlign: isRTL ? 'right' : 'left' }]}>{labels.title}</Text>

        {loading ? (
          <ActivityIndicator size="large" color="#0a7ea4" />
        ) : (
          <>
            {error ? <Text style={styles.error}>{error}</Text> : null}

            {profile ? (
              <View style={styles.infoBlock}>
                <Text style={styles.row}>{labels.username}: {profile.username}</Text>
                <Text style={styles.row}>{labels.email}: {profile.email}</Text>
                <Text style={styles.row}>{labels.language}: {profile.preferred_language || 'en'}</Text>
                <Text style={styles.row}>{labels.id}: {profile.id}</Text>
              </View>
            ) : null}

            <TouchableOpacity style={styles.refreshButton} onPress={loadProfile}>
              <Text style={styles.refreshText}>{labels.refresh}</Text>
            </TouchableOpacity>
          </>
        )}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f4f6fb',
    padding: 16,
  },
  card: {
    backgroundColor: '#fff',
    borderRadius: 14,
    padding: 16,
    gap: 12,
  },
  title: {
    fontSize: 24,
    fontWeight: '700',
    color: '#132743',
  },
  infoBlock: {
    backgroundColor: '#f8fbff',
    borderRadius: 10,
    padding: 12,
    gap: 8,
  },
  row: {
    color: '#1f3347',
    fontSize: 15,
  },
  error: {
    color: '#b00020',
    fontWeight: '600',
  },
  refreshButton: {
    marginTop: 4,
    borderRadius: 10,
    paddingVertical: 12,
    alignItems: 'center',
    backgroundColor: '#0a7ea4',
  },
  refreshText: {
    color: '#fff',
    fontWeight: '700',
    fontSize: 16,
  },
});
