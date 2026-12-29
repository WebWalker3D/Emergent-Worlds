// Render the current town off the main thread using the live observer's artwork.
importScripts('/live/map.js?v=2', '/live/portraits.js?v=2');

self.onmessage = ({ data: { world, people } }) => {
  const centers = {
    Orchards: [17, 33], Woodlands: [49, 19], Quarry: [84, 25],
    Market: [29, 69], Commons: [55, 50], Harbor: [80, 74]
  };
  const canvas = new OffscreenCanvas(560, 320);
  self.drawVillage(canvas, world);
  const ctx = canvas.getContext('2d');
  ctx.imageSmoothingEnabled = false;
  const residents = people.filter(p => (p.town || 'Alderfall') === 'Alderfall');
  for (const [place, [cx, cy]] of Object.entries(centers)) {
    const group = residents.filter(person => person.place === place);
    const cols = Math.min(13, Math.ceil(Math.sqrt(group.length * 1.65)));
    group.forEach((person, index) => {
      const row = Math.floor(index / cols);
      const n = Math.min(cols, group.length - row * cols);
      const x = cx + (index % cols - (n - 1) / 2) * Math.min(2.85, 22 / cols) + Math.sin(person.id * 47) * .64;
      const y = cy + row * Math.min(4.15, 12 / Math.ceil(group.length / cols)) + Math.sin(person.id * 92) * 1.15;
      ctx.drawImage(self.sprite(person), Math.round(x * canvas.width / 100) - 4, Math.round(y * canvas.height / 100) - 6, 8, 12);
    });
  }
  const image = canvas.transferToImageBitmap();
  self.postMessage(image, [image]);
};
