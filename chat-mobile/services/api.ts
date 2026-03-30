import AsyncStorage from '@react-native-async-storage/async-storage';
import Constants from 'expo-constants';
import { DEFAULT_API_BASE_URL, SERVER_BASE_URL_KEY } from '@/services/apiConfig';

const FALLBACK_BASE_URLS = [
  DEFAULT_API_BASE_URL,
  'http://10.0.2.2:5005',
];

const buildExpoHostApiUrl = () => {
  const hostUri =
    (Constants.expoConfig?.hostUri as string | undefined) ||
    (Constants.manifest2?.extra?.expoClient?.hostUri as string | undefined) ||
    (Constants.manifest as { debuggerHost?: string } | null)?.debuggerHost;

  if (!hostUri) {
    return null;
  }

  const host = hostUri.split(':')[0]?.trim();
  if (!host) {
    return null;
  }

  return `http://${host}:5005`;
};

const getBaseUrlCandidates = async () => {
  let fromStorage: string | null = null;
  try {
    fromStorage = await AsyncStorage.getItem(SERVER_BASE_URL_KEY);
  } catch (error) {
    console.warn('Unable to read saved backend URL:', error);
  }
  const fromExpoHost = buildExpoHostApiUrl();

  const ordered = [fromStorage, fromExpoHost, ...FALLBACK_BASE_URLS].filter(Boolean) as string[];
  return Array.from(new Set(ordered));
};

const getPreferredBaseUrl = async () => {
  const candidates = await getBaseUrlCandidates();
  if (!candidates.length) {
    throw new Error('No backend base URL candidates available');
  }
  return candidates[0];
};

const requestJson = async <T>(
  path: string,
  options: RequestInit,
  require2xx = false
): Promise<T> => {
  const normalizedHeaders: HeadersInit = {
    'Content-Type': 'application/json',
    Accept: 'application/json',
    ...(options.headers || {}),
  };
  const candidates = await getBaseUrlCandidates();
  let lastNetworkError: unknown = null;
  let lastApiError: T | null = null;

  for (const baseUrl of candidates) {
    try {
      const response = await fetch(`${baseUrl}${path}`, {
        ...options,
        headers: normalizedHeaders,
      });
      const contentType = response.headers.get('content-type') || '';
      const data = (await response.json().catch(() => ({}))) as T;

      if (response.ok) {
        // Persist last working backend URL to avoid future network mismatches.
        try {
          await AsyncStorage.setItem(SERVER_BASE_URL_KEY, baseUrl);
        } catch (error) {
          console.warn('Unable to persist backend URL:', error);
        }
        return data;
      }

      // Keep structured API errors (validation/auth) to return if no other URL works.
      const hasStructuredError =
        contentType.includes('application/json') &&
        typeof data === 'object' &&
        data !== null &&
        ('error' in (data as Record<string, unknown>) ||
          'message' in (data as Record<string, unknown>) ||
          (data as Record<string, unknown>).success === false);

      if (hasStructuredError) {
        lastApiError = data;

        // For expected API errors, don't keep trying other base URLs.
        if (!require2xx) {
          return data;
        }
      }

      // Continue trying next candidate URL on non-2xx or non-API responses.
    } catch (error) {
      lastNetworkError = error;
    }
  }

  if (lastApiError) {
    return lastApiError;
  }

  throw new Error(
    `Network error: unable to reach backend on ${candidates.join(', ')}. ${String(lastNetworkError || '')}`
  );
};

type LoginResult = {
  success: boolean;
  token?: string;
  user?: {
    id: number;
    username: string;
    email: string;
    preferred_language?: 'en' | 'ar' | 'fr' | 'es' | 'tr' | string;
  };
  message?: string;
  error?: string;
};

type RegisterResult = LoginResult;

export async function loginRequest(payload: {
  emailOrUsername: string;
  password: string;
  language: string;
}): Promise<LoginResult> {
  return requestJson<LoginResult>(`/api/mobile/login`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      'Accept-Language': payload.language,
    },
    body: JSON.stringify({
      email: payload.emailOrUsername,
      password: payload.password,
      preferred_language: payload.language,
      language: payload.language,
    }),
  });
}

export async function registerRequest(payload: {
  username: string;
  email: string;
  password: string;
  confirmPassword: string;
  language: string;
}): Promise<RegisterResult> {
  const data = await requestJson<RegisterResult>(`/api/mobile/register`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      'Accept-Language': payload.language,
    },
    body: JSON.stringify({
      email: payload.email,
      password: payload.password,
      preferred_language: payload.language,
      language: payload.language,
    }),
  });

  // In legacy behavior, register may return no token. Auto-login fallback for seamless flow.
  if (data.success && !data.token) {
    const loginData = await loginRequest({
      emailOrUsername: payload.email,
      password: payload.password,
      language: payload.language,
    });
    return loginData;
  }

  return data;
}

export async function getChatSessions(token: string): Promise<{
  success: boolean;
  sessions?: Array<{
    user_id: number;
    username: string;
    preferred_language: string;
    is_online?: boolean;
    last_message?: string;
    last_message_at?: string;
  }>;
  error?: string;
}> {
  return requestJson(`/api/mobile/sessions`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      Authorization: `Bearer ${token}`,
    },
  });
}

