// Helpers for device.html, inserted by generate.py as {{device_js}}.

// Colors every drawn status bar like the top of its screenshot: the pixel
// just under the trimmed bar, near the left edge, or the bar's own
// data-color when config.json sets "statusbar_color". Text turns dark on
// a light bar. cropTop is in sourceWidth pixels.
function paintStatusBars(sourceWidth, cropTop) {
  for (const device of document.querySelectorAll('.device')) {
    const bar = device.querySelector('.statusbar');
    const img = device.querySelector('img.shot');
    const paint = () => {
      const ctx = document.createElement('canvas').getContext('2d');
      if (bar.dataset.color) {
        ctx.fillStyle = bar.dataset.color;
        ctx.fillRect(0, 0, 1, 1);
      } else {
        const scale = img.naturalWidth / sourceWidth;
        const x = Math.round(img.naturalWidth * 0.03);
        const y = Math.round(cropTop * scale) + 2;
        ctx.drawImage(img, x, y, 1, 1, 0, 0, 1, 1);
      }
      const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
      bar.style.background = `rgb(${r}, ${g}, ${b})`;
      bar.style.color = 0.299 * r + 0.587 * g + 0.114 * b > 150 ? '#111' : '#fff';
    };
    if (img.complete) paint();
    else img.addEventListener('load', paint);
  }
}

// A phone either fits the frame with room below it or runs clearly off
// the bottom. One that would only just fit, or be cut through its rounded
// corner, is narrowed until it fits with a margin. Headless Chrome only
// gives the page its final size after it has loaded, hence the resize.
function fitDevice() {
  const device = document.querySelector('.device');
  const fit = () => {
    device.style.removeProperty('--dw');
    const unit = Math.min(innerWidth, innerHeight) / 1080;
    const margin = 70 * unit;
    const rect = device.getBoundingClientRect();
    const cut = rect.bottom - innerHeight;
    const radius = parseFloat(getComputedStyle(device).borderBottomLeftRadius);
    if (cut <= -margin || cut >= radius * 1.2) return;
    const scale = (innerHeight - margin - rect.top) / rect.height;
    device.style.setProperty('--dw', `${rect.width * scale}px`);
  };
  addEventListener('load', fit);
  addEventListener('resize', fit);
}
