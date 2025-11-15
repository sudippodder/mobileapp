import { Stack } from 'expo-router';
import { useEffect } from 'react';
import { useStore } from './store/useStore';
import AsyncStorage from '@react-native-async-storage/async-storage';
import api from './utils/api';
import { GestureHandlerRootView } from 'react-native-gesture-handler';

export default function RootLayout() {
  const setUser = useStore((state) => state.setUser);
  const setToken = useStore((state) => state.setToken);

  useEffect(() => {
    // Load token and user on app start
    const loadUser = async () => {
      try {
        const token = await AsyncStorage.getItem('token');
        if (token) {
          await setToken(token);
          const response = await api.get('/auth/me');
          setUser(response.data);
        }
      } catch (error) {
        console.error('Failed to load user:', error);
      }
    };

    loadUser();
  }, []);

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <Stack screenOptions={{ headerShown: false }}>
        <Stack.Screen name="index" />
        <Stack.Screen name="(auth)/login" />
        <Stack.Screen name="(auth)/register" />
        <Stack.Screen name="(tabs)" />
      </Stack>
    </GestureHandlerRootView>
  );
}