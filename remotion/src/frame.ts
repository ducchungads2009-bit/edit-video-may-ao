/* KHUNG HÌNH (tỉ lệ) của video: dọc 1080×1920, 4:5 1080×1350, vuông 1080×1080, ngang 1920×1080.
   Cỡ chữ / khối giữ nguyên px (khung ngang -> chữ tương đối nhỏ hơn, hợp màn hình ngang).
   FR.h được EditPlan đặt mỗi khung (theo useVideoConfig().height) — các khối đọc FR.h thay cho số 1920. */
export const FORMATS: Record<string, {w: number; h: number; scale: number; label: string}> = {
  '9:16': {w: 1080, h: 1920, scale: 1, label: 'Dọc 9:16 (TikTok, Reels, Shorts)'},
  '4:5': {w: 1080, h: 1350, scale: 1, label: 'Dọc 4:5 (Facebook, Instagram)'},
  '1:1': {w: 1080, h: 1080, scale: 1, label: 'Vuông 1:1'},
  '16:9': {w: 1920, h: 1080, scale: 1, label: 'Ngang 16:9 (YouTube)'},
};
export const fmtOf = (f?: string) => FORMATS[f || '9:16'] || FORMATS['9:16'];
export const FR = {w: 1080, h: 1920};
/** x mặc định thiết kế cho khung rộng 1080 -> khung hiện tại */
export const fx = (x: number) => (FR.w === 1080 ? x : Math.round((x * FR.w) / 1080));
/** y mặc định thiết kế cho khung dọc 1920 -> khung hiện tại (giữ tỉ lệ) */
export const fy = (y: number) => (FR.h === 1920 ? y : Math.round((y * FR.h) / 1920));
/** VÙNG AN TOÀN TRÊN (khung dọc 9:16): trên mép này là thanh tìm kiếm / Following·For You của TikTok và tai thỏ iPhone che.
   Mép trên của chữ / thẻ không đặt cao hơn số này (render tự đẩy cả cụm khối phía trên xuống; plan "safeTop": false để tắt). */
export const SAFE_TOP = 300;
/** mép trên mặc định của các nhãn cố định ở góc trên (logo, NGÀY X/Y) — dưới thanh tìm kiếm TikTok */
export const topBar = () => (FR.h === 1920 ? 250 : 150);
/** y mặc định của từng loại khối (thiết kế cho khung 1920) — GIỐNG DEFAULT_Y trong editor/logic.ts */
export const DEFAULT_Y: Record<string, number> = {text3d: 600, scene: 330, card3d: 760, chart: 330, phrase: 330, counter: 420, stamp: 600, tabs: 320, tiles: 330, note: 320, bubble: 380, spark: 330, presenter: 1290, chip: 320, priceHook: 520, bigQuestion: 620, checklist: 320, rangeCard: 330, cta: 1120, pip: 320, text: 700, sticker: 600};
