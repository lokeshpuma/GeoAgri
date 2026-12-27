import React, { useState } from 'react';
import { AppLang, t } from '../../i18n/translations';

export interface FeedbackButtonProps {
  reportId?: string;
  context?: Record<string, unknown>;
  lang?: AppLang;
  apiBaseUrl?: string;
}

export const FeedbackButton: React.FC<FeedbackButtonProps> = ({
  reportId,
  context,
  lang = 'en',
  apiBaseUrl = 'http://localhost:8000/api/v1',
}) => {
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState('');
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim()) return;
    try {
      await fetch(`${apiBaseUrl}/feedback`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          report_id: reportId ?? null,
          kind: 'wrong_result',
          message: message.trim(),
          context: context ?? {},
        }),
      });
    } catch {
      // Keep UI responsive even offline
    }
    setSubmitted(true);
    setOpen(false);
  };

  if (submitted) {
    return <span role="status">{t('feedback_sent', lang)}</span>;
  }

  return (
    <div>
      <button type="button" onClick={() => setOpen((v) => !v)}>
        {t('report_wrong', lang)}
      </button>
      {open && (
        <form onSubmit={handleSubmit}>
          <textarea
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Describe what looks wrong..."
            aria-label="Describe what looks wrong"
          />
          <button type="submit" disabled={!message.trim()}>
            Submit
          </button>
        </form>
      )}
    </div>
  );
};
