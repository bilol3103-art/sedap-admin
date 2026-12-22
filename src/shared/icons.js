const svg = (paths) =>
  `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${paths}</svg>`;

export const icons = {
  home: svg('<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5"/><path d="M9 21v-6h6v6"/>'),
  orders: svg('<path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2"/><rect x="9" y="3" width="6" height="4" rx="1"/><path d="M9 12h6M9 16h4"/>'),
  foods: svg('<path d="M3 2v7c0 1.7 1.3 3 3 3h0c1.7 0 3-1.3 3-3V2"/><path d="M6 2v20"/><path d="M18 2v20"/><path d="M18 2c2.2 0 4 2.5 4 5.5S20.2 13 18 13"/>'),
  customers: svg('<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>'),
  analytics: svg('<path d="M3 3v18h18"/><path d="M7 14l4-4 4 4 5-6"/>'),
  reviews: svg('<path d="M12 2l3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21l1.2-6.8-5-4.9 6.9-1z"/>'),
  wallet: svg('<path d="M21 7V6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-1"/><path d="M17 11h4v4h-4a2 2 0 0 1 0-4z"/>'),
  calendar: svg('<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>'),
  chat: svg('<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>'),
  search: svg('<circle cx="11" cy="11" r="8"/><path d="M21 21l-4.3-4.3"/>'),
  bell: svg('<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>'),
  sun: svg('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>'),
  moon: svg('<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>'),
  logout: svg('<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>'),
  plus: svg('<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>'),
  menu: svg('<line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/>'),
  check: svg('<polyline points="20 6 9 17 4 12"/>'),
  x: svg('<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>'),
  money: svg('<line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>'),
  bag: svg('<path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/>'),
  edit: svg('<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>'),
  trash: svg('<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/>'),
};

const FOOD_THEMES = {
  plov: { bg: "linear-gradient(135deg, #ffe3b3, #ffb56b)", glyph: "🍚" },
  lagman: { bg: "linear-gradient(135deg, #ffd6d6, #ff8f8f)", glyph: "🍜" },
  skewer: { bg: "linear-gradient(135deg, #f9d5c0, #e88e6d)", glyph: "🍢" },
  somsa: { bg: "linear-gradient(135deg, #fce8b2, #f5c35e)", glyph: "🥟" },
  burger: { bg: "linear-gradient(135deg, #ffe0b2, #ffab40)", glyph: "🍔" },
  pizza: { bg: "linear-gradient(135deg, #ffcdd2, #ff7043)", glyph: "🍕" },
  salad: { bg: "linear-gradient(135deg, #c8f5df, #00b074)", glyph: "🥗" },
  soup: { bg: "linear-gradient(135deg, #fff1b8, #f7b801)", glyph: "🍲" },
  drink: { bg: "linear-gradient(135deg, #d1c4e9, #7e57c2)", glyph: "🍹" },
  tea: { bg: "linear-gradient(135deg, #c5e8dc, #26a69a)", glyph: "🍵" },
  cake: { bg: "linear-gradient(135deg, #f3e5f5, #ba68c8)", glyph: "🍰" },
  cheesecake: { bg: "linear-gradient(135deg, #fce4ec, #f06292)", glyph: "🍓" },
};

export function getFoodVisual(key) {
  return FOOD_THEMES[key] || FOOD_THEMES.plov;
}

export const FOOD_IMAGE_OPTIONS = [
  { key: "plov", label: "Osh / Palov" },
  { key: "lagman", label: "Lag‘mon" },
  { key: "skewer", label: "Shashlik" },
  { key: "somsa", label: "Somsa" },
  { key: "burger", label: "Burger" },
  { key: "pizza", label: "Pizza" },
  { key: "salad", label: "Salat" },
  { key: "soup", label: "Sho‘rva" },
  { key: "drink", label: "Limonad" },
  { key: "tea", label: "Choy" },
  { key: "cake", label: "Tiramisu / Tort" },
  { key: "cheesecake", label: "Chizkeyk" },
];
