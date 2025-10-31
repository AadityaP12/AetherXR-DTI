// utils.js

// Function to get font size scale
export const getFontSizeScale = (size) => {
  switch (size) {
    case 'small': return '0.85';
    case 'medium': return '1';
    case 'large': return '1.15';
    case 'x-large': return '1.3';
    default: return '1';
  }
};

// Function to adjust color brightness
export const adjustColorBrightness = (hex, percent) => {
  if (!hex || typeof hex !== 'string' || !hex.startsWith('#')) return '#6a11cb'; // fallback
  let r = parseInt(hex.substring(1, 3), 16);
  let g = parseInt(hex.substring(3, 5), 16);
  let b = parseInt(hex.substring(5, 7), 16);
  r = Math.min(255, r + percent);
  g = Math.min(255, g + percent);
  b = Math.min(255, b + percent);
  return `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${b.toString(16).padStart(2, '0')}`;
};


// Function to apply theme to the document
export const applyTheme = (theme, accent = '#6a11cb') => {
  document.body.className = '';
  document.body.setAttribute('data-theme', theme);

  // Optional: treat calm as light or dark based on preference
  if (theme === 'dark') {
    document.body.classList.add('dark-mode');
  } else if (theme === 'calm') {
    // You can pick calm as a soft variant (light mode + soft accent)
    document.body.classList.add('calm-mode'); // Optional, if you define .calm-mode
  }

  const lighterColor = adjustColorBrightness(accent, 40);
  document.documentElement.style.setProperty('--primary-color', accent);
  document.documentElement.style.setProperty('--primary-gradient', `linear-gradient(45deg, ${accent} 0%, ${lighterColor} 100%)`);
};

