// Prioritize the lightweight archive image. A live snapshot is optional.
window.addEventListener('load', () => {
  if (navigator.connection?.saveData) return;
  if (window.requestIdleCallback) {
    window.requestIdleCallback(showSettlement, { timeout: 1500 });
  } else {
    showSettlement();
  }
}, { once: true });

async function showSettlement() {
  if (!window.Worker || !window.OffscreenCanvas) return;
  let worker;
  try {
    const response = await fetch('/live/api/world', { credentials: 'omit', cache: 'no-store' });
    if (!response.ok) return;
    const { world, people } = await response.json();
    worker = new Worker('/settlement.js');
    const image = await new Promise((resolve, reject) => {
      worker.onmessage = event => resolve(event.data);
      worker.onerror = reject;
      worker.postMessage({ world, people });
    });
    const canvas = document.querySelector('#village');
    canvas.getContext('2d').drawImage(image, 0, 0);
    image.close();
    document.querySelector('#town').textContent = world.names?.labels?.Alderfall || 'Alderfall';
    document.querySelector('#snapshot').textContent = 'Day ' + world.day + ' · ' + world.season + ' · ' + world.phase;
    document.querySelector('#archive').hidden = true;
    canvas.hidden = false;
  } catch {
    // The live view link and historical overview work without this enhancement.
  } finally {
    worker?.terminate();
  }
}
