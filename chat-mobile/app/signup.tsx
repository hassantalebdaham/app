import { Picker } from '@react-native-picker/picker';
import AsyncStorage from '@react-native-async-storage/async-storage';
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
import { registerRequest } from '@/services/api';

const TOKEN_KEY = 'authToken';
const USER_KEY = 'authUser';

export default function SignUpScreen() {
  const { appLanguage, setAppLanguage, t, isRTL } = useLanguage();

  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSignUp = async () => {
    if (!username.trim() || !email.trim() || !password.trim()) {
      Alert.alert(t('error'), 'All fields are required');
      return;
    }

    if (password !== confirmPassword) {
      Alert.alert(t('error'), 'Passwords do not match');
      return;
    }

    setLoading(true);
    try {
      const result = await registerRequest({
        username: username.trim(),
        email: email.trim(),
        password,
        confirmPassword,
        language: appLanguage,
      });

      if (!result.success || !result.user || !result.token) {
        Alert.alert(t('error'), result.message || result.error || 'Registration failed');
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

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.card}>
        <Text style={styles.title}>{t('signup')}</Text>

        <Text style={styles.label}>{t('chooseLanguage')}</Text>
        <View style={styles.pickerWrap}>
          <Picker
            selectedValue={appLanguage}
            onValueChange={(value) => setAppLanguage(value)}
            style={styles.picker}>
            {MOBILE_LANGUAGES.map((item) => (
              <Picker.Item key={item.code} label={item.label} value={item.code} />
            ))}
          </Picker>
        </View>

        <TextInput
          value={username}
          onChangeText={setUsername}
          placeholder={t('username')}
          style={styles.input}
          textAlign={isRTL ? 'right' : 'left'}
        />
        <TextInput
          value={email}
          onChangeText={setEmail}
          placeholder={t('email')}
          style={styles.input}
          textAlign={isRTL ? 'right' : 'left'}
          keyboardType="email-address"
          autoCapitalize="none"
        />
        <TextInput
          value={password}
          onChangeText={setPassword}
          placeholder={t('password')}
          style={styles.input}
          textAlign={isRTL ? 'right' : 'left'}
          secureTextEntry
        />
        <TextInput
          value={confirmPassword}
          onChangeText={setConfirmPassword}
          placeholder={t('confirmPassword')}
          style={styles.input}
          textAlign={isRTL ? 'right' : 'left'}
          secureTextEntry
        />

        <TouchableOpacity style={styles.primaryButton} onPress={handleSignUp} disabled={loading}>
          <Text style={styles.primaryText}>{loading ? '...' : t('signupNow')}</Text>
        </TouchableOpacity>

        <TouchableOpacity onPress={() => router.replace('/login')}>
          <Text style={styles.secondaryText}>
            {t('hasAccount')} {t('openLogin')}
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
