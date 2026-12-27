import React from 'react';
import { AppLang, t } from '../../i18n/translations';

export interface CalendarTask {
  week: number;
  startDate: string;
  stage: string;
  task: string;
}

export function buildWeeklyCropCalendar(sowingDateIso: string, durationDays = 110): CalendarTask[] {
  const base = new Date(`${sowingDateIso}T00:00:00Z`);
  if (Number.isNaN(base.getTime())) return [];
  const totalWeeks = Math.max(4, Math.ceil(durationDays / 7));
  const stages: Array<{ pct: number; stage: string; task: string }> = [
    { pct: 0, stage: 'Sowing', task: 'Land preparation, seed treatment, and sowing.' },
    { pct: 0.15, stage: 'Emergence', task: 'Check germination, gap filling, and light irrigation if dry.' },
    { pct: 0.30, stage: 'Vegetative', task: 'First weeding/intercultivation and top-dressing per Soil Health Card.' },
    { pct: 0.55, stage: 'Flowering', task: 'Protect moisture at flowering; monitor pests (consult local KVK before sprays).' },
    { pct: 0.80, stage: 'Maturity', task: 'Reduce excess irrigation and watch for grain/fruit maturity.' },
    { pct: 0.95, stage: 'Harvest', task: 'Harvest at optimum moisture and dry safely before storage.' },
  ];

  const tasks: CalendarTask[] = [];
  for (const s of stages) {
    const week = Math.max(1, Math.min(totalWeeks, Math.round(s.pct * totalWeeks) + 1));
    const d = new Date(base.getTime() + (week - 1) * 7 * 86400 * 1000);
    tasks.push({
      week,
      startDate: d.toISOString().slice(0, 10),
      stage: s.stage,
      task: s.task,
    });
  }
  return tasks;
}

export interface CropCalendarProps {
  cropName: string;
  sowingDate: string;
  durationDays?: number;
  lang?: AppLang;
}

export const CropCalendar: React.FC<CropCalendarProps> = ({
  cropName,
  sowingDate,
  durationDays = 110,
  lang = 'en',
}) => {
  const tasks = buildWeeklyCropCalendar(sowingDate, durationDays);
  return (
    <section aria-label={t('crop_calendar', lang)}>
      <h4>
        {t('crop_calendar', lang)} — {cropName}
      </h4>
      {tasks.length === 0 ? (
        <p>{t('not_available', lang)}</p>
      ) : (
        <ol>
          {tasks.map((task) => (
            <li key={`${task.week}-${task.stage}`}>
              <strong>
                Week {task.week} ({task.startDate}) — {task.stage}:
              </strong>{' '}
              {task.task}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
};
