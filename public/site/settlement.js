// Render the current town off the main thread using the live observer's artwork.
importScripts(...['pixels', 'kit', 'layouts', 'portraits', 'actors', 'map'].map(name => `/live/${name}.js?v=15`));

self.onmessage = ({ data: { world, people } }) => {
  const canvas = new OffscreenCanvas(560, 320);
  self.drawVillage(canvas, world, 'Alderfall', people);
  const image = canvas.transferToImageBitmap();
  self.postMessage(image, [image]);
};
