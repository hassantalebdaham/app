import AsyncStorage from '@react-native-async-storage/async-storage';
import { Picker } from '@react-native-picker/picker';
import { router } from 'expo-router';
import React, { useState } from 'react';
import {
  Alert,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { MOBILE_LANGUAGES, useLanguage } from '@/context/LanguageContext';
import { loginRequest } from '@/services/api';

const TOKEN_KEY = 'authToken';
const USER_KEY = 'authUser';

export default function LoginScreen() {
  const { appLanguage, setAppLanguage, t, isRTL, loadingLanguage } = useLanguage();
  const [emailOrUsername, setEmailOrUsername] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const handleLogin = async () => {
    if (!emailOrUsername.trim() || !password.trim()) {
      Alert.alert(t('error'), 'Username/email and password are required');
      return;
    }

    setLoading(true);
    try {
      const result = await loginRequest({
        emailOrUsername: emailOrUsername.trim(),
        password,
        language: appLanguage,
      });

      if (!result.success || !result.user || !result.token) {
        Alert.alert(t('error'), result.message || result.error || 'Login failed');
        return;
      }

      await AsyncStorage.setItem(TOKEN_KEY, result.token);
      await AsyncStorage.setItem(USER_KEY, JSON.stringify(result.user));

      if (result.user.preferred_language) {
        await setAppLanguage(result.user.preferred_language as 'en' | 'ar' | 'fr' | 'es' | 'tr');
      }

      router.replace('/(tabs)/chats');
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Network error. Check server and IP address.';
      Alert.alert(t('error'), message);
    } finally {
      setLoading(false);
    }
  };

  if (loadingLanguage) {
    return (
      <SafeAreaView style={styles.container}>
        <Text style={styles.title}>Loading...</Text>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.card}>
        <Text style={styles.title}>{t('appTitle')}</Text>

        <Text style={styles.label}>{t('chooseLanguage')}</Text>
        <View style={styles.pickerWrap}>
          <Picker selectedValue={appLanguage} onValueChange={(value) => setAppLanguage(value)} style={styles.picker}>
            {MOBILE_LANGUAGES.map((item) => (
              <Picker.Item key={item.code} label={item.label} value={item.code} />
            ))}
          </Picker>
        </View>

        <Text style={styles.label}>{t('email')}</Text>
        <TextInput
          value={emailOrUsername}
          onChangeText={setEmailOrUsername}
          placeholder={t('email')}
          style={styles.input}
          autoCapitalize="none"
          textAlign={isRTL ? 'right' : 'left'}
        />

        <Text style={styles.label}>{t('password')}</Text>
        <TextInput
          value={password}
          onChangeText={setPassword}
          placeholder={t('password')}
          style={styles.input}
          secureTextEntry
          textAlign={isRTL ? 'right' : 'left'}
        />

        <TouchableOpacity style={styles.primaryButton} onPress={handleLogin} disabled={loading}>
          <Text style={styles.primaryText}>{loading ? '...' : t('loginNow')}</Text>
        </TouchableOpacity>

        <TouchableOpacity onPress={() => router.push('/signup')}>
          <Text style={styles.secondaryText}>
            {t('noAccount')} {t('openSignup')}
          </Text>
        </TouchableOpacity>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f4f6fb',
    justifyContent: 'center',
    paddingHorizontal: 18,
  },
  card: {
    backgroundColor: '#fff',
    borderRadius: 14,
    padding: 18,
    gap: 10,
    elevation: 2,
  },
  title: {
    fontSize: 24,
    fontWeight: '700',
    color: '#132743',
    marginBottom: 8,
  },
  label: {
    fontSize: 14,
    color: '#40566b',
  },
  pickerWrap: {
    borderWidth: 1,
    borderColor: '#d8dde6',
    borderRadius: 10,
    overflow: 'hidden',
  },
  picker: {
    height: 52,
  },
  input: {
    borderWidth: 1,
    borderColor: '#d8dde6',
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 16,
    backgroundColor: '#fff',
  },
  primaryButton: {
    marginTop: 8,
    backgroundColor: '#0a7ea4',
    borderRadius: 10,
    paddingVertical: 12,
    alignItems: 'center',
  },
  primaryText: {
    color: '#fff',
    fontWeight: '700',
    fontSize: 16,
  },
  secondaryText: {
    textAlign: 'center',
    color: '#0a7ea4',
    marginTop: 8,
    fontWeight: '600',
  },
});
