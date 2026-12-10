/**
 * 촬영 기록과 장면 목록으로 HyperFrames 구성(index.html)을 만든다.
 * 장면마다 확대·이동(카메라), 그린 포인터와 누름 물결, 강조 테두리, 자막 상자, 목소리·효과음·배경음악을 얹는다.
 *
 * 사용: node <SKILL_DIR>/scripts/assemble.mjs <촬영 폴더> <장면 목록.mjs> [HyperFrames 프로젝트 폴더]
 *   프로젝트 폴더를 생략하면 장면 목록 파일이 있는 폴더다. 그 폴더에 index.html 을 쓰고, 촬영 영상을 assets/take/ 로 복사한다.
 * 그다음: cd <프로젝트> && npx hyperframes check && npx hyperframes snapshot --at … && npx hyperframes render
 *
 * 촬영 폴더에서 읽는 것
 *   shoot.json        seat.ts 가 쓴 기록 { scale, videos[{seat, file, offset}], events[] }
 *   extra-*.json      다른 도구로 찍은 자리(데스크톱 앱, 휴대폰 화면 등) { videos[{seat, file}], events[] }. 같은 형식으로 합친다.
 *   patch.json        자동으로 못 잡은 것을 손으로 고친다(선택)
 *                     { "drop": ["자리/이름"…], "add": [사건…], "shift": { "자리/이름": 초 } }
 *                     shift: 화면이 기록보다 늦게 그려진 표시를 그만큼 민다(frame-change.py 로 잰 값).
 *
 * 장면 목록(shots.*.mjs)은 default export 로 함수 하나를 낸다: ({ t, box, has }) => 장면 배열.
 *   t(자리, 이름, 종류?)  그 표시의 시각(그 자리 영상의 초)   box(자리, 이름)  그 칸의 자리   has(자리, 이름)  있는지
 * 장면 하나의 칸(시각은 모두 화면 속 시각, 즉 촬영 영상의 초로 적는다. 여기서 완성 영상 시각으로 바꾼다)
 *   id, seat           어느 자리 영상인지. clip: "people/s01.mp4" 면 촬영 밖 영상(사람 장면 등, assets/ 기준)
 *   label              왼쪽 위 장소 표시("본사 · 검토실")
 *   pointer            "touch"(기본, 반투명 동그라미) | "arrow"(PC 마우스 화살표) | "none"(그리지 않음)
 *   pieces   [[부터, 까지, 배속?]…]  쓸 구간. 사이는 잘린다.
 *   cam      [{ at, box?, zoom?, dur?, ease?, fit? }]  그 시각에 box 가 화면 가운데(조금 위)에 오도록 확대. box 가 없으면 전체 화면.
 *                      칸이 잘릴 만큼 크게 확대하면 배율을 줄인다(fit: false 면 그대로).
 *   rings    [{ from, to, box, dim?, pad? }]     강조 테두리. dim 이 false 가 아니면 나머지를 어둡게 한다.
 *   captions [{ at, dur, text, who? }]           자막 상자. who 는 말하는 사람(노란 꼬리표).
 *   audio    [{ at, file, volume?, kind? }]      소리(assets/audio 기준). kind: voice(기본)|sfx|bed. 말 사이 빈틈 검사는 voice 만 본다.
 *   card     { title, sub?, note?, dur, steps?[{at, who, what}] }  영상 없이 글자만 띄우는 제목·되짚기·끝 화면.
 * 배열에 덧붙이는 설정(선택): shots.music = { file, volume? }, shots.style = { accent, warm, ink, logo, font }
 */
import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const take = resolve(process.argv[2] ?? "");
const listFile = resolve(process.argv[3] ?? "");
if (!process.argv[3]) throw new Error("사용: assemble.mjs <촬영 폴더> <장면 목록.mjs> [프로젝트 폴더]");
const here = resolve(process.argv[4] ?? dirname(listFile));
const read = (file) => JSON.parse(readFileSync(file, "utf8").replace(/^\uFEFF/, ""));

