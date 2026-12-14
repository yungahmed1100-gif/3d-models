// Levels follow the drawing's split: 14.4 m podium, amenity floor, 33 floors, terrace, crown.
export const FIRST = 13, TOP = 45, BASE = 18, PITCH = (115.8 - 18) / 33;
export const REFUGE = new Set([30, 40]);
export const FULL = TOP + 1;                       // slider position for the whole building
export const ffl = (level) => BASE + (level - FIRST) * PITCH;
export const CUT = 2.42;                           // plan cut height above floor level

// Positions and cameras in metres, Y up, south facade towards +Z.
export const VIEWS = {
  overview: { label: 'Whole tower', pos: [122, 62, 248], target: [0, 59, 0] },
  crown: { label: 'Crown', pos: [30, 139, 52], target: [0, 121, 0] },
  facade: { label: 'Facade', pos: [32, 64, 42], target: [9, 70, 4] },
  podium: { label: 'Podium', pos: [44, 27, 56], target: [4, 12, 2] },
  entrance: { label: 'Entrance', pos: [12, 3.2, 35], target: [0, 5.6, 8] },
};

export const NOTES = [
  { id: 'crown', at: [9.6, 125, 8.9], n: [0, 0, 1], title: 'Parametric crown screen', body: 'Overlapping perforated petals, back-lit at night.', pos: [26, 133, 44], target: [2, 123, 0] },
  { id: 'terrace', at: [17, 117.6, 7.2], n: [.5, .4, .8], title: 'Landscaped terrace', body: 'Planted roof terrace behind a glass balustrade, one on each wing.', pos: [40, 128, 26], target: [16, 116.5, 0] },
  { id: 'glazing', at: [0, 92, 7.4], n: [0, 0, 1], title: 'Low-iron curtain wall', body: 'Unitised glazing with slim vertical aluminium fins.', pos: [8, 90, 40], target: [0, 92, 6] },
  { id: 'fins', at: [10.6, 60, 9.9], n: [.1, 0, 1], title: 'Parametric facade fins', body: 'Champagne and aluminium ribs with integrated light lines.', pos: [26, 54, 38], target: [10, 60, 8] },
  { id: 'balcony', at: [20.2, 79, 4.8], n: [.8, 0, .6], title: 'Recessed balconies', body: 'Glass balustrades follow the rounded corner of each wing.', pos: [46, 84, 26], target: [17, 78, 2] },
  { id: 'refuge', at: [16.6, 69.8, 7.6], n: [.3, 0, 1], title: 'Refuge floor', body: 'Open louvred level with protected areas at both ends. Shown on levels 30 and 40.', level: 30 },
  { id: 'deck', at: [21, 16.2, 10.8], n: [.3, .5, .8], title: 'Podium landscape terrace', body: 'Planters and trees around the recessed amenity floor.', pos: [42, 27, 36], target: [17, 15.5, 4] },
  { id: 'stone', at: [-22.5, 12.2, 12.6], n: [-.2, 0, 1], title: 'Stone-clad podium', body: 'Horizontal fins over pale stone cladding.', pos: [-36, 16, 38], target: [-19, 11, 11] },
  { id: 'lobby', at: [0, 6.6, 12.5], n: [0, 0, 1], title: 'Entrance lobby', body: 'Triple-height glass lobby beneath the main canopy.', pos: [12, 3.2, 35], target: [0, 5.6, 8] },
];
