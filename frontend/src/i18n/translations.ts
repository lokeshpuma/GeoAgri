export type AppLang = 'en' | 'kn';

export const TRANSLATIONS: Record<AppLang, Record<string, string>> = {
  en: {
    app_title: 'GeoAgri AI',
    scope_notice: 'Karnataka focus. Other regions: Experimental climate match only.',
    disclaimer:
      'Decision support only. Not a legal land record, survey, or a substitute for advice from a local agriculture officer.',
    why_this_crop: 'Why this crop?',
    missing_data: 'Missing data',
    what_would_change: 'What would change this',
    report_wrong: 'This is wrong',
    feedback_sent: 'Thank you — feedback recorded.',
    crop_calendar: 'Crop Calendar (Weekly Tasks)',
    sowing_date: 'Sowing date',
    server_waking: 'Server is waking up (first request may take up to 40s)...',
    not_available: 'Not available',
    ndvi_plain: 'Crop greenness (NDVI)',
    status_live: 'Live',
    status_estimated: 'Estimated',
    status_user: 'User-entered',
    status_unavailable: 'Unavailable',
  },
  kn: {
    app_title: 'ಜಿಯೋಅಗ್ರಿ ಎಐ',
    scope_notice: 'ಕರ್ನಾಟಕಕ್ಕೆ ಆದ್ಯತೆ. ಇತರ ಪ್ರದೇಶಗಳು: ಪ್ರಾಯೋಗಿಕ ಹವಾಮಾನ ಹೊಂದಾಣಿಕೆ ಮಾತ್ರ.',
    disclaimer:
      'ಇದು ನಿರ್ಧಾರ ಸಹಾಯ ಮಾತ್ರ. ಕಾನೂನುಬದ್ಧ ಭೂ ದಾಖಲೆ, ಸರ್ವೆ ಅಥವಾ ಸ್ಥಳೀಯ ಕೃಷಿ ಅಧಿಕಾರಿಯ ಸಲಹೆಗೆ ಪರ್ಯಾಯವಲ್ಲ.',
    why_this_crop: 'ಈ ಬೆಳೆ ಏಕೆ?',
    missing_data: 'ಲಭ್ಯವಿಲ್ಲದ ಮಾಹಿತಿ',
    what_would_change: 'ಇದನ್ನು ಏನು ಬದಲಾಯಿಸುತ್ತದೆ',
    report_wrong: 'ಇದು ತಪ್ಪಾಗಿದೆ',
    feedback_sent: 'ಧನ್ಯವಾದಗಳು — ಪ್ರತಿಕ್ರಿಯೆ ದಾಖಲಾಗಿದೆ.',
    crop_calendar: 'ಬೆಳೆ ವೇಳಾಪಟ್ಟಿ (ವಾರದ ಕೆಲಸಗಳು)',
    sowing_date: 'ಬಿತ್ತನೆ ದಿನಾಂಕ',
    server_waking: 'ಸರ್ವರ್ ಪ್ರಾರಂಭವಾಗುತ್ತಿದೆ (ಮೊದಲ ವಿನಂತಿಗೆ 40 ಸೆಕೆಂಡ್‌ಗಳು ಬೇಕಾಗಬಹುದು)...',
    not_available: 'ಲಭ್ಯವಿಲ್ಲ',
    ndvi_plain: 'ಬೆಳೆಯ ಹಸಿರುತನ (NDVI)',
    status_live: 'ನೇರ',
    status_estimated: 'ಅಂದಾಜು',
    status_user: 'ಬಳಕೆದಾರರು ನಮೂದಿಸಿದ',
    status_unavailable: 'ಲಭ್ಯವಿಲ್ಲ',
  },
};

export function t(key: string, lang: AppLang = 'en'): string {
  return TRANSLATIONS[lang]?.[key] || TRANSLATIONS.en[key] || key;
}