// 촬영 기록 모으기: shoot.json + extra-*.json, 그리고 patch.json 으로 손질.
const shoot = existsSync(join(take, "shoot.json")) ? read(join(take, "shoot.json")) : { scale: 1, videos: [], events: [] };
for (const name of readdirSync(take).filter((file) => /^extra-.*\.json$/.test(file)).sort()) {
  const extra = read(join(take, name));
  shoot.videos.push(...(extra.videos ?? []).map((video) => ({ offset: 0, ...video })));
  shoot.events.push(...(extra.events ?? []));
}
const patch = existsSync(join(take, "patch.json")) ? read(join(take, "patch.json")) : {};
const dropped = new Set(patch.drop ?? []);
shoot.events = shoot.events.filter((e) => !dropped.has(`${e.seat}/${e.name}`)).concat((patch.add ?? []).map((e) => ({ ...e, manual: true })));
for (const [key, seconds] of Object.entries(patch.shift ?? {}))
  for (const e of shoot.events) if (`${e.seat}/${e.name}` === key) e.t = Number((e.t + seconds).toFixed(3));
shoot.events.sort((a, b) => a.t - b.t);
shoot.scale ??= 1;

const list = (await import(pathToFileURL(listFile).href)).default;
const find = (seat, name, type) => {
  const hit = shoot.events.find((e) => e.seat === seat && e.name === name && (!type || e.type === type));
  if (!hit) throw new Error(`촬영 기록에 ${seat}/${name}${type ? `(${type})` : ""} 이 없습니다`);
  return hit;
};
const has = (seat, name) => shoot.events.some((e) => e.seat === seat && e.name === name);
const shots = list({ t: (seat, name, type) => find(seat, name, type).t, box: (seat, name) => find(seat, name, "box").box, has });
const style = { accent: "#2f6bff", warm: "#ffd65a", ink: "#16181a", logo: null, ...(shots.style ?? {}) };

mkdirSync(join(here, "assets/take"), { recursive: true });
mkdirSync(join(here, "assets/audio"), { recursive: true });
for (const video of shoot.videos) copyFileSync(join(take, video.file), join(here, "assets/take", `${video.seat}.mp4`));
// 글꼴: 프로젝트 assets/fonts 에 Pretendard 가 있으면 쓴다. 없으면 렌더 기계에 깔린 한글 글꼴로 물러난다.
const fontFiles = { 500: "Pretendard-Medium.otf", 600: "Pretendard-SemiBold.otf", 800: "Pretendard-ExtraBold.otf" };
const fontFaces = Object.entries(fontFiles).filter(([, file]) => existsSync(join(here, "assets/fonts", file)))
  .map(([weight, file]) => `@font-face { font-family: "Film Sans"; font-weight: ${weight}; src: url("assets/fonts/${file}") format("opentype"); }`);
if (fontFaces.length < 3) console.log("assets/fonts 에 Pretendard(Medium·SemiBold·ExtraBold) 가 없어 시스템 한글 글꼴을 씁니다. 렌더 기계마다 글자 모양이 달라질 수 있습니다.");

const W = 1920, H = 1080, FADE = 0.5, LOOK = 486;
const two = (n) => Number(n.toFixed(3));
const esc = (text) => text.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
/** box 가 화면 가운데(조금 위)에 오는 카메라 값. 화면 밖이 보이지 않게 가장자리에서 멈춘다. */
/** 확대한 칸이 화면 밖으로 잘리지 않게 배율 상한을 둔다(폭 92%, 높이 75% 안). 넘으면 줄이고 알린다. */
const fit = (id, box, zoom) => {
  if (!box || zoom <= 1) return zoom;
  const limit = Math.max(1, Math.min((W * 0.92) / box.w, (H * 0.75) / box.h));
  if (zoom > limit + 0.01) { console.log(`  ${id}: 칸(${box.w}×${box.h})이 잘리지 않게 확대 ${zoom} → ${two(limit)}`); return two(limit); }
  return zoom;
};
const view = (box, zoom = 1) => box
  ? { scale: zoom, x: two(clamp(W / 2 - (box.x + box.w / 2) * zoom, W - W * zoom, 0)), y: two(clamp(LOOK - (box.y + box.h / 2) * zoom, H - H * zoom, 0)) }
  : { scale: 1, x: 0, y: 0 };

