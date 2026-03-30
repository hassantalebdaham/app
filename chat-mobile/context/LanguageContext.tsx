import AsyncStorage from '@react-native-async-storage/async-storage';
import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';

type LanguageCode = 'en' | 'ar' | 'fr' | 'es' | 'tr';

type TranslationMap = Record<string, string>;

type LanguageContextValue = {
  appLanguage: LanguageCode;
  setAppLanguage: (lang: LanguageCode) => Promise<void>;
  t: (key: string) => string;
  isRTL: boolean;
  loadingLanguage: boolean;
};

const LANGUAGE_KEY = 'appLanguage';

const dictionary: Record<LanguageCode, TranslationMap> = {
  en: {
    appTitle: 'Smart Chat',
    login: 'Login',
    signup: 'Sign Up',
    username: 'Username',
    email: 'Email',
    password: 'Password',
    confirmPassword: 'Confirm Password',
    chooseLanguage: 'Language',
    noAccount: "Don't have an account?",
    hasAccount: 'Already have an account?',
    openSignup: 'Create account',
    openLogin: 'Back to login',
    loginNow: 'Sign In',
    signupNow: 'Create Account',
    translate: 'Translate',
    sourceText: 'Source text',
    translatedText: 'Translated text',
    enterText: 'Enter text',
    chatSubtitle: 'Translation target follows selected app language',
    chats: 'Chats',
    chat: 'Chat',
    settings: 'Settings',
    send: 'Send',
    logout: 'Logout',
    error: 'Error',
  },
  ar: {
    appTitle: 'الدردشة الذكية',
    login: 'تسجيل الدخول',
    signup: 'إنشاء حساب',
    username: 'اسم المستخدم',
    email: 'البريد الإلكتروني',
    password: 'كلمة المرور',
    confirmPassword: 'تأكيد كلمة المرور',
    chooseLanguage: 'اللغة',
    noAccount: 'ليس لديك حساب؟',
    hasAccount: 'لديك حساب بالفعل؟',
    openSignup: 'إنشاء حساب',
    openLogin: 'العودة للدخول',
    loginNow: 'دخول',
    signupNow: 'تسجيل',
    translate: 'ترجمة',
    sourceText: 'النص الأصلي',
    translatedText: 'النص المترجم',
    enterText: 'اكتب النص',
    chatSubtitle: 'لغة الترجمة تتبع لغة التطبيق المختارة',
    chats: 'الدردشات',
    chat: 'المحادثة',
    settings: 'الإعدادات',
    send: 'إرسال',
    logout: 'تسجيل الخروج',
    error: 'خطأ',
  },
  fr: {
    appTitle: 'Chat Intelligent',
    login: 'Connexion',
    signup: 'Inscription',
    username: "Nom d'utilisateur",
    email: 'Email',
    password: 'Mot de passe',
    confirmPassword: 'Confirmer le mot de passe',
    chooseLanguage: 'Langue',
    noAccount: "Pas de compte ?",
    hasAccount: 'Vous avez deja un compte ?',
    openSignup: 'Creer un compte',
    openLogin: 'Retour connexion',
    loginNow: 'Se connecter',
    signupNow: 'Creer un compte',
    translate: 'Traduire',
    sourceText: 'Texte source',
    translatedText: 'Texte traduit',
    enterText: 'Entrez le texte',
    chatSubtitle: "La langue cible suit la langue de l'application",
    chats: 'Discussions',
    chat: 'Discussion',
    settings: 'Parametres',
    send: 'Envoyer',
    logout: 'Deconnexion',
    error: 'Erreur',
  },
  es: {
    appTitle: 'Chat Inteligente',
    login: 'Iniciar sesion',
    signup: 'Registrarse',
    username: 'Usuario',
    email: 'Correo',
    password: 'Contrasena',
    confirmPassword: 'Confirmar contrasena',
    chooseLanguage: 'Idioma',
    noAccount: 'No tienes cuenta?',
    hasAccount: 'Ya tienes cuenta?',
    openSignup: 'Crear cuenta',
    openLogin: 'Volver al inicio',
    loginNow: 'Entrar',
    signupNow: 'Crear cuenta',
    translate: 'Traducir',
    sourceText: 'Texto original',
    translatedText: 'Texto traducido',
    enterText: 'Escribe texto',
    chatSubtitle: 'El idioma objetivo sigue el idioma de la app',
    chats: 'Chats',
    chat: 'Chat',
    settings: 'Configuracion',
    send: 'Enviar',
    logout: 'Cerrar sesion',
    error: 'Error',
  },
  tr: {
    appTitle: 'Akilli Sohbet',
    login: 'Giris',
    signup: 'Kayit Ol',
    username: 'Kullanici adi',
    email: 'E-posta',
    password: 'Sifre',
    confirmPassword: 'Sifreyi dogrula',
    chooseLanguage: 'Dil',
    noAccount: 'Hesabin yok mu?',
    hasAccount: 'Zaten hesabin var mi?',
    openSignup: 'Hesap olustur',
    openLogin: 'Girise don',
    loginNow: 'Giris yap',
    signupNow: 'Kayit ol',
    translate: 'Cevir',
    sourceText: 'Kaynak metin',
    translatedText: 'Ceviri',
    enterText: 'Metin gir',
    chatSubtitle: 'Ceviri hedef dili uygulama dilini takip eder',
    chats: 'Sohbetler',
    chat: 'Sohbet',
    settings: 'Ayarlar',
    send: 'Gonder',
    logout: 'Cikis',
    error: 'Hata',
  },
};

const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [appLanguage, setAppLanguageState] = useState<LanguageCode>('en');
  const [loadingLanguage, setLoadingLanguage] = useState(true);

  useEffect(() => {
    const loadLanguage = async () => {
      try {
        const stored = await AsyncStorage.getItem(LANGUAGE_KEY);
        if (stored && ['en', 'ar', 'fr', 'es', 'tr'].includes(stored)) {
          setAppLanguageState(stored as LanguageCode);
        } else {
          // Force English fallback if storage is empty or invalid.
          setAppLanguageState('en');
        }
      } catch (error) {
        // Do not block app bootstrap if AsyncStorage is unavailable.
        console.warn('Language storage read failed:', error);
        setAppLanguageState('en');
      } finally {
        setLoadingLanguage(false);
      }
    };

    loadLanguage();
  }, []);

  const setAppLanguage = async (lang: LanguageCode) => {
    setAppLanguageState(lang);
    try {
      await AsyncStorage.setItem(LANGUAGE_KEY, lang);
    } catch (error) {
      console.warn('Language storage write failed:', error);
    }
  };

  const value = useMemo<LanguageContextValue>(
    () => ({
      appLanguage,
      setAppLanguage,
      t: (key: string) => dictionary[appLanguage][key] ?? key,
      isRTL: appLanguage === 'ar',
      loadingLanguage,
    }),
    [appLanguage, loadingLanguage]
  );

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error('useLanguage must be used inside LanguageProvider');
  }
  return context;
}

export const MOBILE_LANGUAGES: Array<{ code: LanguageCode; label: string }> = [
  { code: 'en', label: 'English' },
  { code: 'ar', label: 'Arabic' },
  { code: 'fr', label: 'French' },
  { code: 'es', label: 'Spanish' },
  { code: 'tr', label: 'Turkish' },
];
