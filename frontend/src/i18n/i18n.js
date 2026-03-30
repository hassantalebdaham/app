import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import { translations } from './translations';

// Get saved language from localStorage or default to 'en'
const savedLanguage =
  localStorage.getItem('appLanguage') ||
  localStorage.getItem('app_language') ||
  localStorage.getItem('uiLanguage') ||
  'en';

i18n
  .use(initReactI18next)
  .init({
    resources: translations,
    lng: savedLanguage,
    fallbackLng: 'en',
    interpolation: {
      escapeValue: false
    }
  });

// Function to change language and update document direction
export const changeLanguage = (lang) => {
  i18n.changeLanguage(lang);
  localStorage.setItem('appLanguage', lang);
  localStorage.setItem('app_language', lang);
  localStorage.setItem('uiLanguage', lang);
  
  // Set RTL for Arabic
  if (lang === 'ar') {
    document.documentElement.setAttribute('dir', 'rtl');
    document.documentElement.setAttribute('lang', 'ar');
  } else {
    document.documentElement.setAttribute('dir', 'ltr');
    document.documentElement.setAttribute('lang', lang);
  }
};

// Initialize direction on load
if (savedLanguage === 'ar') {
  document.documentElement.setAttribute('dir', 'rtl');
  document.documentElement.setAttribute('lang', 'ar');
} else {
  document.documentElement.setAttribute('dir', 'ltr');
  document.documentElement.setAttribute('lang', savedLanguage);
}

export default i18n;
