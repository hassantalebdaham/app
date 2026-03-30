import { createContext, useContext, useMemo, useState } from 'react';
import { changeLanguage } from '../i18n/i18n';

const LanguageContext = createContext(null);

const SUPPORTED_LANGUAGES = ['en', 'ar', 'fr', 'es', 'tr'];

const getInitialLanguage = () => {
  const saved =
    localStorage.getItem('appLanguage') ||
    localStorage.getItem('app_language') ||
    localStorage.getItem('uiLanguage') ||
    'en';

  return SUPPORTED_LANGUAGES.includes(saved) ? saved : 'en';
};

export const LanguageProvider = ({ children }) => {
  const [appLanguage, setAppLanguageState] = useState(getInitialLanguage);

  const setAppLanguage = (lang) => {
    const next = SUPPORTED_LANGUAGES.includes(lang) ? lang : 'en';
    setAppLanguageState(next);
    changeLanguage(next);
    localStorage.setItem('appLanguage', next);
    localStorage.setItem('app_language', next);
    localStorage.setItem('uiLanguage', next);
  };

  const value = useMemo(
    () => ({
      appLanguage,
      setAppLanguage,
    }),
    [appLanguage]
  );

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
};

export const useLanguage = () => {
  const context = useContext(LanguageContext);

  if (!context) {
    throw new Error('useLanguage must be used within a LanguageProvider');
  }

  return context;
};

export default LanguageContext;