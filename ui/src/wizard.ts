// Pure state for the onboarding wizard (tested in wizard.test.ts).
export const WIZARD_KEY = "wizard-dismissed-v1";

export interface Store {
  getItem(k: string): string | null;
  setItem(k: string, v: string): void;
}

export function shouldShowWizard(store: Store | null): boolean {
  try {
    return store?.getItem(WIZARD_KEY) !== "1";
  } catch {
    return true;
  }
}

export function dismissWizard(store: Store | null, forever: boolean): void {
  if (!forever) return;
  try {
    store?.setItem(WIZARD_KEY, "1");
  } catch {
    /* storage unavailable: the wizard simply shows again next time */
  }
}

export function nextStep(i: number, total: number): number | null {
  return i + 1 < total ? i + 1 : null;
}

export function prevStep(i: number): number {
  return Math.max(0, i - 1);
}
