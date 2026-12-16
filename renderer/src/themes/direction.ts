/** Distinct pacing and framing, independent of the user's palette. All distances use the short side. */
export const directions = {
  classic: {rise: 0.03, push: 0.08, bar: 0.11, thickness: 0.010, glow: '24', travel: 1.12, drift: 1.06, overlay: 0.16},
  minimal: {rise: 0, push: 0, bar: 0.06, thickness: 0.005, glow: '00', travel: 1.035, drift: 1, overlay: 0.08},
  cinematic: {rise: 0.014, push: 0.02, bar: 0.18, thickness: 0.005, glow: '26', travel: 1.18, drift: 1.11, overlay: 0.22},
  saas_launch: {rise: 0.045, push: 0.12, bar: 0.085, thickness: 0.014, glow: '36', travel: 1.10, drift: 1.08, overlay: 0.13},
  documentary: {rise: 0.009, push: 0, bar: 0.14, thickness: 0.004, glow: '0c', travel: 1.075, drift: 1.035, overlay: 0.18},
};
export type Direction = keyof typeof directions;
