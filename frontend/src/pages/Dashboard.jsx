import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { translateAPI } from '../api/api';

const Dashboard = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { appLanguage } = useLanguage();

  const [text, setText] = useState('');
  const [targetLanguage, setTargetLanguage] = useState(appLanguage || 'en');
  const [translation, setTranslation] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (appLanguage) {
      setTargetLanguage(appLanguage);
    }
  }, [appLanguage]);

  const languages = [
    { code: 'ar', name: t('arabic'), flag: '🇸🇦' },
    { code: 'en', name: t('english'), flag: '🇺🇸' },
    { code: 'fr', name: t('french'), flag: '🇫🇷' },
    { code: 'de', name: t('german'), flag: '🇩🇪' },
  ];

  const handleTranslate = async () => {
    if (!text.trim()) {
      setError(t('enterText'));
      return;
    }

    setError('');
    setLoading(true);

    try {
      const response = await translateAPI.translate(text, targetLanguage);
      setTranslation(response.translated_text || response.translated || response.result);
    } catch (err) {
      setError(err.response?.data?.error || 'Translation failed');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="dashboard-container">
      {/* Header */}
      <header className="dashboard-header">
        <div className="header-left">
          <h1>🌐 {t('appName')}</h1>
        </div>
        <div className="header-right">
          <span className="user-info">
            {t('welcome')}, {user?.email || 'User'}
          </span>
          <button onClick={handleLogout} className="btn btn-logout">
            {t('logout')}
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="dashboard-main">
        <div className="translate-card">
          <h2>{t('translateText')}</h2>

          {error && <div className="error-message">{error}</div>}

          {/* Input Area */}
          <div className="form-group">
            <label htmlFor="text">{t('enterText')}</label>
            <textarea
              id="text"
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={t('enterText')}
              rows={5}
            />
          </div>

          {/* Language Selection */}
          <div className="form-group">
            <label htmlFor="language">{t('selectLanguage')}</label>
            <select
              id="language"
              value={targetLanguage}
              onChange={(e) => setTargetLanguage(e.target.value)}
              className="language-select"
            >
              {languages.map((lang) => (
                <option key={lang.code} value={lang.code}>
                  {lang.flag} {lang.name}
                </option>
              ))}
            </select>
          </div>

          {/* Translate Button */}
          <button
            onClick={handleTranslate}
            className="btn btn-primary btn-translate"
            disabled={loading || !text.trim()}
          >
            {loading ? t('translating') : t('translate')}
          </button>

          {/* Translation Result */}
          <div className="translation-result">
            <h3>{t('translatedResult')}</h3>
            <div className="result-box">
              {translation ? (
                <p>{translation}</p>
              ) : (
                <p className="placeholder">{t('noTranslation')}</p>
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default Dashboard;
