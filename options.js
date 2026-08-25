// options.js — reads and writes the single 'fpc' settings object in chrome.storage.sync.
// content.js re-validates everything saved here, so this side only has to be reasonable.

const DEFAULTS = {
  format: 'image/webp',
  quality: 0.92,
  outputScale: 1,
  settleDelay: 90,
  firstSettleDelay: 350,
  imageWaitMax: 600,
  freezeAnimations: true,
  maxFrames: 400,
  hideSelectors: [],
  debug: false
};

const NUMBER_KEYS = ['quality', 'settleDelay', 'firstSettleDelay', 'imageWaitMax', 'maxFrames'];
const BOOL_KEYS = ['freezeAnimations', 'debug'];
const $ = (id) => document.getElementById(id);

function render(cfg) {
  for (const key of NUMBER_KEYS) $(key).value = cfg[key];
  for (const key of BOOL_KEYS) $(key).checked = cfg[key];
  $('format').value = cfg.format;
  $('outputScale').value = String(cfg.outputScale);
  $('hideSelectors').value = (cfg.hideSelectors || []).join('\n');
  syncQualityLabel();
}

function collect() {
  const out = {
    format: $('format').value,
    outputScale: $('outputScale').value === 'native' ? 'native' : 1,
    hideSelectors: $('hideSelectors').value
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean)
  };
  for (const key of NUMBER_KEYS) {
    const n = Number($(key).value);
    out[key] = Number.isFinite(n) ? n : DEFAULTS[key];
  }
  for (const key of BOOL_KEYS) out[key] = $(key).checked;
  return out;
}

// Quality is meaningless for PNG, so the slider says so rather than lying.
function syncQualityLabel() {
  const png = $('format').value === 'image/png';
  $('quality').disabled = png;
  $('qualityOut').textContent = png ? 'lossless' : Number($('quality').value).toFixed(2);
}

let statusTimer = null;
function status(text) {
  $('status').textContent = text;
  clearTimeout(statusTimer);
  statusTimer = setTimeout(() => ($('status').textContent = ''), 2000);
}

async function save() {
  try {
    await chrome.storage.sync.set({ fpc: collect() });
    status('Saved');
  } catch (err) {
    // sync storage is quota'd and can be turned off entirely.
    status('Could not save: ' + (err && err.message ? err.message : err));
  }
}

$('format').addEventListener('change', syncQualityLabel);
$('quality').addEventListener('input', syncQualityLabel);
$('save').addEventListener('click', save);
$('reset').addEventListener('click', () => {
  render(DEFAULTS);
  save();
});

chrome.storage.sync.get('fpc').then(
  (bag) => render({ ...DEFAULTS, ...(bag && bag.fpc) }),
  () => render(DEFAULTS)
);
