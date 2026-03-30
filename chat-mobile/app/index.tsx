import AsyncStorage from '@react-native-async-storage/async-storage';
import { Redirect } from 'expo-router';
import React, { useEffect, useState } from 'react';
import { ActivityIndicator, View } from 'react-native';

const TOKEN_KEY = 'authToken';

export default function AppEntry() {
  const [targetRoute, setTargetRoute] = useState<'/login' | '/(tabs)/chats' | null>(null);

  useEffect(() => {
    const bootstrapSession = async () => {
      try {
        const token = await AsyncStorage.getItem(TOKEN_KEY);
        setTargetRoute(token ? '/(tabs)/chats' : '/login');
      } catch (error) {
        console.warn('Session bootstrap failed:', error);
        setTargetRoute('/login');
      }
    };

    bootstrapSession();
  }, []);

  if (!targetRoute) {
    return (
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
        <ActivityIndicator size="large" color="#0a7ea4" />
      </View>
    );
  }

  return <Redirect href={targetRoute} />;
}
