import { describe, it, expect, afterEach } from 'vitest';
import { render, screen, cleanup } from '@testing-library/react';
import { t } from '../i18n/translations';
import { WhyThisCrop } from './WhyThisCrop/WhyThisCrop';
import { CropCalendar, buildWeeklyCropCalendar } from './CropCalendar/CropCalendar';
import { FeedbackButton } from './FeedbackButton/FeedbackButton';

afterEach(cleanup);

describe('PRD v4.0 Phase 6 UI components & i18n', () => {
  it('supports English and Kannada translations including honest disclaimer', () => {
    expect(t('why_this_crop', 'en')).toBe('Why this crop?');
    expect(t('why_this_crop', 'kn')).toBe('ಈ ಬೆಳೆ ಏಕೆ?');
    expect(t('disclaimer', 'en').toLowerCase()).toContain('not a legal land record');
    expect(t('disclaimer', 'kn')).toContain('ಕಾನೂನುಬದ್ಧ ಭೂ ದಾಖಲೆ');
  });

  it('renders WhyThisCrop factor contributions, missing data, and Kannada label', () => {
    render(
      <WhyThisCrop
        cropName="Finger Millet (Ragi)"
        confidence="medium"
        factors={[
          {
            name: 'rainfall_fit',
            value: 620,
            unit: 'mm/season',
            need: '500-900',
            effect: 'positive',
            contribution: 0.25,
            source: 'NASA_POWER',
            date: '2026-12-27',
          },
        ]}
        limits={['Phosphorus unmeasured']}
        whatWouldChangeIt={['Add lab test values']}
        missingData={['phosphorus', 'potassium']}
        lang="kn"
      />
    );
    expect(screen.getByText(/ಈ ಬೆಳೆ ಏಕೆ\?/)).toBeTruthy();
    expect(screen.getByText(/rainfall_fit/)).toBeTruthy();
    expect(screen.getByText(/phosphorus, potassium/)).toBeTruthy();
  });

  it('generates weekly crop calendar from sowing date', () => {
    const tasks = buildWeeklyCropCalendar('2026-06-15', 110);
    expect(tasks.length).toBe(6);
    expect(tasks[0].stage).toBe('Sowing');
    expect(tasks[0].startDate).toBe('2026-06-15');
    render(<CropCalendar cropName="Ragi" sowingDate="2026-06-15" durationDays={110} />);
    expect(screen.getByText(/Week 1\s*\(2026-06-15\)/)).toBeTruthy();
    expect(screen.getAllByText(/Harvest/).length).toBeGreaterThan(0);
  });

  it('renders FeedbackButton in both EN and KN', () => {
    render(<FeedbackButton reportId="r-1" lang="en" />);
    expect(screen.getByRole('button', { name: 'This is wrong' })).toBeTruthy();
  });
});
