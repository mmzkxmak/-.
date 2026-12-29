// Graphics/performance presets and user settings (pure data + storage helpers).

export const QUALITY_PRESETS = {
  smooth: {
    label: 'سلس فائق',
    renderScale: 0.5,      // fraction of native device pixels
    shadowMap: 512,
    shadowPCF: false,
    terrainSegments: 96,
    trees: 120,
    rocks: 60,
    msaa: 1,
    fxaa: false,
    fog: true,
  },
  medium: {
    label: 'متوسط',
    renderScale: 0.7,
    shadowMap: 1024,
    shadowPCF: false,
    terrainSegments: 128,
    trees: 220,
    rocks: 120,
    msaa: 1,
    fxaa: true,
    fog: true,
  },
  high: {
    label: 'عالي',
    renderScale: 0.85,
    shadowMap: 2048,
    shadowPCF: true,
    terrainSegments: 192,
    trees: 360,
    rocks: 200,
    msaa: 2,
    fxaa: true,
    fog: true,
  },
  ultra: {
    label: 'ألترا',
    renderScale: 1.0,
    shadowMap: 4096,
    shadowPCF: true,
    terrainSegments: 256,
    trees: 520,
    rocks: 320,
    msaa: 4,
    fxaa: true,
    fog: true,
  },
};

// fps: 0 means unlocked (render as fast as the display/device allows).
export const FPS_OPTIONS = [
  { value: 30, label: '30' },
  { value: 60, label: '60' },
  { value: 90, label: '90' },
  { value: 120, label: '120' },
  { value: 0, label: 'مفتوح (بدون قفل)' },
];

export const DEFAULT_SETTINGS = {
  quality: 'medium',
  fps: 60,
  sound: true,
  showStats: true,
};

const STORAGE_KEY = 'openworld.settings.v1';

export function loadSettings(storage = globalThis.localStorage) {
  try {
    const raw = storage && storage.getItem(STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    return sanitizeSettings({ ...DEFAULT_SETTINGS, ...parsed });
  } catch {
    return { ...DEFAULT_SETTINGS };
  }
}

export function saveSettings(settings, storage = globalThis.localStorage) {
  try {
    storage && storage.setItem(STORAGE_KEY, JSON.stringify(settings));
  } catch {
    /* storage may be unavailable; settings simply won't persist */
  }
}

/** Force values to valid options (protects against stale or corrupt storage). */
export function sanitizeSettings(s) {
  const out = { ...DEFAULT_SETTINGS, ...s };
  if (!QUALITY_PRESETS[out.quality]) out.quality = DEFAULT_SETTINGS.quality;
  if (!FPS_OPTIONS.some((o) => o.value === out.fps)) out.fps = DEFAULT_SETTINGS.fps;
  out.sound = !!out.sound;
  out.showStats = !!out.showStats;
  return out;
}
