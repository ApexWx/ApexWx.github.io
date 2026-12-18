// Derive the seven-day display range from the actual forecast headings.
function updateForecastDateRange(container) {
  const target = container.querySelector('#forecast-date-range');
  const headings = Array.from(container.querySelectorAll('strong'));
  const short = headings.find(h => h.textContent.trim().startsWith('Short-Term:'));
  const medium = headings.find(h => h.textContent.trim().startsWith('Medium-Range:'));
  if (!target || !short || !medium) return;

  const months = ['January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'];
  const weekdays = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  const parse = text => Array.from(text.matchAll(/(Sunday|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday),\s+([A-Za-z]+)\s+(\d{1,2})/g),
    m => ({ weekday: weekdays.indexOf(m[1]), month: months.indexOf(m[2]), day: Number(m[3]) }));
  const a = parse(short.textContent), b = parse(medium.textContent);
  if (a.length !== 2 || b.length !== 2) return;
  const dates = [...a, ...b];
  if (dates.some(d => d.month < 0 || d.day < 1 || d.day > 31)) return;

  const now = new Date();
  const year = Number(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric' }).format(now));
  const candidates = [year - 1, year, year + 1].map(y => {
    const start = new Date(Date.UTC(y, a[0].month, a[0].day));
    const offsets = [0, 2, 3, 6];
    const valid = dates.every((d, i) => {
      const x = new Date(start.getTime() + offsets[i] * 86400000);
      return x.getUTCMonth() === d.month && x.getUTCDate() === d.day && x.getUTCDay() === d.weekday;
    });
    return valid ? start : null;
  }).filter(Boolean).sort((x, y) => Math.abs(x - now) - Math.abs(y - now));
  if (!candidates.length) return;
  const start = candidates[0];
  const end = new Date(start.getTime() + 6 * 86400000);
  const label = d => months[d.getUTCMonth()] + ' ' + d.getUTCDate();
  target.textContent = label(start) + (start.getUTCFullYear() !== end.getUTCFullYear() ? ', ' + start.getUTCFullYear() : '') + ' — ' + label(end) + ', ' + end.getUTCFullYear();
}

document.addEventListener("DOMContentLoaded", () => {
  const partials = [
    { id: "weekly-outlook",           file: "weekly-outlook.html",      fallback: "Unable to load weekly outlook." },
    { id: "us-national-outlook-text", file: "us-national-outlook.html", fallback: "Unable to load national outlook." },
    { id: "left-column",              file: "left-sidebar.html",        fallback: "" },
    { id: "right-column",             file: "right-sidebar.html",       fallback: "" }
  ];

  const cacheBuster = Date.now();

  partials.forEach(({ id, file, fallback }) => {
    const container = document.getElementById(id);
    if (!container) return;

    fetch(`${file}?t=${cacheBuster}`)
      .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.text();
      })
      .then(html => {
        container.innerHTML = html;
        if (id === "weekly-outlook") updateForecastDateRange(container);
      })
      .catch(error => {
        console.error(`Error loading ${file}:`, error);
        if (fallback) container.textContent = fallback;
      });
  });
});