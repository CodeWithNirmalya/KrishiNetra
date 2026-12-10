import { VillagePreset } from './types';

/**
 * Demo villages for testing without GPS. Each one sits in a real ~1 km grid cell, so a farmer placed
 * here receives outbreak warnings exactly as a GPS-located farmer would. Farmer A and B are 2 km apart
 * (inside the 5 km alert radius); Farmer C is 36 km away and should receive nothing.
 */
export const VILLAGE_PRESETS: VillagePreset[] = [
  {
    id: 'farmer-a',
    name: 'Tiruvallur East (Farmer A)',
    district: 'Tiruvallur · ~1 km cell',
    cell: '1314_7990',
    lat: 13.1439,
    lon: 79.9089,
    note: 'Primary demo cluster area (within 5 km radius)',
  },
  {
    id: 'farmer-b',
    name: 'Kakkalur, Tiruvallur (Farmer B)',
    district: 'Tiruvallur · ~2 km east',
    cell: '1314_7992',
    lat: 13.1439,
    lon: 79.9274,
    note: '2 km from Farmer A — receives confirmed alert',
  },
  {
    id: 'kanchipuram',
    name: 'Kanchipuram Paddy Belt',
    district: 'Kanchipuram · South-West',
    cell: '1283_7970',
    lat: 12.8342,
    lon: 79.7036,
    note: 'Paddy Leaf Blast monitoring zone',
  },
  {
    id: 'farmer-c',
    name: 'Gummidipoondi Far (Farmer C)',
    district: 'Tiruvallur · 36 km north-east',
    cell: '1340_8011',
    lat: 13.4060,
    lon: 80.1120,
    note: 'Outside 5 km alert radius — receives no alert',
  },
];

export const villageForCell = (cell: string | null | undefined) =>
  VILLAGE_PRESETS.find((village) => village.cell === cell) ?? null;