const html = [], motion = [], sounds = [];
let cursor = 0, soundCount = 0;
const lengths = {};
const length = (file) => (lengths[file] ??= Number(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", join(here, "assets/audio", file)]).toString()));
/** 소리 하나. 겹쳐 울려도 되도록 줄(track)을 따로 준다. */
const missing = new Set();
const NOT_VOICE = /click|whoosh|chime|music|bed|sfx|ambience|room/i; // kind 를 안 적은 소리는 이름으로 가린다
const sound = (at, file, volume = 1, kind = "voice") => {
  if (!existsSync(join(here, "assets/audio", file))) { missing.add(file); return; }
  sounds.push(`<audio class="clip" id="a${soundCount}" src="assets/audio/${file}" data-start="${two(Math.max(0, at))}" data-duration="${two(length(file))}" data-track-index="${10 + soundCount++}" data-volume="${volume}" data-kind="${kind}"></audio>`);
};

shots.forEach((shot, index) => {
  const id = `s${index}`, start = cursor;
  // 화면 속 시각 → 영상 시각. 잘라 낸 사이에 든 시각은 다음 구간의 처음으로 민다.
  let filmAt = start;
  if (shot.card) shot.pieces = [[0, shot.card.dur]]; // 제목·끝 화면은 영상 없이 글자만 띄운다
  const pieces = shot.pieces.map(([from, to, rate = 1]) => { const piece = { from, to, rate, film: filmAt }; filmAt += (to - from) / rate; return piece; });
  const end = filmAt;
  const film = (t) => {
    for (const piece of pieces) { if (t < piece.from) return piece.film; if (t <= piece.to) return piece.film + (t - piece.from) / piece.rate; }
    return end;
  };
  const inside = (t) => pieces.some((piece) => t >= piece.from && t <= piece.to);
  const last = index === shots.length - 1;

  const source = shot.clip ? `assets/${shot.clip}` : `assets/take/${shot.seat}.mp4`;
  if (!shot.card && !shot.clip && !shoot.videos.some((video) => video.seat === shot.seat)) throw new Error(`${shot.id}: 자리 ${shot.seat} 의 영상이 촬영 폴더에 없습니다`); // clip: 사람이 나오는 장면처럼 촬영 기록 밖의 영상
  const clips = shot.card ? [] : pieces.map((piece, i) => {
    const hold = i === pieces.length - 1 && !last ? FADE * piece.rate : 0; // 다음 장면이 겹쳐 들어오는 동안 계속 보인다
    return `<video class="clip footage" id="${id}v${i}" src="${source}" muted playsinline data-start="${two(piece.film)}" data-duration="${two((piece.to - piece.from + hold) / piece.rate)}" data-media-start="${two(piece.from)}"${piece.rate === 1 ? "" : ` data-playback-rate="${piece.rate}"`} data-track-index="${index % 2}"></video>`;
  });
  const rings = (shot.rings ?? []).map((ring, i) => {
    const pad = ring.pad ?? 8, b = ring.box;
    motion.push(`tl.fromTo("#${id}r${i}", { opacity: 0, scale: 1.04 }, { opacity: 1, scale: 1, duration: 0.35, ease: "power2.out" }, ${two(film(ring.from))});`,
      `tl.to("#${id}r${i}", { opacity: 0, duration: 0.3, ease: "power1.in" }, ${two(Math.max(film(ring.from) + 0.4, film(ring.to) - 0.3))});`);
    return `<div class="ring${ring.dim === false ? "" : " dim"}" id="${id}r${i}" style="left:${b.x - pad}px;top:${b.y - pad}px;width:${b.w + pad * 2}px;height:${b.h + pad * 2}px"></div>`;
  });

  // 터치 표시: 손가락이 닿기 직전에 가까이에서 나타나 그 자리로 와서 누르고 사라진다. 누른 자리와 시각은 촬영 기록 그대로다.
  const pointer = [], arrow = shot.pointer === "arrow"; // 터치 화면은 동그라미, PC 는 마우스 화살표
  const seen = shot.clip || shot.card || shot.pointer === "none" ? [] : shoot.events.filter((e) => e.seat === shot.seat && inside(e.t));
  seen.forEach((event, i) => {
    if (event.type === "move") {
      const land = film(event.t), from = Math.max(start + 0.02, land - (arrow ? 0.75 : 0.5));
      const tap = seen.slice(i + 1).find((e) => e.type === "click" && e.name === event.name);
      const gone = (tap ? film(tap.t) : land + 1.1) + 0.5;
      motion.push(`tl.set("#${id}p", { x: ${event.x + (arrow ? -170 : 44)}, y: ${event.y + (arrow ? 120 : 66)} }, ${two(from)});`,
        `tl.to("#${id}p", { opacity: 1, duration: 0.18, ease: "power1.out" }, ${two(from)});`,
        `tl.to("#${id}p", { x: ${event.x}, y: ${event.y}, duration: ${two(land - from)}, ease: "power2.out" }, ${two(from)});`,
        `tl.to("#${id}p", { opacity: 0, duration: 0.25, ease: "power1.in" }, ${two(gone)});`);
    }
    if (event.type === "click") {
      const when = two(film(event.t)), n = pointer.length;
      pointer.push(`<div class="ripple${arrow ? " small" : ""}" id="${id}c${n}" style="left:${event.x - (arrow ? 22 : 44)}px;top:${event.y - (arrow ? 22 : 44)}px"></div>`);
      motion.push(`tl.fromTo("#${id}c${n}", { scale: 0.3, opacity: 0.9 }, { scale: 1.8, opacity: 0, duration: 0.65, ease: "power2.out", immediateRender: false }, ${when});`,
        `tl.to("#${id}p i", { scale: 0.7, duration: 0.11, yoyo: true, repeat: 1, ease: "power1.inOut" }, ${two(when - 0.07)});`);
      sound(when - 0.02, "click.wav", 0.55, "sfx");
    }
  });

  let now = view();
  motion.push(`tl.set("#${id}cam", { x: 0, y: 0, scale: 1 }, ${two(Math.max(0, start - 0.01))});`);
  for (const move of shot.cam ?? []) {
    now = view(move.box, move.fit === false ? move.zoom : fit(shot.id, move.box, move.zoom ?? 1));
    motion.push(`tl.to("#${id}cam", { x: ${now.x}, y: ${now.y}, scale: ${now.scale}, duration: ${move.dur ?? 0.9}, ease: "${move.ease ?? "power2.inOut"}" }, ${two(film(move.at))});`);
  }
  if (index === 0) motion.push(`tl.set("#${id}", { opacity: 1 }, 0);`);
  else {
    motion.push(`tl.fromTo("#${id}", { opacity: 0 }, { opacity: 1, duration: ${FADE}, ease: "power1.inOut" }, ${two(start)});`,
      `tl.fromTo("#${id} .lens", { scale: 1.035 }, { scale: 1, duration: 0.9, ease: "power2.out" }, ${two(start)});`);
    sound(start - 0.1, "whoosh.wav", 0.3, "sfx");
  }
  if (!last) motion.push(`tl.set("#${id}", { opacity: 0 }, ${two(end + FADE)});`);
  if (shot.card) motion.push(`tl.fromTo("#${id} .card > :not(.steps)", { opacity: 0, y: 18 }, { opacity: 1, y: 0, duration: 0.6, stagger: 0.18, ease: "power2.out" }, ${two(start + 0.45)});`);
  // 흐름을 되짚는 화면: 단계가 말에 맞춰 하나씩 켜진다.
  (shot.card?.steps ?? []).forEach((step, i) => motion.push(
    `tl.fromTo("#${id} .step${i}", { opacity: 0, y: 22 }, { opacity: 1, y: 0, duration: 0.5, ease: "power2.out" }, ${two(start + step.at)});`));
  if (shot.label) motion.push(`tl.fromTo("#${id} .chip", { opacity: 0, x: -14 }, { opacity: 1, x: 0, duration: 0.45, ease: "power2.out" }, ${two(start + 0.35)});`);

  html.push(`<div class="shot" id="${id}" style="z-index:${index + 1}">
        <div class="lens" data-layout-allow-overflow><div class="cam" id="${id}cam">
          <div class="native">
            ${clips.join("\n            ")}
          </div>
          ${rings.join("\n          ")}
          ${pointer.join("\n          ")}
          <div class="pointer${arrow ? " arrow" : ""}" id="${id}p"><i></i></div>
        </div></div>
        ${shot.card ? `<div class="card${shot.card.steps ? " flow" : ""}">${style.logo ? `<img src="${style.logo}" alt="" />` : ""}<h1>${esc(shot.card.title)}</h1>${shot.card.steps ? `<div class="steps">${shot.card.steps.map((step, i) =>
          `${i ? `<span class="step${i} arrow">→</span>` : ""}<div class="step step${i}"><b>${i + 1}</b><strong>${esc(step.who)}</strong><span>${esc(step.what)}</span></div>`).join("")}</div>` : ""}${shot.card.sub ? `<p>${esc(shot.card.sub)}</p>` : ""}${shot.card.note ? `<small>${esc(shot.card.note)}</small>` : ""}</div>` : ""}
        ${shot.label ? `<div class="chip"><i></i>${esc(shot.label)}</div>` : ""}
      </div>`);
  (shot.captions ?? []).forEach((line, i) => {
    const when = two(film(line.at));
    html.push(`<div class="clip caption" id="${id}t${i}" data-start="${when}" data-duration="${two(line.dur)}" data-track-index="5" data-track-kind="captions"><p>${line.who ? `<b>${esc(line.who)}</b>` : ""}<span>${esc(line.text)}</span></p></div>`);
    motion.push(`tl.fromTo("#${id}t${i} p", { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.28, ease: "power2.out" }, ${when});`,
      `tl.to("#${id}t${i} p", { opacity: 0, duration: 0.2, ease: "power1.in" }, ${two(when + line.dur - 0.2)});`);
  });
  for (const one of shot.audio ?? []) sound(film(one.at), one.file, one.volume ?? 1, one.kind ?? (NOT_VOICE.test(one.file) ? "sfx" : "voice"));
  console.log(`  ${String(index + 1).padStart(2)} ${shot.id.padEnd(10)} ${two(start).toFixed(1).padStart(6)}초부터 길이 ${(end - start).toFixed(1)}초 · ${shot.card ? "카드" : shot.clip ?? shot.seat}`);
  cursor = end;
});
const total = two(cursor + 0.6);
// 배경 음악: 영상 길이에 맞춰 자르고 끝을 줄여 둔 파일을 깐다.
if (shots.music) {
  // 음악이 영상보다 짧으면 끝이 영상 끝에 맞도록 조금 늦춘다(음높이는 그대로). 15% 넘게 모자라면 그대로 두고 알린다.
  const have = length(shots.music.file), tempo = have < total + 0.3 ? have / (total + 0.3) : 1;
  if (tempo < 0.85) console.log(`음악이 ${two(total - have)}초 모자랍니다. 더 긴 곡이 필요합니다.`);
  execFileSync("ffmpeg", ["-v", "error", "-y", "-i", join(here, "assets/audio", shots.music.file), "-af",
    `${tempo < 1 && tempo >= 0.85 ? `atempo=${tempo.toFixed(4)},` : ""}afade=t=in:d=1.5,afade=t=out:st=${two(total - 3)}:d=3`, "-t", String(total), "-ar", "48000", join(here, "assets/audio/music-cut.wav")]);
  sounds.push(`<audio class="clip" id="music" src="assets/audio/music-cut.wav" data-start="0" data-duration="${total}" data-track-index="9" data-volume="${shots.music.volume ?? 0.15}" data-kind="music"></audio>`);
}
motion.push(`tl.to("#root .shot", { opacity: 0, duration: 0.5, ease: "power1.in" }, ${two(total - 0.55)});`);

writeFileSync(join(here, "index.html"), `<!doctype html>
<!-- demo-film assemble.mjs 가 만든 파일. 직접 고치지 말고 장면 목록이나 patch.json 을 고친 뒤 다시 만든다. 재료: ${take.split("/").at(-1)} -->
<html lang="ko" data-resolution="landscape">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      ${fontFaces.join("\n      ")}
      :root { --ink: ${style.ink}; --accent: ${style.accent}; --warm: ${style.warm}; --font: ${fontFaces.length ? '"Film Sans", sans-serif' : '"Noto Sans KR", sans-serif'}; }
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: ${W}px; height: ${H}px; overflow: hidden; background: var(--ink); font-family: var(--font); }
      #root { position: relative; width: ${W}px; height: ${H}px; background: var(--ink); overflow: hidden; }
      .clip { position: absolute; }
      .shot, .lens { position: absolute; inset: 0; overflow: hidden; }
      .shot { opacity: 0; background: #fff; }
      .cam { position: absolute; left: 0; top: 0; width: ${W}px; height: ${H}px; transform-origin: 0 0; }
      /* 촬영 영상은 찍은 화소 그대로 두고 틀을 줄여 맞춘다. 확대해도 글자가 흐려지지 않는다. */
      .native { position: absolute; left: 0; top: 0; width: ${W * shoot.scale}px; height: ${H * shoot.scale}px; transform: scale(${1 / shoot.scale}); transform-origin: 0 0; }
      .footage { left: 0; top: 0; width: ${W * shoot.scale}px; height: ${H * shoot.scale}px; object-fit: fill; }
      .ring { position: absolute; opacity: 0; border: 3px solid var(--accent); border-radius: 14px; }
      .ring.dim { box-shadow: 0 0 0 4000px rgb(12 16 22 / 36%), 0 0 0 7px color-mix(in srgb, var(--accent) 22%, transparent); }
      .ripple { position: absolute; width: 88px; height: 88px; border-radius: 50%; opacity: 0; border: 4px solid var(--accent); background: color-mix(in srgb, var(--accent) 18%, transparent); }
/* 터치 표시: 손가락이 닿는 자리를 반투명한 동그라미로 그린다. 좌표가 동그라미의 한가운데다. */
      .pointer { position: absolute; left: -29px; top: -29px; width: 58px; height: 58px; opacity: 0; }
      .pointer i { display: block; width: 58px; height: 58px; border-radius: 50%; background: rgb(22 24 26 / 30%); border: 3px solid rgb(255 255 255 / 92%);
        box-shadow: 0 0 0 1.5px rgb(22 24 26 / 45%), 0 6px 18px rgb(22 24 26 / 28%); }
      .ripple.small { width: 44px; height: 44px; border-width: 3px; }
      /* 마우스 화살표: 좌표가 화살촉 끝이다. */
      .pointer.arrow { left: -3px; top: -2px; width: 30px; height: 44px; }
      .pointer.arrow i { width: 30px; height: 44px; border: 0; border-radius: 0; box-shadow: none; transform-origin: 3px 2px; filter: drop-shadow(0 3px 5px rgb(22 24 26 / 40%));
        background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 30 44'%3E%3Cpath d='M3 2v33l8-7 6 14 6-3-6-13h11z' fill='%23fff' stroke='%2316181a' stroke-width='2.4' stroke-linejoin='round'/%3E%3C/svg%3E") no-repeat center / contain; }
      .card { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 26px; background: var(--ink); color: #fff; text-align: center; padding: 0 200px; }
      .card img { width: 120px; height: 120px; }
      .card h1 { font-size: 84px; font-weight: 800; letter-spacing: -0.02em; line-height: 1.22; word-break: keep-all; text-wrap: balance; }
      .card p { font-size: 40px; font-weight: 500; color: rgb(255 255 255 / 72%); line-height: 1.4; word-break: keep-all; text-wrap: balance; }
      .card small { font-size: 28px; font-weight: 500; color: rgb(255 255 255 / 62%); margin-top: 18px; }
      .card.flow { padding: 0 70px 150px; gap: 30px; }
      .card.flow img { width: 76px; height: 76px; }
      .card.flow h1 { font-size: 60px; }
      .card.flow p { font-size: 34px; }
      .steps { display: flex; align-items: stretch; justify-content: center; gap: 14px; margin: 22px 0 10px; }
      .step { width: 392px; padding: 30px 24px 32px; border-radius: 26px; background: rgb(255 255 255 / 8%); border: 1.5px solid rgb(255 255 255 / 16%); display: flex; flex-direction: column; align-items: center; gap: 14px; }
      .step b { width: 52px; height: 52px; border-radius: 50%; background: var(--warm); color: var(--ink); font-size: 28px; font-weight: 800; display: flex; align-items: center; justify-content: center; }
      .step strong { font-size: 38px; font-weight: 800; }
      .step span { font-size: 28px; font-weight: 500; line-height: 1.42; color: rgb(255 255 255 / 78%); word-break: keep-all; text-wrap: balance; }
      .steps .arrow { align-self: center; font-size: 40px; color: rgb(255 255 255 / 45%); }
      .chip { position: absolute; left: 56px; top: 44px; display: flex; align-items: center; gap: 12px; padding: 12px 22px 12px 18px; border-radius: 999px;
        background: rgb(22 24 26 / 86%); color: #fff; font-size: 28px; font-weight: 600; letter-spacing: -0.01em; opacity: 0; }
      .chip i { width: 10px; height: 10px; border-radius: 50%; background: var(--warm); }
      .caption { left: 192px; width: 1536px; bottom: 58px; display: flex; justify-content: center; z-index: 50; }
      .caption p { max-width: 1480px; padding: 18px 34px 20px; border-radius: 18px; background: rgb(18 20 23 / 84%); color: #fff;
        font-size: 42px; font-weight: 600; line-height: 1.32; letter-spacing: -0.012em; text-align: center; word-break: keep-all; text-wrap: balance; }
      .caption b { display: inline-block; margin-right: 16px; padding: 3px 12px 4px; border-radius: 8px; background: var(--warm); color: var(--ink); font-size: 28px; font-weight: 800; vertical-align: 6px; }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="${total}" data-width="${W}" data-height="${H}">
      ${html.join("\n      ")}
      ${sounds.join("\n      ")}
    </div>
    <script>
      window.__timelines = window.__timelines || {};
      const tl = gsap.timeline({ paused: true });
      ${motion.join("\n      ")}
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
`);
if (missing.size) console.log(`assets/audio 에 없는 소리를 뺐습니다: ${[...missing].join(", ")} (효과음은 sfx.sh 로 만든다)`);
console.log(`구성 ${total}초 · 장면 ${shots.length}개 · 재료 ${take} → ${join(here, "index.html")}`);
