import AsyncStorage from '@react-native-async-storage/async-storage';
import { Picker } from '@react-native-picker/picker';
import { useRouter } from 'expo-router';
import React from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { MOBILE_LANGUAGES, useLanguage } from '@/context/LanguageContext';
import { updatePreferredLanguage } from '@/services/api';

const TOKEN_KEY = 'authToken';
const USER_KEY = 'authUser';

export default function SettingsTabScreen() {
  const router = useRouter();
  const { appLanguage, setAppLanguage, t, isRTL } = useLanguage();

  const onChangeLanguage = async (value: string) => {
    await setAppLanguage(value as 'en' | 'ar' | 'fr' | 'es' | 'tr');
    const token = await AsyncStorage.getItem(TOKEN_KEY);
    if (token) {
      await updatePreferredLanguage(token, value);
    }
  };

  const handleLogout = async () => {
    await AsyncStorage.removeItem(TOKEN_KEY);
    await AsyncStorage.removeItem(USER_KEY);
    router.replace('/login');
  };

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.card}>
        <Text style={[styles.title, { textAlign: isRTL ? 'right' : 'left' }]}>{t('settings')}</Text>

        <Text style={styles.label}>{t('chooseLanguage')}</Text>
        <View style={styles.pickerWrap}>
          <Picker selectedValue={appLanguage} onValueChange={onChangeLanguage} style={styles.picker}>
            {MOBILE_LANGUAGES.map((item) => (
              <Picker.Item key={item.code} label={item.label} value={item.code} />
            ))}
          </Picker>
        </View>

        <TouchableOpacity style={styles.logoutButton} onPress={handleLogout}>
          <Text style={styles.logoutText}>{t('logout')}</Text>
        </TouchableOpacity>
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
    gap: 10,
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
  logoutButton: {
    marginTop: 12,
    borderRadius: 10,
    paddingVertical: 12,
    alignItems: 'center',
    backgroundColor: '#0a7ea4',
  },
  logoutText: {
    color: '#fff',
    fontWeight: '700',
    fontSize: 16,
  },
});
