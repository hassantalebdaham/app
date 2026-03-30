import AsyncStorage from '@react-native-async-storage/async-storage';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import React, { useEffect, useState } from 'react';
import 'react-native-reanimated';
import { LanguageProvider, useLanguage } from '@/context/LanguageContext';

const SUPPORTED_LANGUAGES = ['en', 'ar', 'fr', 'es', 'tr'] as const;
const APP_LANGUAGE_KEY = 'appLanguage';

type AppLanguage = (typeof SUPPORTED_LANGUAGES)[number];

function RootStackWithLanguageBootstrap() {
  const { setAppLanguage } = useLanguage();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const bootstrapLanguage = async () => {
      try {
        const storedLanguage = await AsyncStorage.getItem(APP_LANGUAGE_KEY);
        if (storedLanguage && SUPPORTED_LANGUAGES.includes(storedLanguage as AppLanguage)) {
          await setAppLanguage(storedLanguage as AppLanguage);
        } else {
          await setAppLanguage('en');
        }
      } catch (error) {
        console.warn('Layout language bootstrap failed:', error);
        await setAppLanguage('en');
      } finally {
        setReady(true);
      }
    };

    bootstrapLanguage();
  }, [setAppLanguage]);

  if (!ready) {
    return null;
  }

  return (
    <Stack>
      <Stack.Screen name="index" options={{ headerShown: false }} />
      <Stack.Screen name="login" options={{ headerShown: false }} />
      <Stack.Screen name="signup" options={{ headerShown: false }} />
      <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
      <Stack.Screen name="chat/[userId]" options={{ headerShown: false }} />
    </Stack>
  );
}

export default function RootLayout() {
  return (
    <LanguageProvider>
      <RootStackWithLanguageBootstrap />
      <StatusBar style="auto" />
    </LanguageProvider>
  );
}
