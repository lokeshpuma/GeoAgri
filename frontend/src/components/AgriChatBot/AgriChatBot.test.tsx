import { describe, it, expect, vi, afterEach } from 'vitest';
import { render, screen, fireEvent, cleanup } from '@testing-library/react';
import { AgriChatBot } from './AgriChatBot';

afterEach(cleanup);

const mockWorkflowState = {
  isChatOpen: true,
  setIsChatOpen: vi.fn(),
  report: null as any,
  formData: {
    pointPt: [76.44, 12.92] as [number, number], // [lon, lat]
    areaHa: 0,
    polygonPts: [],
  },
  detectedLocation: null as any,
};

vi.mock('../../context/WorkflowContext', () => ({
  useWorkflow: () => mockWorkflowState,
}));

describe('AgriChatBot (PRD v4.0 P0-9 truth fixes)', () => {
  it('displays coordinates in [lat, lon] order from formData.pointPt ([lon, lat])', () => {
    render(<AgriChatBot />);
    const bannerText = document.body.textContent || '';
    expect(bannerText).toContain('12.92°N');
    expect(bannerText).toContain('76.44°E');
  });

  it('never fabricates field telemetry when no report has been generated', () => {
    render(<AgriChatBot />);
    const input = screen.getByPlaceholderText(/ask about/i);
    fireEvent.change(input, { target: { value: "Explain my active field's values" } });
    fireEvent.submit(input.closest('form')!);

    return new Promise<void>((resolve) => {
      setTimeout(() => {
        const text = document.body.textContent || '';
        for (const fake of ['0.59', '1.56', '13.2893', '75.9122', '2.85', '940', '5.92', '1053']) {
          expect(text).not.toContain(fake);
        }
        expect(text.toLowerCase()).toContain('not available');
        resolve();
      }, 300);
    });
  });
});