export async function getConversationMessages(token: string, userId: number): Promise<{
  success: boolean;
  messages?: Array<{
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
  }>;
  error?: string;
}> {
  return requestJson(`/api/mobile/messages/conversation/${userId}`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      Authorization: `Bearer ${token}`,
    },
  });
}

export async function sendMessageToUser(
  token: string,
  payload: {
    receiver_id: number;
    content: string;
    target_language: string;
    message_type?: 'text' | 'image' | 'voice';
    file_path?: string;
    extracted_text?: string;
    audio_duration?: number;
  }
): Promise<{ success: boolean; message?: Record<string, unknown>; error?: string }> {
  return requestJson(`${`/api/mobile/messages/send`}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      Authorization: `Bearer ${token}`,
      'Accept-Language': payload.target_language,
    },
    body: JSON.stringify({
      receiver_id: payload.receiver_id,
      content: payload.content,
      target_language: payload.target_language,
      message_type: payload.message_type || 'text',
      file_path: payload.file_path,
      extracted_text: payload.extracted_text,
      audio_duration: payload.audio_duration,
    }),
  });
}

export async function uploadImageForChat(token: string, payload: { uri: string; target_language: string }) {
  const candidates = await getBaseUrlCandidates();
  const ext = payload.uri.split('?')[0].split('.').pop()?.toLowerCase();
  const imageExt = ext && ['png', 'jpg', 'jpeg', 'gif', 'webp', 'heic', 'heif'].includes(ext) ? ext : 'jpg';
  const mime = imageExt === 'png' ? 'image/png' : imageExt === 'webp' ? 'image/webp' : 'image/jpeg';
  let lastError = 'Image upload failed';

  for (const baseUrl of candidates) {
    const formData = new FormData();
    formData.append('image', {
      uri: payload.uri,
      name: `image_${Date.now()}.${imageExt}`,
      type: mime,
    } as any);
    formData.append('target_language', payload.target_language);

    try {
      const response = await fetch(`${baseUrl}/api/mobile/upload/image`, {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      });

      const data = (await response.json().catch(() => ({}))) as {
        success?: boolean;
        file_path?: string;
        extracted_text?: string;
        translated_text?: string;
        error?: string;
      };

      if (response.ok && data.success) {
        try {
          await AsyncStorage.setItem(SERVER_BASE_URL_KEY, baseUrl);
        } catch (error) {
          console.warn('Unable to persist backend URL:', error);
        }
        return data;
      }

      lastError = data.error || `Image upload failed (${response.status})`;
    } catch (error) {
      lastError = error instanceof Error ? error.message : 'Image upload failed';
    }
  }

  throw new Error(lastError);
}

export async function uploadAudioForChat(
  token: string,
  payload: { uri: string; target_language: string; source_language: string }
) {
  const candidates = await getBaseUrlCandidates();
  const ext = payload.uri.split('?')[0].split('.').pop()?.toLowerCase();
  const audioExt = ext && ['mp3', 'wav', 'ogg', 'webm', 'm4a'].includes(ext) ? ext : 'm4a';
  const mimeByExt: Record<string, string> = {
    mp3: 'audio/mpeg',
    wav: 'audio/wav',
    ogg: 'audio/ogg',
    webm: 'audio/webm',
    m4a: 'audio/mp4',
  };
  let lastError = 'Audio upload failed';

  for (const baseUrl of candidates) {
    const formData = new FormData();
    formData.append('audio', {
      uri: payload.uri,
      name: `audio_${Date.now()}.${audioExt}`,
      type: mimeByExt[audioExt] || 'audio/mp4',
    } as any);
    formData.append('target_language', payload.target_language);
    formData.append('source_language', payload.source_language);

    try {
      const response = await fetch(`${baseUrl}/api/mobile/upload/audio`, {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      });

      const data = (await response.json().catch(() => ({}))) as {
        success?: boolean;
        file_path?: string;
        duration?: number;
        extracted_text?: string;
        translated_text?: string;
        translated_audio_path?: string;
        error?: string;
      };

      if (response.ok && data.success) {
        try {
          await AsyncStorage.setItem(SERVER_BASE_URL_KEY, baseUrl);
        } catch (error) {
          console.warn('Unable to persist backend URL:', error);
        }
        return data;
      }

      lastError = data.error || `Audio upload failed (${response.status})`;
    } catch (error) {
      lastError = error instanceof Error ? error.message : 'Audio upload failed';
    }
  }

  throw new Error(lastError);
}

export async function updatePreferredLanguage(token: string, language: string): Promise<{
  success: boolean;
  message?: string;
  error?: string;
}> {
  return requestJson(`/api/mobile/language`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      Authorization: `Bearer ${token}`,
      'Accept-Language': language,
    },
    body: JSON.stringify({ preferred_language: language, language }),
  });
}

export async function getMyProfile(token: string): Promise<{
  success: boolean;
  user?: {
    id: number;
    email: string;
    username: string;
    preferred_language?: 'en' | 'ar' | 'fr' | 'es' | 'tr' | string;
  };
  error?: string;
}> {
  return requestJson(`/api/auth/me`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      Authorization: `Bearer ${token}`,
    },
  });
}

export { DEFAULT_API_BASE_URL, SERVER_BASE_URL_KEY };
