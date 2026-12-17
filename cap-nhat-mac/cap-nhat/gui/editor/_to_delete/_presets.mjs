// editor/presets.ts
var T = (id, name, cat, el, dur = 3, tip) => ({ id, name, cat, els: [{ type: "text", y: 700, sfx: "pop", ...el, at: 0, dur }], dur, tip });
var TEXT_CATS = [
  ["hook", "\u{1F525} Ti\xEAu \u0111\u1EC1 / hook"],
  ["gia", "\u{1F4B0} Gi\xE1 & con s\u1ED1"],
  ["nhan", "\u270F\uFE0F Nh\u1EA5n t\u1EEB kho\xE1"],
  ["trich", "\u{1F4AC} Tr\xEDch d\u1EABn"],
  ["cta", "\u{1F449} K\xEAu g\u1ECDi"],
  ["tin", "\u{1F4F0} Tin t\u1EE9c"],
  ["sang", "\u2728 Sang tr\u1ECDng"],
  ["nangdong", "\u26A1 N\u0103ng \u0111\u1ED9ng"],
  ["chill", "\u2615 Chill \xB7 th\u01A1"],
  ["tech", "\u{1F916} Neon \xB7 c\xF4ng ngh\u1EC7"],
  ["note", "\u{1F4DD} Ch\xFA th\xEDch nh\u1ECF"],
  ["combo", "\u{1F3A8} Ph\u1ED1i nhi\u1EC1u font"]
];
var PAD = { gold: 26, neon: 10, solid: 34, tag: 34, box: 40, pill2: 34, highlight: 14, chat: 40, tape: 24 };
var C = (id, name, lines, o = {}) => {
  const dur = o.dur ?? 3.5, step = o.step ?? 0.15;
  let y = o.y ?? 560, at = 0;
  const els = lines.map((l, k) => {
    const { gap = 0, d = 0, ...el } = l;
    y += gap;
    at += d;
    const n = String(el.text).split("\n").length;
    const e = { type: "text", look: "clean", anim: "up", out: "fade", sfx: k === 0 ? "pop" : void 0, ...el, y: Math.round(y), at: +at.toFixed(2), dur: +(dur - at).toFixed(2) };
    if (!e.sfx) delete e.sfx;
    y += (el.size || 80) * 1.22 * n + (PAD[el.look] || 0) + 6;
    at += step;
    return e;
  });
  return { id, name, cat: "combo", els, dur, tip: o.tip };
};
var TEXT_PRESETS = [
  // ---- tiêu đề / hook
  T("h-vang", "Kh\u1ED1i v\xE0ng b\u1EADt k\xFD t\u1EF1", "hook", { text: "C\u0102N H\u1ED8 GI\xC1 T\u1ED0T\nNH\u1EA4T QU\u1EACN", look: "solid", bg: "#FFE600", color: "#111111", font: "Anton", size: 96, upper: true, anim: "stagger", out: "pop", ease: "bouncy", mblur: true, y: 360 }),
  T("h-vien", "Vi\u1EC1n \u0111en b\u1EADt n\u1EA3y", "hook", { text: "\u0110\u1EEANG MUA NH\xC0\nKHI CH\u01AFA XEM", look: "outline", color: "#FFFFFF", font: "Anton", size: 108, upper: true, anim: "pop", out: "pop", ease: "bouncy", hl: ["\u0110\u1EEANG"], hlColor: "#FFE600", y: 360 }),
  T("h-do", "Kh\u1ED1i \u0111\u1ECF r\u01A1i xu\u1ED1ng", "hook", { text: "S\u1EF0 TH\u1EACT V\u1EC0\nGI\xC1 NH\xC0", look: "solid", bg: "#FF3B30", color: "#FFFFFF", font: "Bungee", size: 84, upper: true, anim: "drop", out: "up", y: 380, sfx: "boom" }),
  T("h-trailer", "Trailer tr\u1ED3i t\u1EEB khe", "hook", { text: "M\u1ED8T C\u0102N H\u1ED8\nTHAY \u0110\u1ED4I C\u1EA2 GIA \u0110\xCCNH", look: "clean", color: "#FFFFFF", font: "Oswald", size: 86, spacing: 6, upper: true, anim: "maskUp", out: "blur", ease: "smooth", mblur: true, y: 420, sfx: "whoosh" }),
  T("h-giaima", "Gi\u1EA3i m\xE3 k\xFD t\u1EF1", "hook", { text: "B\xCD M\u1EACT M\xC0\nM\xD4I GI\u1EDAI KH\xD4NG N\xD3I", look: "clean", color: "#FFFFFF", font: "Chakra Petch", size: 82, upper: true, anim: "scramble", out: "fade", hl: ["B\xCD M\u1EACT"], hlColor: "#00E5FF", y: 400, sfx: "typing" }),
  T("h-gophim", "G\xF5 ph\xEDm + con tr\u1ECF", "hook", { text: "3 \u0111i\u1EC1u c\u1EA7n bi\u1EBFt\ntr\u01B0\u1EDBc khi xu\u1ED1ng ti\u1EC1n", look: "solid", bg: "#111111", color: "#FFFFFF", font: "Inter", size: 72, anim: "typeCursor", out: "fade", radius: 14, y: 420, sfx: "typing" }, 3.5),
  T("h-no", "B\xF9ng n\u1ED5 ph\xF3ng ra", "hook", { text: "CH\u1EC8 1 T\u1EF6!", look: "plain", color: "#FFFFFF", font: "Paytone One", size: 150, stroke: 18, strokeColor: "#E63946", upper: true, anim: "zoomOut", out: "zoom", ease: "snappy", mblur: true, y: 520, sfx: "boom" }),
  T("h-lat", "L\u1EADt 3D t\u1EEBng ch\u1EEF", "hook", { text: "B\u1EA0N C\xD3 BI\u1EBET?", look: "outline", color: "#FFFFFF", font: "Anton", size: 120, upper: true, anim: "flip3d", out: "fade", y: 480, sfx: "swoosh" }),
  // ---- giá & con số
  T("g-vang", "Gi\xE1 ch\u1EEF v\xE0ng", "gia", { text: "2,55 T\u1EF6", look: "gold", size: 150, anim: "bounce", out: "pop", y: 560, sfx: "cash" }),
  T("g-khoido", "Gi\xE1 tr\xEAn kh\u1ED1i \u0111\u1ECF", "gia", { text: "CH\u1EC8 35 TRI\u1EC6U/m\xB2", look: "solid", bg: "#E63946", color: "#FFFFFF", font: "Montserrat", weight: 900, size: 84, upper: true, anim: "left", out: "right", ease: "snappy", mblur: true, y: 600, sfx: "cash" }),
  T("g-neon", "S\u1ED1 neon", "gia", { text: "72 m\xB2", look: "neon", color: "#00E5FF", font: "Saira Condensed", size: 160, anim: "blur", out: "blur", y: 560, sfx: "sparkle" }),
  T("g-tag", "Nh\xE3n gi\xE1 v\xE0ng", "gia", { text: "GI\xC1 G\u1ED0C C\u0110T", look: "tag", size: 80, anim: "pop", out: "pop", y: 620 }),
  T("g-hl", "Gi\xE1 vi\u1EC1n + nh\u1EA5n s\u1ED1", "gia", { text: "Tr\u1EA3 tr\u01B0\u1EDBc ch\u1EC9 30%", look: "outline", color: "#FFFFFF", font: "Montserrat", weight: 900, size: 92, anim: "words", out: "fade", hl: ["30%"], hlColor: "#FFE600", y: 620, sfx: "click" }),
  T("g-giam", "Gi\u1EA3m gi\xE1 \u0111en v\xE0ng", "gia", { text: "-15% CHI\u1EBET KH\u1EA4U", look: "solid", bg: "#111111", color: "#FFE600", font: "Bungee", size: 80, anim: "spin", out: "pop", ease: "bouncy", y: 640, sfx: "tada" }),
  // ---- nhấn từ khoá
  T("n-marker", "B\xFAt d\u1EA1 quang v\u1EBD", "nhan", { text: "Ph\xE1p l\xFD \u0111\u1EA7y \u0111\u1EE7, s\u1ED5 h\u1ED3ng ri\xEAng", look: "clean", color: "#FFFFFF", font: "Be Vietnam Pro", weight: 800, size: 78, hl: ["s\u1ED5 h\u1ED3ng ri\xEAng"], hlStyle: "marker", hlColor: "#FFE066", anim: "fade", out: "fade", y: 700 }),
  T("n-box", "T\u1EEB kho\xE1 \xF4 \u0111en", "nhan", { text: "G\u1EA7n tr\u01B0\u1EDDng, g\u1EA7n ch\u1EE3, g\u1EA7n b\u1EC7nh vi\u1EC7n", look: "solid", bg: "#FFFFFF", color: "#111111", font: "Montserrat", weight: 800, size: 70, hl: ["g\u1EA7n b\u1EC7nh vi\u1EC7n"], hlStyle: "box", anim: "up", out: "fade", radius: 10, y: 700 }),
  T("n-damquang", "V\u1EC7t d\u1EA1 quang", "nhan", { text: "View s\xF4ng tr\u1EF1c di\u1EC7n", look: "highlight", bg: "#FFE066", color: "#111111", font: "Patrick Hand", size: 96, anim: "wipe", out: "fade", y: 700, sfx: "swipe" }),
  T("n-tungtu", "B\u1EADt t\u1EEBng t\u1EEB", "nhan", { text: "\u1EDE \u0111\xE2y c\xF3 t\u1EA5t c\u1EA3 m\u1ECDi th\u1EE9 b\u1EA1n c\u1EA7n", look: "plain", color: "#FFFFFF", font: "Montserrat", weight: 900, size: 80, anim: "words", out: "fade", hl: ["t\u1EA5t c\u1EA3"], hlColor: "#FFE600", y: 700, sfx: "click" }),
  T("n-song", "S\xF3ng l\u01B0\u1EE3n", "nhan", { text: "Si\xEAu ph\u1EA9m view h\u1ED3", look: "outline", color: "#FFFFFF", font: "Baloo 2", weight: 800, size: 100, anim: "wave", out: "fade", ease: "bouncy", y: 680, sfx: "swoosh" }),
  T("n-rise", "N\u1ED5i l\xEAn m\u1EDD \u2192 n\xE9t", "nhan", { text: "Kh\xF4ng gian s\u1ED1ng xanh", look: "clean", color: "#FFFFFF", font: "Lexend", weight: 700, size: 84, anim: "rise", out: "blur", ease: "smooth", y: 700, sfx: "whoosh-nhe" }),
  // ---- trích dẫn
  T("t-serif", "C\xE2u n\xF3i in nghi\xEAng", "trich", { text: "\u201CNh\xE0 l\xE0 n\u01A1i \u0111\u1EC3 tr\u1EDF v\u1EC1\u201D", look: "clean", color: "#FFFFFF", font: "Playfair Display", size: 84, italic: true, anim: "rise", out: "fade", ease: "smooth", y: 700, sfx: "whoosh-nhe" }, 3.5),
  T("t-viettay", "Vi\u1EBFt tay ph\xE1t s\xE1ng", "trich", { text: "An c\u01B0 m\u1EDBi l\u1EA1c nghi\u1EC7p", look: "clean", color: "#FFFFFF", font: "Dancing Script", size: 110, shadow: "glow", anim: "fade", out: "fade", inDur: 0.8, y: 700 }, 3.5),
  T("t-merri", "Tr\xEDch d\u1EABn c\u1ED5 \u0111i\u1EC3n", "trich", { text: "\u0110\u1EA5t l\xE0nh chim \u0111\u1EADu", look: "shadow", color: "#FFF6E5", strokeColor: "#5B3A1A", font: "Merriweather", size: 90, anim: "up", out: "fade", ease: "smooth", y: 700 }),
  T("t-ngoac", "L\u1EDDi kh\xE1ch h\xE0ng", "trich", { text: "M\xECnh \u0111\xE3 ch\u1ED1t c\u0103n n\xE0y\nsau 2 l\u1EA7n \u0111i xem", look: "solid", bg: "#FFFFFF", color: "#1D2433", font: "Nunito", weight: 800, size: 66, radius: 26, anim: "pop", out: "fade", y: 720, sfx: "bubble" }),
  // ---- kêu gọi
  T("c-follow", "N\xFAt follow n\u1EA3y", "cta", { text: "FOLLOW \u0110\u1EC2 XEM T\u1EACP SAU \u{1F449}", look: "solid", bg: "#FF2D55", color: "#FFFFFF", font: "Montserrat", weight: 900, size: 66, radius: 999, upper: true, anim: "bounce", out: "pop", y: 1150, sfx: "bell" }, 3.5),
  T("c-inbox", "Inbox neon", "cta", { text: "INBOX NH\u1EACN B\u1EA2NG GI\xC1", look: "neon", color: "#7CFF6B", font: "Saira Condensed", size: 92, upper: true, anim: "blur", out: "fade", y: 1120, sfx: "notify" }, 3.5),
  T("c-goi", "G\u1ECDi ngay kh\u1ED1i xanh", "cta", { text: "\u{1F4DE} G\u1ECCI NGAY: 09xx xxx xxx", look: "solid", bg: "#1F6FC0", color: "#FFFFFF", font: "Be Vietnam Pro", weight: 900, size: 64, radius: 16, anim: "up", out: "down", ease: "snappy", y: 1150, sfx: "pop" }, 3.5),
  T("c-link", "Link \u1EDF bio", "cta", { text: "Chi ti\u1EBFt \u1EDF link bio \u2B07", look: "outline", color: "#FFFFFF", font: "Lexend", weight: 800, size: 72, anim: "stagger", out: "fade", y: 1150, sfx: "click" }),
  // ---- tin tức
  T("n-nhando", "Nh\xE3n tin \u0111\u1ECF qu\xE9t", "tin", { text: "TIN N\xD3NG B\u1EA4T \u0110\u1ED8NG S\u1EA2N", look: "solid", bg: "#E10600", color: "#FFFFFF", font: "Oswald", size: 70, radius: 4, upper: true, anim: "wipe", out: "wipe", x: 0.5, y: 300, sfx: "swipe" }),
  T("n-glitch", "Breaking glitch", "tin", { text: "BREAKING NEWS", look: "solid", bg: "#111111", color: "#FFFFFF", font: "Oswald", size: 86, radius: 4, upper: true, anim: "glitch", out: "fade", hl: ["BREAKING"], hlColor: "#FF2D55", y: 320, sfx: "glitch" }),
  T("n-tieude", "Ti\xEAu \u0111\u1EC1 b\u1EA3n tin", "tin", { text: "L\xE3i su\u1EA5t vay mua nh\xE0\ngi\u1EA3m xu\u1ED1ng 6%/n\u0103m", look: "solid", bg: "#FFFFFF", color: "#0B0F17", font: "Roboto", weight: 900, size: 64, radius: 6, anim: "left", out: "left", ease: "snappy", hl: ["6%/n\u0103m"], hlColor: "#E10600", y: 1180 }, 4),
  T("n-nguon", "D\xF2ng ngu\u1ED3n tin", "tin", { text: "Ngu\u1ED3n: B\u1ED9 X\xE2y d\u1EF1ng", look: "clean", color: "#DDDDDD", font: "Inter", weight: 600, size: 40, anim: "fade", out: "fade", y: 1320, sfx: void 0 }),
  // ---- sang trọng
  T("s-vang", "Serif v\xE0ng gi\xE3n ch\u1EEF", "sang", { text: "THE RIVERSIDE", look: "clean", color: "#E6C27A", font: "Playfair Display", size: 96, spacing: 14, upper: true, anim: "fade", out: "fade", inDur: 0.9, y: 520, sfx: "whoosh-nhe" }, 3.5),
  T("s-josefin", "M\u1EA3nh thanh l\u1ECBch", "sang", { text: "S\u1ED1ng \u0111\u1EB3ng c\u1EA5p gi\u1EEFa l\xF2ng th\xE0nh ph\u1ED1", look: "clean", color: "#FFFFFF", font: "Josefin Sans", weight: 400, size: 64, spacing: 4, upper: true, anim: "rise", out: "fade", ease: "smooth", y: 700 }, 3.5),
  T("s-denvang", "\u0110en nh\xE1m ch\u1EEF v\xE0ng", "sang", { text: "PENTHOUSE", look: "solid", bg: "#0D0D0D", color: "#E6C27A", font: "Montserrat", weight: 300, size: 90, spacing: 18, radius: 0, anim: "maskUp", out: "fade", ease: "smooth", y: 560 }),
  T("s-hoang", "Ho\xE0ng gia tr\u1ED3i l\xEAn", "sang", { text: "Bi\u1EC7t th\u1EF1\nt\xE2n c\u1ED5 \u0111i\u1EC3n", look: "shadow", color: "#FFF3D6", strokeColor: "#7A1F2B", font: "Playfair Display", size: 104, anim: "maskUp", out: "blur", ease: "smooth", y: 520 }),
  // ---- năng động
  T("d-paytone", "Vi\u1EC1n d\xE0y b\u1EADt k\xFD t\u1EF1", "nangdong", { text: "\u0110I XEM NH\xC0\nC\xD9NG M\xCCNH NH\xC9!", look: "outline", color: "#FFE600", font: "Paytone One", size: 96, upper: true, anim: "stagger", out: "pop", ease: "elastic", mblur: true, y: 420 }),
  T("d-baloo", "Kh\u1ED1i pastel n\u1EA3y", "nangdong", { text: "Si\xEAu xinh lu\xF4n \u{1F60D}", look: "solid", bg: "#FF9EC7", color: "#FFFFFF", font: "Baloo 2", weight: 800, size: 90, radius: 30, anim: "bounce", out: "pop", y: 700, sfx: "boing" }),
  T("d-xoay", "Xoay v\xE0o n\u1EA3y", "nangdong", { text: "WOW!", look: "plain", color: "#FFFFFF", font: "Bungee", size: 160, stroke: 16, strokeColor: "#7B2FF7", anim: "spin", out: "zoom", ease: "bouncy", y: 600, sfx: "boing" }, 2),
  T("d-truot", "Tr\u01B0\u1EE3t nhanh nh\xF2e", "nangdong", { text: "\u0110i th\xF4i \u2192", look: "solid", bg: "#00C2A8", color: "#FFFFFF", font: "Montserrat", weight: 900, size: 84, radius: 18, anim: "right", out: "left", ease: "snappy", mblur: 1.5, y: 720, sfx: "whoosh-manh" }, 2.5),
  // ---- chill / thơ
  T("ch-tho", "Th\u01A1 n\u1ED5i l\xEAn nh\u01B0 s\u01B0\u01A1ng", "chill", { text: "Chi\u1EC1u nay n\u1EAFng nh\u1EA1t\nb\xEAn th\u1EC1m nh\xE0 x\u01B0a", look: "clean", color: "#FFFFFF", font: "Dancing Script", size: 92, shadow: "glow", anim: "rise", out: "blur", ease: "smooth", y: 600, sfx: void 0 }, 4),
  T("ch-viettay", "Vi\u1EBFt tay d\u1EA1 quang", "chill", { text: "M\u1ED9t ng\xE0y b\xECnh y\xEAn", look: "highlight", bg: "#FFD6E0", color: "#2B2D42", font: "Patrick Hand", size: 96, anim: "fade", out: "fade", y: 700 }),
  T("ch-pacifico", "Ch\u1EEF l\u01B0\u1EE3n s\xF3ng m\u1EC1m", "chill", { text: "Chill c\xF9ng c\u0103n h\u1ED9", look: "clean", color: "#FFFFFF", font: "Pacifico", size: 96, anim: "wave", out: "fade", ease: "smooth", y: 700 }),
  T("ch-nunito", "Nh\u1EB9 nh\xE0ng t\u1ED1i gi\u1EA3n", "chill", { text: "c\xE0 ph\xEA s\xE1ng \u1EDF ban c\xF4ng", look: "clean", color: "#FFFFFF", font: "Nunito", weight: 600, size: 64, anim: "blur", out: "blur", y: 1100 }, 3.5),
  // ---- neon / công nghệ
  T("te-cyan", "Neon cyan glitch", "tech", { text: "NH\xC0 TH\xD4NG MINH", look: "neon", color: "#00E5FF", font: "Chakra Petch", size: 96, upper: true, anim: "glitch", out: "blur", y: 520, sfx: "glitch" }),
  T("te-hong", "Neon h\u1ED3ng", "tech", { text: "Night view", look: "neon", color: "#FF2BD6", font: "Pacifico", size: 110, anim: "blur", out: "fade", y: 560, sfx: "sparkle" }),
  T("te-ma", "M\xE3 ho\xE1 c\xF4ng ngh\u1EC7", "tech", { text: "AI \u0110\u1ECANH GI\xC1: 2,4 T\u1EF6", look: "solid", bg: "#05060F", color: "#9BF6FF", font: "Chakra Petch", size: 76, radius: 8, anim: "scramble", out: "fade", hl: ["2,4 T\u1EF6"], hlColor: "#FF2BD6", y: 600, sfx: "typing" }),
  // ---- chú thích nhỏ
  T("no-trai", "Ch\xFA th\xEDch c\u0103n tr\xE1i", "note", { text: "Ph\xF2ng kh\xE1ch 32m\xB2", look: "solid", bg: "rgba(0,0,0,0.55)", color: "#FFFFFF", font: "Be Vietnam Pro", weight: 700, size: 48, radius: 12, align: "left", x: 0.32, width: 600, anim: "left", out: "fade", y: 1240, sfx: "tick" }),
  T("no-goc", "Nh\xE3n g\xF3c tr\xEAn", "note", { text: "\u{1F4CD} Qu\u1EADn 7, TP.HCM", look: "clean", color: "#FFFFFF", font: "Lexend", weight: 700, size: 46, x: 0.3, width: 560, align: "left", anim: "down", out: "up", y: 250, sfx: "tick" }, 4),
  T("no-phude", "D\xF2ng ph\u1EE5 \u0111\u1EC1 to", "note", { text: "H\u01B0\u1EDBng \u0110\xF4ng Nam \u0111\xF3n gi\xF3", look: "plain", color: "#FFFFFF", font: "Montserrat", weight: 800, size: 60, anim: "up", out: "fade", y: 1250 }),
  // ---- phối nhiều font (nhóm nhiều dòng)
  C("c-script", "Ch\u1EEF k\xFD + ch\u1EEF \u0111\u1EADm", [
    { text: "T\u1ED5 \u1EA5m", font: "Dancing Script", weight: 700, size: 110, color: "#FFE066", shadow: "soft", anim: "wipe", rotate: -6, x: 0.4 },
    { text: "\u0110\u1EA6U TI\xCAN", font: "Anton", size: 150, color: "#FFFFFF", look: "outline", anim: "pop", ease: "bouncy", gap: -22 },
    { text: "c\u1EE7a v\u1EE3 ch\u1ED3ng tr\u1EBB", font: "Montserrat", weight: 400, size: 46, spacing: 4, color: "#FFFFFF", anim: "fade" }
  ], { y: 420 }),
  C("c-serif", "Serif sang + ch\u1EEF m\u1EA3nh", [
    { text: "S\u1ED1ng chu\u1EA9n", font: "Playfair Display", weight: 400, italic: true, size: 84, color: "#F5E6C8", anim: "rise", ease: "smooth" },
    { text: "RESORT", font: "Playfair Display", weight: 900, size: 150, color: "#FFFFFF", spacing: 10, anim: "maskUp", ease: "smooth", mblur: true },
    { text: "GI\u1EEEA L\xD2NG TH\xC0NH PH\u1ED0", font: "Josefin Sans", weight: 400, size: 40, spacing: 12, color: "#D4AF37", anim: "fade", gap: 6 }
  ], { y: 440, dur: 4 }),
  C("c-gia", "Gi\xE1: nh\u1ECF \u2013 TO \u2013 nh\u1ECF", [
    { text: "Gi\xE1 ch\u1EC9 t\u1EEB", font: "Lexend", weight: 400, size: 52, color: "#FFFFFF", anim: "fade" },
    { text: "2,55 T\u1EF6", look: "gold", size: 160, anim: "bounce", sfx: "cash", gap: -4 },
    { text: "/ c\u0103n 2 ph\xF2ng ng\u1EE7", font: "Be Vietnam Pro", weight: 700, size: 46, color: "#FFE600", anim: "up", gap: 16 }
  ], { y: 520 }),
  C("c-tin", "Tin n\xF3ng: nh\xE3n + t\xEDt", [
    { text: "TIN N\xD3NG", look: "solid", bg: "#E63946", color: "#FFFFFF", font: "Oswald", weight: 700, size: 46, spacing: 4, radius: 6, anim: "left", x: 0.24 },
    { text: "GI\xC1 NH\xC0 QU\u1EACN 7\nT\u0102NG 20%", font: "Oswald", weight: 700, size: 96, color: "#FFFFFF", look: "clean", anim: "maskUp", hl: ["20%"], hlColor: "#FFE600", align: "left", width: 900, x: 0.5 },
    { text: "Ngu\u1ED3n: kh\u1EA3o s\xE1t th\u1ECB tr\u01B0\u1EDDng Q3", font: "Inter", weight: 400, size: 34, color: "#CBD5E1", anim: "fade", align: "left", width: 900, x: 0.5 }
  ], { y: 360, dur: 4, step: 0.2 }),
  C("c-tho", "Th\u01A1: ch\u1EEF tay + ch\u1EEF th\u01B0\u1EDDng", [
    { text: "m\u1ED7i s\xE1ng th\u1EE9c d\u1EADy", font: "Dancing Script", weight: 400, size: 88, color: "#FFFFFF", shadow: "soft", anim: "rise", ease: "smooth" },
    { text: "l\xE0 m\u1ED9t \xF4 c\u1EEDa \u0111\u1EA7y n\u1EAFng", font: "Lexend", weight: 400, size: 54, color: "#FFFFFF", anim: "rise", ease: "smooth", d: 0.4 }
  ], { y: 620, dur: 4.5 }),
  C("c-hoi", "C\xE2u h\u1ECFi: nh\u1ECF + TO + d\u1EA5u?", [
    { text: "B\u1EA1n c\xF3 bi\u1EBFt", font: "Patrick Hand", size: 70, color: "#FFFFFF", anim: "fade", rotate: -4 },
    { text: "V\xCC SAO R\u1EBA", font: "Anton", size: 140, look: "solid", bg: "#FFE600", color: "#111111", anim: "pop", ease: "bouncy", radius: 12 },
    { text: "???", font: "Bungee", size: 90, color: "#FF3B30", anim: "drop", gap: -10 }
  ], { y: 460 }),
  C("c-neon", "Neon + mono c\xF4ng ngh\u1EC7", [
    { text: "// SMART HOME", font: "Chakra Petch", weight: 400, size: 44, spacing: 6, color: "#00E5FF", anim: "scramble", sfx: "typing" },
    { text: "NH\xC0 TH\xD4NG MINH", look: "neon", font: "Saira Condensed", weight: 900, size: 120, color: "#00E5FF", anim: "blur" },
    { text: "\u0111i\u1EC1u khi\u1EC3n m\u1ECDi th\u1EE9 b\u1EB1ng gi\u1ECDng n\xF3i", font: "Inter", weight: 400, size: 40, color: "#E2E8F0", anim: "fade" }
  ], { y: 460, step: 0.25 }),
  C("c-sale", "Si\xEAu SALE", [
    { text: "Si\xEAu", font: "Pacifico", size: 110, color: "#FFE600", rotate: -8, x: 0.36, anim: "pop", ease: "bouncy" },
    { text: "SALE", font: "Bungee", size: 200, color: "#FFFFFF", stroke: 14, strokeColor: "#E63946", look: "plain", anim: "zoomOut", ease: "snappy", sfx: "boom", gap: -60 },
    { text: "CHI\u1EBET KH\u1EA4U \u0110\u1EBEN 15%", look: "solid", bg: "#111111", color: "#FFE600", font: "Montserrat", weight: 900, size: 52, anim: "up", radius: 10 }
  ], { y: 440 }),
  C("c-quote", "Tr\xEDch d\u1EABn serif + t\xEAn", [
    { text: "\u201C", font: "Playfair Display", weight: 900, size: 200, color: "#D4AF37", anim: "fade" },
    { text: "Mua nh\xE0 l\xE0 mua\nc\u1EA3 h\xE0ng x\xF3m", font: "Playfair Display", weight: 700, italic: true, size: 80, color: "#FFFFFF", anim: "words", gap: -110 },
    { text: "\u2014 CH\u1ECA LAN, C\u01AF D\xC2N TO\xC0 A", font: "Josefin Sans", weight: 700, size: 36, spacing: 6, color: "#D4AF37", anim: "fade", gap: 10 }
  ], { y: 460, dur: 4.5 }),
  C("c-ngay", "\u0110\u1EBFm ng\xE0y NG\xC0Y 07/30", [
    { text: "NG\xC0Y", font: "Oswald", weight: 700, size: 60, spacing: 14, color: "#FFFFFF", anim: "fade" },
    { text: "7", font: "Anton", size: 260, color: "#FFE600", count: 7, countDur: 0.8, anim: "pop", gap: -20 },
    { text: "/ 30 ng\xE0y th\u1EED th\xE1ch", font: "Dancing Script", weight: 700, size: 64, color: "#FFFFFF", anim: "up", gap: 14 }
  ], { y: 380 }),
  C("c-tapchi", "T\u1EA1p ch\xED: t\xEDt serif + ph\u1EE5 \u0111\u1EC1", [
    { text: "THE", font: "Josefin Sans", weight: 700, size: 40, spacing: 18, color: "#FFFFFF", anim: "fade" },
    { text: "Penthouse", font: "Playfair Display", weight: 900, italic: true, size: 140, color: "#FFFFFF", anim: "maskUp", ease: "smooth", gap: -10 },
    { text: "ISSUE 01 \xB7 SKY VILLA 280m\xB2", font: "Barlow Condensed", weight: 700, size: 40, spacing: 8, color: "#F5E6C8", anim: "fade" }
  ], { y: 420, dur: 4 }),
  C("c-vlog", "Vlog: tay + kh\u1ED1i tr\xF2n", [
    { text: "m\u1ED9t ng\xE0y \u1EDF", font: "Patrick Hand", size: 72, color: "#FFFFFF", anim: "fade", rotate: -3 },
    { text: "C\u0102N STUDIO 30m\xB2", look: "solid", bg: "#FF8FAB", color: "#FFFFFF", font: "Baloo 2", weight: 800, size: 88, radius: 40, anim: "bounce", ease: "bouncy" },
    { text: "\u2601\uFE0E nh\u1ECF m\xE0 xinh", font: "Nunito", weight: 700, size: 46, color: "#FFFFFF", anim: "up" }
  ], { y: 480 }),
  C("c-cta", "K\xEAu g\u1ECDi: TO + nh\u1ECF + n\xFAt", [
    { text: "C\xD2N 2 C\u0102N", font: "Anton", size: 130, color: "#FFFFFF", look: "outline", anim: "pop", hl: ["2"], hlColor: "#FFE600" },
    { text: "gi\xE1 g\u1ED1c ch\u1EE7 \u0111\u1EA7u t\u01B0", font: "Dancing Script", weight: 700, size: 70, color: "#FFE066", anim: "wipe", gap: -14 },
    { text: "INBOX NGAY \u{1F447}", look: "solid", bg: "#22C55E", color: "#FFFFFF", font: "Montserrat", weight: 900, size: 56, radius: 40, anim: "bounce", sfx: "bell", gap: 10 }
  ], { y: 820, dur: 4 }),
  C("c-diadiem", "\u0110\u1ECBa \u0111i\u1EC3m: nh\xE3n + t\xEAn", [
    { text: "\u{1F4CD} V\u1ECA TR\xCD", font: "Barlow Condensed", weight: 700, size: 44, spacing: 8, color: "#FFE600", anim: "left" },
    { text: "Th\u1EE7 Thi\xEAm", font: "Playfair Display", weight: 900, size: 130, color: "#FFFFFF", anim: "rise", ease: "smooth" },
    { text: "5 ph\xFAt t\u1EDBi Qu\u1EADn 1", font: "Lexend", weight: 400, size: 46, color: "#FFFFFF", anim: "fade" }
  ], { y: 420 }),
  C("c-luxury", "Luxury v\xE0ng: m\u1EA3nh \u2013 \u0111\u1EADm \u2013 k\xFD", [
    { text: "B S T", font: "Josefin Sans", weight: 400, size: 40, spacing: 22, color: "#D4AF37", anim: "fade" },
    { text: "GOLDEN", look: "gold", font: "Playfair Display", weight: 900, size: 140, spacing: 8, anim: "maskUp", ease: "smooth", mblur: true, gap: 4 },
    { text: "Signature", font: "Dancing Script", weight: 700, size: 96, color: "#FFFFFF", rotate: -6, anim: "wipe", gap: -50, x: 0.62 }
  ], { y: 440, dur: 4 }),
  C("c-tre", "Tr\u1EBB trung: tr\xF2n + vi\u1EC1n", [
    { text: "Gen Z", font: "Pacifico", size: 90, color: "#7CF7C4", rotate: -6, anim: "pop", ease: "bouncy", x: 0.34 },
    { text: "MUA NH\xC0\nKH\xD4NG KH\xD3", font: "Paytone One", size: 116, color: "#FFFFFF", stroke: 12, strokeColor: "#6D28D9", look: "plain", anim: "stagger", ease: "bouncy" },
    { text: "n\u1EBFu bi\u1EBFt 3 m\u1EB9o n\xE0y", font: "Nunito", weight: 700, size: 50, color: "#FFFFFF", anim: "up" }
  ], { y: 400 }),
  C("c-sosanh", "So s\xE1nh: tr\u01B0\u1EDBc / sau", [
    { text: "TR\u01AF\u1EDAC", font: "Oswald", weight: 700, size: 52, spacing: 6, color: "#94A3B8", anim: "left" },
    { text: "thu\xEA 8 tri\u1EC7u/th\xE1ng", font: "Merriweather", weight: 400, italic: true, size: 60, color: "#CBD5E1", anim: "fade" },
    { text: "SAU", font: "Oswald", weight: 700, size: 52, spacing: 6, color: "#FFE600", anim: "left", gap: 30, d: 0.4 },
    { text: "C\xD3 NH\xC0 RI\xCANG", font: "Anton", size: 110, color: "#FFFFFF", look: "outline", anim: "pop", ease: "bouncy", sfx: "tada", gap: 8 }
  ], { y: 420, dur: 4.5 }),
  C("c-meo", "M\u1EB9o s\u1ED1: s\u1ED1 TO + ch\u1EEF", [
    { text: "03", font: "Bungee", size: 180, color: "#FFE600", anim: "drop" },
    { text: "m\u1EB9o", font: "Dancing Script", weight: 700, size: 90, color: "#FFFFFF", anim: "wipe", gap: -30, x: 0.66, rotate: -6 },
    { text: "\xC9P GI\xC1 CH\u1EE6 NH\xC0", look: "solid", bg: "#FFFFFF", color: "#111111", font: "Montserrat", weight: 900, size: 70, radius: 10, anim: "up", gap: 10 }
  ], { y: 420 })
];
var G = (id, name, cat, els, dur = 3.5, tip) => ({ id, name, cat, els, dur, tip });
var GFX_CATS = [["chi", "\u{1F449} Ch\u1EC9 & nh\u1EA5n"], ["the", "\u{1F3F7} Th\u1EBB & nh\xE3n"], ["3d", "\u{1F9CA} 3D"], ["canh", "\u25A6 C\u1EA3nh d\u1EF1ng s\u1EB5n"], ["vui", "\u{1F604} Vui nh\u1ED9n"]];
var GFX_PRESETS = [
  G("g-gach", "Ch\u1EEF + g\u1EA1ch ch\xE2n v\u1EBD", "chi", [{ type: "text", text: "Ph\xE1p l\xFD chu\u1EA9n", look: "outline", size: 96, font: "Anton", upper: true, anim: "pop", y: 620, at: 0, dur: 3 }, { type: "shape", kind: "underline", x: 260, y: 790, w: 560, wave: true, color: "#FFE600", width: 12, at: 0.35, dur: 2.65, sfx: "swipe" }]),
  G("g-khoanh", "Khoanh tr\xF2n + ch\u1EEF", "chi", [{ type: "shape", kind: "circle", x: 540, y: 900, w: 420, h: 260, color: "#FF3B30", width: 12, at: 0, dur: 3, sfx: "swipe" }, { type: "text", text: "Ch\u1ED7 n\xE0y n\xE8!", look: "solid", bg: "#FF3B30", color: "#FFFFFF", size: 64, radius: 14, anim: "pop", y: 1080, at: 0.5, dur: 2.5 }]),
  G("g-muiten", "M\u0169i t\xEAn cong + nh\xE3n", "chi", [{ type: "shape", kind: "arrow", x: 240, y: 1150, x2: 520, y2: 900, bend: -0.3, color: "#FFE600", width: 12, at: 0, dur: 3, sfx: "swoosh" }, { type: "text", text: "Ban c\xF4ng r\u1ED9ng", look: "solid", bg: "#FFE600", color: "#111111", size: 58, radius: 12, anim: "pop", x: 0.3, width: 520, y: 1180, at: 0.4, dur: 2.6 }]),
  G("g-chuthich", "Ch\xFA th\xEDch ch\u1EA5m nh\xE1y", "chi", [{ type: "shape", kind: "callout", x: 420, y: 900, x2: 700, y2: 760, text: "B\u1EBFp m\u1EDF 8m\xB2", at: 0, dur: 3.5, sfx: "pop" }]),
  G("g-dungsai", "\u0110\xFAng \u2713 / Sai \u2715", "chi", [{ type: "shape", kind: "check", x: 300, y: 820, w: 240, color: "#22C55E", width: 16, at: 0, dur: 3, sfx: "success" }, { type: "shape", kind: "cross", x: 780, y: 820, w: 240, color: "#FF3B30", width: 16, at: 0.5, dur: 2.5, sfx: "error" }]),
  G("g-ngoac", "Khung ngo\u1EB7c + ch\u1EEF", "chi", [{ type: "shape", kind: "bracket", x: 540, y: 700, w: 820, h: 220, color: "#FFFFFF", width: 8, at: 0, dur: 3 }, { type: "text", text: "\u0110I\u1EC2M C\u1ED8NG", look: "clean", font: "Oswald", size: 100, spacing: 8, upper: true, anim: "maskUp", y: 625, at: 0.3, dur: 2.7 }]),
  G("g-gia", "Gi\xE1 + l\xF3a s\xE1ng", "the", [{ type: "priceHook", price: "2,55 T\u1EF6", sub: "C\u0103n 2PN \xB7 72m\xB2", at: 0, dur: 4, sfx: "cash" }, { type: "overlay", kind: "flare", amount: 70, at: 0, dur: 2.5 }], 4),
  G("g-chip3", "3 nh\xE3n \u01B0u \u0111i\u1EC3m", "the", [{ type: "chip", icon: "FileCheck", text: "S\u1ED5 h\u1ED3ng ri\xEAng", y: 320, at: 0, dur: 4, sfx: "tick" }, { type: "chip", icon: "Trees", text: "C\xF4ng vi\xEAn 2ha", y: 440, at: 0.6, dur: 3.4, sfx: "tick" }, { type: "chip", icon: "School", text: "G\u1EA7n tr\u01B0\u1EDDng qu\u1ED1c t\u1EBF", y: 560, at: 1.2, dur: 2.8, sfx: "tick" }], 4),
  G("g-dem", "S\u1ED1 \u0111\u1EBFm l\xEAn", "the", [{ type: "counter", label: "Di\u1EC7n t\xEDch", to: "72,5", suffix: "m\xB2", y: 420, at: 0, dur: 3, sfx: "riser" }]),
  G("g-dau", "D\u1EA5u \u0110\xC3 B\xC1N", "the", [{ type: "stamp", icon: "check", text: "\u0110\xC3 B\xC1N", x: 0.5, y: 620, at: 0, dur: 2.5, sfx: "impact" }], 2.5),
  G("g-hoi", "Bong b\xF3ng c\xE2u h\u1ECFi", "the", [{ type: "bubble", text: "Gi\xE1 n\xE0y **c\xF3 h\u1EDDi** kh\xF4ng?", side: "r", y: 380, at: 0, dur: 3, sfx: "bubble" }]),
  G("g-3dvang", "Ch\u1EEF 3D v\xE0ng + l\u1EA5p l\xE1nh", "3d", [{ type: "text3d", text: "2,5 T\u1EF6", face: "gold", motion: "swing", size: 160, y: 560, at: 0, dur: 3.5, sfx: "whoosh" }, { type: "overlay", kind: "sparkle", amount: 80, at: 0, dur: 3.5 }]),
  G("g-3dbac", "Ch\u1EEF 3D b\u1EA1c bay t\u1EDBi", "3d", [{ type: "text3d", text: "SI\xCAU PH\u1EA8M", face: "chrome", motion: "zoom", size: 150, y: 560, at: 0, dur: 3, sfx: "whoosh-manh" }]),
  G("g-3dmau", "Ch\u1EEF 3D m\xE0u xoay", "3d", [{ type: "text3d", text: "SALE", face: "solid", color: "#FF3B30", side: "#7A0A0A", motion: "spin", size: 200, y: 520, at: 0, dur: 3, sfx: "boom" }]),
  G("g-intro", "M\u1EDF \u0111\u1EA7u ti\xEAu \u0111\u1EC1", "canh", [{ type: "scene", kind: "intro", title: "Review c\u0103n h\u1ED9 view s\xF4ng", kicker: "T\u1EADp 1", sub: "Qu\u1EADn 7 \xB7 2PN \xB7 72m\xB2", y: 640, at: 0, dur: 3.5, sfx: "riser" }]),
  G("g-bang", "B\u1EA3ng gi\xE1", "canh", [{ type: "scene", kind: "pricetable", title: "B\u1EA3ng gi\xE1", rows: "C\u0103n 1PN: 1,85 t\u1EF7 | C\u0103n 2PN: 2,55 t\u1EF7 | C\u0103n 3PN: 3,4 t\u1EF7", y: 300, at: 0, dur: 5, sfx: "cash" }], 5),
  G("g-sosanh", "So s\xE1nh A \u2013 B", "canh", [{ type: "scene", kind: "compare", title: "Mua hay thu\xEA?", a: { name: "Mua", items: ["T\xE0i s\u1EA3n ri\xEAng", "- V\u1ED1n l\u1EDBn"] }, b: { name: "Thu\xEA", items: ["Linh ho\u1EA1t", "- M\u1EA5t ti\u1EC1n h\u1EB1ng th\xE1ng"] }, win: "a", y: 300, at: 0, dur: 5, sfx: "whoosh" }], 5),
  G("g-tienich", "Ti\u1EC7n \xEDch + kho\u1EA3ng c\xE1ch", "canh", [{ type: "scene", kind: "amenities", title: "Ti\u1EC7n \xEDch quanh d\u1EF1 \xE1n", rows: [{ icon: "School", text: "Tr\u01B0\u1EDDng li\xEAn c\u1EA5p", dist: "500m" }, { icon: "Hospital", text: "B\u1EC7nh vi\u1EC7n", dist: "2km" }, { icon: "ShoppingCart", text: "Trung t\xE2m th\u01B0\u01A1ng m\u1EA1i", dist: "5 ph\xFAt" }], y: 300, at: 0, dur: 5, sfx: "pop" }], 5),
  G("g-so", "\xD4 s\u1ED1 li\u1EC7u", "canh", [{ type: "scene", kind: "stats", title: "", rows: "Di\u1EC7n t\xEDch: 72 m\xB2 | T\u1EA7ng: 18 | Gi\xE1/m\xB2: 35 tr | H\u01B0\u1EDBng: \u0110N", y: 320, at: 0, dur: 4.5, sfx: "riser" }], 4.5),
  G("g-ket", "K\u1EBFt \xB7 follow", "canh", [{ type: "scene", kind: "outro", title: "Follow \u0111\u1EC3 xem t\u1EADp sau", sub: "M\u1ED7i ng\xE0y 1 c\u0103n", handle: "@kenh.cua.ban", y: 640, at: 0, dur: 4, sfx: "bell" }, { type: "overlay", kind: "confetti", at: 0.3, dur: 3.5 }], 4),
  G("g-emoji", "Emoji + ch\u1EEF ng\u1EA1c nhi\xEAn", "vui", [{ type: "sticker", icon: "\u{1F631}", size: 220, x: 0.5, y: 420, loop: "shake", at: 0, dur: 2.5, sfx: "boing" }, { type: "text", text: "KH\xD4NG TH\u1EC2 TIN N\u1ED4I", look: "outline", size: 84, font: "Anton", upper: true, anim: "stagger", y: 680, at: 0.2, dur: 2.3 }], 2.5),
  G("g-muitenxuong", "M\u0169i t\xEAn ch\u1EC9 xu\u1ED1ng", "vui", [{ type: "sticker", icon: "\u{1F447}", size: 180, x: 0.5, y: 1e3, loop: "bob", at: 0, dur: 3, sfx: "pop" }, { type: "text", text: "B\u1EA5m v\xE0o \u0111\xE2y", look: "solid", bg: "#FF2D55", color: "#FFFFFF", size: 60, radius: 999, anim: "pop", y: 880, at: 0.2, dur: 2.8 }]),
  G("g-lua", "L\u1EEDa HOT", "vui", [{ type: "sticker", icon: "\u{1F525}", size: 170, x: 0.22, y: 470, loop: "pulse", at: 0, dur: 3 }, { type: "text", text: "HOT NH\u1EA4T TU\u1EA6N", look: "solid", bg: "#FF6B00", color: "#FFFFFF", font: "Bungee", size: 70, x: 0.6, width: 700, anim: "right", y: 480, at: 0.15, dur: 2.85, sfx: "whoosh" }])
];
var FX_PRESETS = [
  G("f-bungno", "M\u1EDF \u0111\u1EA7u b\xF9ng n\u1ED5", "fx", [{ type: "fx", style: "flash", amount: 60, at: 0, dur: 0.5 }, { type: "overlay", kind: "flare", amount: 80, at: 0, dur: 2 }, { type: "zoom", style: "punch", scale: 1.25, at: 0, dur: 1, sfx: "boom" }], 2),
  G("f-mo", "M\u01A1 m\xE0ng", "fx", [{ type: "fx", style: "dreamy", amount: 60, at: 0, dur: 4 }, { type: "overlay", kind: "bokeh", amount: 55, at: 0, dur: 4 }], 4),
  G("f-phimcu", "Phim c\u0169", "fx", [{ type: "overlay", kind: "grain", amount: 90, at: 0, dur: 4 }, { type: "overlay", kind: "dust", amount: 80, at: 0, dur: 4 }, { type: "fx", style: "vhs", amount: 40, at: 0, dur: 4 }], 4),
  G("f-chay", "Ch\xE1y phim chuy\u1EC3n c\u1EA3nh", "fx", [{ type: "overlay", kind: "filmburn", amount: 90, at: 0, dur: 1.2, sfx: "whoosh-nhe" }], 1.2),
  G("f-glitch", "Glitch nhanh", "fx", [{ type: "fx", style: "glitch", amount: 80, at: 0, dur: 0.5, sfx: "glitch" }], 0.5),
  G("f-loa", "L\xF3a s\xE1ng to\u1EA3", "fx", [{ type: "overlay", kind: "lightleak", amount: 80, at: 0, dur: 3 }, { type: "fx", style: "glow", amount: 50, at: 0, dur: 3 }], 3),
  G("f-lehoi", "L\u1EC5 h\u1ED9i ph\xE1o gi\u1EA5y", "fx", [{ type: "overlay", kind: "confetti", amount: 100, at: 0, dur: 3, sfx: "tada" }], 3),
  G("f-tuyet", "Tuy\u1EBFt r\u01A1i", "fx", [{ type: "overlay", kind: "snow", amount: 80, at: 0, dur: 5 }], 5),
  G("f-sangbay", "H\u1EA1t s\xE1ng bay", "fx", [{ type: "overlay", kind: "particles", amount: 70, at: 0, dur: 4 }], 4),
  G("f-tia", "Tia n\u1EAFng chi\u1EBFu", "fx", [{ type: "overlay", kind: "rays", amount: 70, at: 0, dur: 4 }], 4),
  G("f-rung", "Rung s\u1ED1c", "fx", [{ type: "zoom", style: "shake", scale: 1.15, at: 0, dur: 0.8, sfx: "impact" }, { type: "fx", style: "rgb", amount: 60, at: 0, dur: 0.6 }], 0.8),
  G("f-nhip", "N\u1EA3y theo nh\u1ECBp", "fx", [{ type: "fx", style: "beat", amount: 60, at: 0, dur: 6 }], 6),
  G("f-dentrang", "\u0110en tr\u1EAFng h\u1ED3i t\u01B0\u1EDFng", "fx", [{ type: "fx", style: "bw", amount: 70, at: 0, dur: 4 }, { type: "overlay", kind: "grain", amount: 70, at: 0, dur: 4 }], 4)
];
var TRANS_PRESETS = [
  { id: "tr-lia", name: "Lia nhanh + v\xFAt", v: { transition: "whip", exit: "whip", sfx: "whoosh-manh", sfxOff: -0.12 } },
  { id: "tr-chop", name: "Ch\u1EDBp tr\u1EAFng + m\xE1y \u1EA3nh", v: { transition: "flash", exit: "flash", sfx: "camera" } },
  { id: "tr-phong", name: "Ph\xF3ng m\u01B0\u1EE3t", v: { transition: "zoom", exit: "fade", sfx: "whoosh-nhe" } },
  { id: "tr-glitch", name: "Glitch", v: { transition: "glitch", exit: "cut", sfx: "glitch" } },
  { id: "tr-quet", name: "Qu\xE9t ngang", v: { transition: "wipe", exit: "wipe", sfx: "swipe" } },
  { id: "tr-cheo", name: "Qu\xE9t ch\xE9o", v: { transition: "diag", exit: "fade", sfx: "swoosh" } },
  { id: "tr-tron", name: "M\u1EDF tr\xF2n", v: { transition: "circle", exit: "circle", sfx: "pop" } },
  { id: "tr-roi", name: "R\u01A1i n\u1EA3y", v: { transition: "drop", exit: "up", sfx: "boing" } },
  { id: "tr-nhoe", name: "M\u1EDD nh\xF2e \xEAm", v: { transition: "blur", exit: "blur", sfx: "whoosh-nhe" } },
  { id: "tr-xoay", name: "Xoay v\xE0o", v: { transition: "spin", exit: "zoomout", sfx: "swoosh" } },
  { id: "tr-giua", name: "M\u1EDF t\u1EEB gi\u1EEFa", v: { transition: "split", exit: "fade", sfx: "whoosh" } },
  { id: "tr-cat", name: "C\u1EAFt th\u1EB3ng (kh\xF4ng ti\u1EBFng)", v: { transition: "cut", exit: "cut", sfx: void 0 } }
];
var MOTION_PRESETS = [
  { id: "m-trai", name: "Bay v\xE0o t\u1EEB tr\xE1i \u2192 ra ph\u1EA3i", kf: (d) => [{ t: 0, dx: -700, op: 0 }, { t: 0.45, dx: 0, op: 1 }, { t: Math.max(0.5, d - 0.45), dx: 0, op: 1 }, { t: d, dx: 700, op: 0 }] },
  { id: "m-phai", name: "Bay v\xE0o t\u1EEB ph\u1EA3i \u2192 ra tr\xE1i", kf: (d) => [{ t: 0, dx: 700, op: 0 }, { t: 0.45, dx: 0, op: 1 }, { t: Math.max(0.5, d - 0.45), dx: 0, op: 1 }, { t: d, dx: -700, op: 0 }] },
  { id: "m-duoi", name: "Tr\u1ED3i l\xEAn \u2192 bay l\xEAn", kf: (d) => [{ t: 0, dy: 500, op: 0 }, { t: 0.5, dy: 0, op: 1 }, { t: Math.max(0.55, d - 0.4), dy: 0, op: 1 }, { t: d, dy: -400, op: 0 }] },
  { id: "m-cung", name: "L\u01B0\u1EE3n cung v\xE0o", kf: (d) => [{ t: 0, dx: -600, dy: 300, rot: -20, op: 0 }, { t: 0.3, dx: -250, dy: -80, rot: -8, op: 1 }, { t: 0.6, dx: 0, dy: 0, rot: 0 }, { t: d, dx: 0, dy: 0, rot: 0 }] },
  { id: "m-troi", name: "Tr\xF4i ch\xE9o ch\u1EADm", kf: (d) => [{ t: 0, dx: -40, dy: 30, sc: 0.96 }, { t: d, dx: 40, dy: -30, sc: 1.04 }] },
  { id: "m-phong", name: "Ph\xF3ng t\u1EDBi r\u1ED3i d\u1EEBng", kf: (d) => [{ t: 0, sc: 0.3, op: 0 }, { t: 0.35, sc: 1.1, op: 1 }, { t: 0.55, sc: 1 }, { t: d, sc: 1.06 }] },
  { id: "m-lac", name: "L\u1EAFc l\u01B0", kf: (d) => Array.from({ length: Math.max(3, Math.round(d * 2)) + 1 }, (_, k, n = Math.max(3, Math.round(d * 2))) => ({ t: d * k / n, rot: k % 2 ? 6 : -6 })) },
  { id: "m-nhip", name: "Ph\u1EADp ph\u1ED3ng", kf: (d) => Array.from({ length: Math.max(3, Math.round(d * 2)) + 1 }, (_, k, n = Math.max(3, Math.round(d * 2))) => ({ t: d * k / n, sc: k % 2 ? 1.08 : 1 })) }
];
export {
  FX_PRESETS,
  GFX_CATS,
  GFX_PRESETS,
  MOTION_PRESETS,
  TEXT_CATS,
  TEXT_PRESETS,
  TRANS_PRESETS
};
