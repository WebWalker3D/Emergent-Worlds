// Use the observer's terrain and sprites for a single, read-only snapshot.
// If the observer is unavailable, the dated archive image remains in place.
(async () => {
  const centers = {
    Orchards: [17, 33], Woodlands: [49, 19], Quarry: [84, 25],
    Market: [29, 69], Commons: [55, 50], Harbor: [80, 74]
  };
  try {
    const response = await fetch('/live/api/world', { credentials: 'omit', cache: 'no-store' });
    if (!response.ok) return;
    const { world, people } = await response.json();
    const canvas = document.querySelector('#village');
    window.drawVillage(canvas, world);
    const ctx = canvas.getContext('2d');
    ctx.imageSmoothingEnabled = false;
    const residents = people.filter(p => (p.town || 'Alderfall') === 'Alderfall');
    const images = await Promise.all(residents.map(async person => {
      const image = new Image();
      image.src = window.sprite(person);
      await image.decode();
      return { person, image };
    }));
    for (const [place, [cx, cy]] of Object.entries(centers)) {
      const group = images.filter(item => item.person.place === place);
      const cols = Math.min(13, Math.ceil(Math.sqrt(group.length * 1.65)));
      group.forEach(({ person, image }, index) => {
        const row = Math.floor(index / cols);
        const n = Math.min(cols, group.length - row * cols);
        const x = cx + (index % cols - (n - 1) / 2) * Math.min(2.85, 22 / cols) + Math.sin(person.id * 47) * .64;
        const y = cy + row * Math.min(4.15, 12 / Math.ceil(group.length / cols)) + Math.sin(person.id * 92) * 1.15;
        ctx.drawImage(image, Math.round(x * canvas.width / 100) - 4, Math.round(y * canvas.height / 100) - 6, 8, 12);
      });
    }
    document.querySelector('#town').textContent = world.names?.labels?.Alderfall || 'Alderfall';
    document.querySelector('#snapshot').textContent = 'Day ' + world.day + ' · ' + world.season + ' · ' + world.phase;
    document.querySelector('#archive').hidden = true;
    canvas.hidden = false;
  } catch {
    // The live view link and historical overview work without this enhancement.
  }
})();
