// Market-realistic discrete specification values for the prediction forms.
// Only configurations that actually exist in the smartphone market are offered
// (e.g. RAM ships in 2/3/4/6/8/12/16/24 GB — never 3.5 GB), so the model always
// receives plausible inputs.
export const SPEC_OPTIONS = {
  RAM_GB: [2, 3, 4, 6, 8, 12, 16, 24],
  STORAGE_GB: [32, 64, 128, 256, 512, 1024],
  BATTERY_MAH: [3000, 3200, 3500, 3700, 3900, 4000, 4300, 4500, 4700, 5000,
    5200, 5500, 5800, 6000, 6200, 6500, 7000, 7300, 7500],
  PRIMARY_CAMERA_MP: [8, 12, 13, 16, 20, 25, 32, 48, 50, 64, 108, 200],
  SELFIE_CAMERA_MP: [5, 8, 10, 12, 13, 16, 20, 32, 50],
  PROCESSOR_TIER: [1, 2, 3, 4, 5, 6, 7, 8],
  DISPLAY_TYPES: ["AMOLED", "OLED", "IPS LCD"],
  NETWORK_TYPES: ["3G", "4G", "5G"],
  BRIGHTNESS_NITS: [450, 500, 600, 700, 800, 1000, 1200, 1300, 1600, 1800, 2000,
    2100, 2600, 3000, 3200, 4500, 6000],
  CHARGING_WATTS: [10, 15, 18, 20, 22, 25, 27, 30, 33, 44, 45, 50, 65, 67, 68,
    80, 90, 100, 120, 125, 150, 210, 240],
  REFRESH_HZ: [60, 90, 120, 144, 165],
};
