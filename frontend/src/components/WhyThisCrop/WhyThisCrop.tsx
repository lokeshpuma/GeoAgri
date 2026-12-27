import React from 'react';
import { AppLang, t } from '../../i18n/translations';

export interface ExplainFactor {
  name: string;
  value: number;
  unit: string;
  need: string;
  effect: 'positive' | 'negative';
  contribution: number;
  source: string;
  date: string;
}

export interface WhyThisCropProps {
  cropName: string;
  confidence: 'high' | 'medium' | 'low';
  factors: ExplainFactor[];
  limits: string[];
  whatWouldChangeIt: string[];
  missingData: string[];
  lang?: AppLang;
}

export const WhyThisCrop: React.FC<WhyThisCropProps> = ({
  cropName,
  confidence,
  factors,
  limits,
  whatWouldChangeIt,
  missingData,
  lang = 'en',
}) => {
  return (
    <section aria-label={t('why_this_crop', lang)} data-testid="why-this-crop">
      <h4>
        {t('why_this_crop', lang)} — {cropName} ({confidence})
      </h4>

      {factors.length > 0 ? (
        <ul>
          {factors.map((f) => {
            const pct = Math.min(100, Math.round(Math.abs(f.contribution) * 200));
            return (
              <li key={f.name}>
                <span>
                  {f.name}: {f.value} {f.unit} (need {f.need}) [{f.source}]
                </span>
                <progress max={100} value={pct} aria-label={`${f.name} contribution`} />
              </li>
            );
          })}
        </ul>
      ) : (
        <p>{t('not_available', lang)}</p>
      )}

      {limits.length > 0 && (
        <ul>
          {limits.map((lim, i) => (
            <li key={i}>{lim}</li>
          ))}
        </ul>
      )}

      {whatWouldChangeIt.length > 0 && (
        <div>
          <strong>{t('what_would_change', lang)}:</strong>
          <ul>
            {whatWouldChangeIt.map((w, i) => (
              <li key={i}>{w}</li>
            ))}
          </ul>
        </div>
      )}

      {missingData.length > 0 && (
        <p>
          <strong>{t('missing_data', lang)}:</strong> {missingData.join(', ')}
        </p>
      )}
    </section>
  );
};
