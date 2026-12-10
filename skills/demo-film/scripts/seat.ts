/**
 * 웹 화면을 "자리(seat)"별로 찍는 촬영 도구. 촬영 스크립트(제품마다 하나 쓴다)가 이 파일을 가져다 쓴다.
 *
 *   - 자리마다 Chrome 화면을 CDP screencast 로 받아 30fps 영상으로 묶는다. 2배 화소(3840×2160)로 찍어 두면 조립에서 2배까지 확대해도 글자가 또렷하다.
 *     자리가 많아 장 수가 20장/초 아래로 떨어지면(finish 출력) FILM_SCALE=1.5 로 낮춘다.
 *   - 포인터를 옮기고, 누르고, 강조할 칸의 좌표를 시각과 함께 events 에 적는다. 실제 포인터는 화면에 찍히지 않는다.
 *     조립(assemble.mjs)이 이 기록을 보고 포인터·누름 물결·확대·강조 테두리를 그린다.
 *   - 여러 자리를 한 사건으로 동시에 찍으면(접수·검토·관리자처럼) 같은 시각 축에 놓인다(videos[].offset).
 *
 * 쓰는 법(Node 22.6 이상은 .ts 를 바로 실행한다):
 *   import { launch, Shoot } from "<SKILL_DIR>/scripts/seat.ts";
 *   const { browser, context } = await launch({ voice: "mic.wav" });      // voice: 가짜 마이크에 흘릴 소리(선택)
 *   const shoot = new Shoot("takes/take-1");
 *   const desk = await shoot.seat("desk", await context.newPage(), "https://app.example.test/inbox");
 *   await shoot.record();                                                  // 모든 자리 녹화 시작
 *   desk.mark("ready"); await desk.click("open", page.getByRole("button", { name: "열기" }));
 *   await desk.box("result", page.getByTestId("result"));
 *   await shoot.finish(); await browser.close();                          // 영상과 shoot.json 을 쓴다
 *
 * 결과: <out>/<자리>.mp4 와 <out>/shoot.json { at, viewport, scale, videos[{seat, offset, file, seconds, frames}], events[] }
 * events: { seat, t, type: mark|move|click|box|scroll, name, x?, y?, box?, note? }  t 는 그 자리 영상의 초.
 */
import { execFileSync } from "node:child_process";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join, resolve } from "node:path";
import type { Browser, BrowserContext, Locator, Page } from "playwright";

/** playwright 는 이 스킬 폴더가 아니라 촬영하는 프로젝트(지금 폴더)의 node_modules 에서 읽는다. */
const projectRequire = createRequire(join(process.cwd(), "package.json"));
const playwright = () => {
  try { return projectRequire("playwright") as typeof import("playwright"); }
  catch { throw new Error("playwright 를 찾지 못했습니다. 촬영할 프로젝트 폴더에서 실행하거나, 그 폴더에 npm i -D playwright && npx playwright install chromium"); }
};

export type Box = { x: number; y: number; w: number; h: number };
export type FilmEvent = { seat: string; t: number; type: "mark" | "move" | "click" | "box" | "scroll"; name: string; x?: number; y?: number; box?: Box; note?: string };

/**
 * 시계는 단조 시계(performance.now)만 쓴다. Date.now 와 화면 장의 metadata.timestamp 는 벽시계라서, 시계 맞춤(WSL·NTP)이 한 번
 * 일어나면 몇 초씩 앞뒤로 뛴다. 그러면 표시 시각과 영상 시각이 그만큼 어긋나 엉뚱한 화면이 나간다(실측 8초).
 * 장의 시각도 받은 때의 단조 시계로 잰다. 받기까지 걸리는 0.05~0.1초는 모든 장에 같게 들어가 상쇄된다.
 */
const now = () => performance.now() / 1000;
export const pause = (seconds: number) => new Promise((done) => setTimeout(done, seconds * 1000));

/**
 * 촬영용 Chrome 을 띄운다. 1920×1080, 한국어, 2배 화소가 기본이다.
 * voice 를 주면 그 소리 파일을 가짜 마이크로 한 번 흘린다(음성 입력 기능을 사람 없이 찍을 때). 파일 끝에 2초쯤 빈 소리를 붙여 두면 마지막 말이 잘리지 않는다.
 */
export async function launch(options: { voice?: string; scale?: number; width?: number; height?: number; headless?: boolean } = {}): Promise<{ browser: Browser; context: BrowserContext; scale: number }> {
  const scale = options.scale ?? Number(process.env.FILM_SCALE ?? 2);
  // deviceScaleFactor 만으로는 headless screencast 가 CSS 크기(1920×1080)로 온다. 이 플래그가 있어야 실제 2배(3840×2160) 장이 온다.
  // 여러 자리를 한 창에 탭으로 열면 앞에 없는 탭은 그리기가 미뤄져 녹화가 몇 초씩 늦거나 멈춘다. 백그라운드 억제를 끈다.
  const args = [`--force-device-scale-factor=${scale}`, "--disable-renderer-backgrounding", "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows"];
  if (options.voice) args.push("--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", `--use-file-for-fake-audio-capture=${resolve(options.voice)}%noloop`);
  const browser = await playwright().chromium.launch({ args, headless: options.headless ?? true });
  const context = await browser.newContext({
    locale: "ko-KR", timezoneId: "Asia/Seoul",
    viewport: { width: options.width ?? 1920, height: options.height ?? 1080 }, deviceScaleFactor: scale,
    permissions: options.voice ? ["microphone"] : [],
  });
  return { browser, context, scale };
}

/** 한 사건의 촬영. 자리들을 모아 같이 녹화하고 끝에 영상과 기록을 쓴다. */
export class Shoot {
  readonly out: string;
  readonly events: FilmEvent[] = [];
  readonly seats: Seat[] = [];
  readonly meta: Record<string, unknown> = {};
  constructor(out: string) { this.out = resolve(out); mkdirSync(this.out, { recursive: true }); }

  /** 자리를 하나 연다. url 을 주면 그리로 간다. 녹화는 record() 에서 모든 자리를 한꺼번에 시작한다. */
  async seat(name: string, page: Page, url?: string): Promise<Seat> {
    if (url) await page.goto(url);
    const seat = new Seat(name, page, this);
    this.seats.push(seat);
    return seat;
  }

  async record(): Promise<void> { for (const seat of this.seats) await seat.record(); }

  /** 녹화를 멈추고 자리마다 영상을 묶은 뒤 shoot.json 을 쓴다. */
  async finish(extra: Record<string, unknown> = {}): Promise<string> {
    await Promise.all(this.seats.map((seat) => seat.halt()));
    const shared = Math.min(...this.seats.map((seat) => seat.start));
    const videos = [];
    for (const seat of this.seats) videos.push({ seat: seat.name, offset: Number((seat.start - shared).toFixed(3)), ...(await seat.finish()) });
    const page = this.seats[0]?.page;
    const viewport = page?.viewportSize();
    const scale = await page?.evaluate(() => window.devicePixelRatio).catch(() => 2);
    const file = join(this.out, "shoot.json");
    writeFileSync(file, JSON.stringify({ at: new Date().toISOString(), viewport: [viewport?.width ?? 1920, viewport?.height ?? 1080], scale, ...this.meta, ...extra, videos, events: this.events }, null, 1));
    for (const video of videos) console.log(`${video.seat}: ${video.file} ${video.seconds}초 · ${video.frames}장(${(video.frames / video.seconds).toFixed(1)}장/초)`);
    console.log(`촬영 기록: ${file}`);
    return file;
  }
}

/** 한 자리의 화면. 시각은 이 자리 영상의 첫 장을 0초로 센다. */
export class Seat {
  private frames: { file: string; at: number }[] = [];
  private stop: () => Promise<void> = async () => {};
  private pointer = { x: 960, y: 620 };
  private end = 0;
  start = 0;
  readonly name: string;
  readonly page: Page;
  private readonly shoot: Shoot;
  constructor(name: string, page: Page, shoot: Shoot) { this.name = name; this.page = page; this.shoot = shoot; }

  async record(): Promise<void> {
    const dir = join(this.shoot.out, `.frames-${this.name}`);
    mkdirSync(dir, { recursive: true });
    const cdp = await this.page.context().newCDPSession(this.page);
    cdp.on("Page.screencastFrame", (frame) => {
      if (this.end) return;
      const file = join(dir, `${String(this.frames.length).padStart(6, "0")}.jpg`);
      writeFileSync(file, Buffer.from(frame.data, "base64"));
      this.frames.push({ file, at: now() });
      if (!this.start) this.start = this.frames[0].at;
      void cdp.send("Page.screencastFrameAck", { sessionId: frame.sessionId }).catch(() => {});
    });
    await cdp.send("Page.startScreencast", { format: "jpeg", quality: 93, everyNthFrame: 1 });
    this.stop = async () => { await cdp.send("Page.stopScreencast").catch(() => {}); };
    for (let waited = 0; !this.start && waited < 50; waited += 1) await pause(0.1);
    if (!this.start) this.start = now();
  }

  /** 지금 이 자리 영상의 몇 초인지. */
  get t(): number { return Number((now() - this.start).toFixed(3)); }

  private log(type: FilmEvent["type"], name: string, more: Partial<FilmEvent> = {}): void {
    this.shoot.events.push({ seat: this.name, t: this.t, type, name, ...more });
  }

  /** 이름 붙인 시각. 장면 목록은 이 이름으로 시각을 찾는다("요청 도착", "저장 완료" 같은 상태가 화면에 뜬 때). */
  mark(name: string, note?: string): void { this.log("mark", name, note ? { note } : {}); }

  /** 강조하거나 확대할 칸의 자리. 여러 개가 걸리면 모두 감싸는 네모로 적는다. */
  async box(name: string, target: Locator): Promise<Box | undefined> {
    const boxes = (await Promise.all((await target.all()).map((one) => one.boundingBox()))).filter((b) => b !== null);
    if (!boxes.length) { console.log(`  (자리 없음: ${this.name}/${name})`); return undefined; }
    const x = Math.min(...boxes.map((b) => b.x)), y = Math.min(...boxes.map((b) => b.y));
    const box = { x: Math.round(x), y: Math.round(y), w: Math.round(Math.max(...boxes.map((b) => b.x + b.width)) - x), h: Math.round(Math.max(...boxes.map((b) => b.y + b.height)) - y) };
    this.log("box", name, { box });
    return box;
  }

  /** 포인터를 사람처럼(끝에서 느려지게) 옮긴다. 조립할 때 이 시각에 그 자리에 닿게 그린다. */
  async move(name: string, target: Locator, seconds = 0.9): Promise<{ x: number; y: number }> {
    await target.scrollIntoViewIfNeeded();
    const b = await target.boundingBox();
    if (!b) throw new Error(`${this.name}/${name}: 화면에 없습니다`);
    const to = { x: Math.round(b.x + b.width / 2), y: Math.round(b.y + b.height / 2) };
    const steps = Math.max(8, Math.round(seconds * 30));
    for (let i = 1; i <= steps; i += 1) {
      const k = 1 - (1 - i / steps) ** 3;
      await this.page.mouse.move(this.pointer.x + (to.x - this.pointer.x) * k, this.pointer.y + (to.y - this.pointer.y) * k);
      await pause(seconds / steps);
    }
    this.pointer = to;
    this.log("move", name, { ...to, box: { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) } });
    return to;
  }

  /** 포인터를 옮기고 잠깐(0.35초) 머문 뒤 누른다. 머무는 사이가 있어야 보는 사람이 어디를 누르는지 따라온다. */
  async click(name: string, target: Locator, seconds = 0.9): Promise<void> {
    const at = await this.move(name, target, seconds);
    await pause(0.35);
    this.log("click", name, at);
    await this.page.mouse.click(at.x, at.y);
  }

  /** 글자를 사람 속도로 친다(한 글자 70ms 안팎). */
  async type(name: string, target: Locator, text: string, perChar = 0.07): Promise<void> {
    await this.click(name, target);
    this.mark(`${name}.typing`);
    for (const char of text) { await this.page.keyboard.type(char); await pause(perChar * (0.6 + Math.random() * 0.8)); }
    this.mark(`${name}.typed`);
  }

  /** 휠을 조금씩 굴려 부드럽게 내린다. 장면 목록에서 <name>.from / <name>.to 로 찾는다. */
  async scroll(name: string, pixels: number, seconds = 1.1): Promise<void> {
    this.log("scroll", `${name}.from`);
    const steps = Math.round(seconds * 30);
    for (let i = 0; i < steps; i += 1) { await this.page.mouse.wheel(0, pixels / steps); await pause(seconds / steps); }
    await pause(0.25);
    this.log("scroll", `${name}.to`);
  }

  /** 조건이 참이 될 때까지 기다렸다가 표시를 남긴다. 화면에 실제로 뜬 때를 적으려고 쓴다. */
  async markWhen(name: string, condition: () => Promise<boolean>, limitSeconds = 30): Promise<boolean> {
    for (let waited = 0; waited < limitSeconds * 20; waited += 1) {
      if (await condition().catch(() => false)) { this.mark(name); return true; }
      await pause(0.05);
    }
    console.log(`  (${limitSeconds}초 안에 오지 않음: ${this.name}/${name})`);
    return false;
  }

  async halt(): Promise<void> { this.end = now(); await this.stop(); }

  /** 받은 장들을 30fps 영상으로 묶는다. 화면이 멈춰 있던 동안은 같은 장을 그만큼 늘려 실제 시간을 지킨다. */
  async finish(): Promise<{ file: string; seconds: number; frames: number }> {
    const end = this.end || now();
    const dir = join(this.shoot.out, `.frames-${this.name}`);
    if (!this.frames.length) throw new Error(`${this.name}: 받은 화면이 없습니다`);
    const list = this.frames.map((frame, i) => `file '${frame.file}'\nduration ${Math.max(0.001, (this.frames[i + 1]?.at ?? end) - frame.at).toFixed(4)}`).join("\n")
      + `\nfile '${this.frames.at(-1)!.file}'\n`;
    writeFileSync(join(dir, "list.txt"), list);
    const file = join(this.shoot.out, `${this.name}.mp4`);
    // 키프레임을 촘촘히(15장마다) 두어야 조립·렌더에서 어느 시각으로든 바로 넘어간다.
    execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", join(dir, "list.txt"), "-vf", "fps=30,format=yuv420p",
      "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-g", "15", "-movflags", "+faststart", file]);
    rmSync(dir, { recursive: true, force: true });
    return { file: `${this.name}.mp4`, seconds: Number((end - this.start).toFixed(2)), frames: this.frames.length };
  }
}

/** 지도·차트처럼 조각이 늦게 뜨는 화면에서, 이미지 수가 1.5초 동안 그대로이고 모두 받아졌으면 다 뜬 것으로 본다. */
export async function imagesSettled(page: Page, pattern = /map|tile/, limitSeconds = 45): Promise<boolean> {
  let last = -1, still = 0;
  for (let i = 0; i < limitSeconds * 2; i++) {
    const [count, waiting] = await page.evaluate((source) => {
      const re = new RegExp(source);
      const images = [...document.querySelectorAll("img")].filter((img) => re.test(img.src));
      return [images.length, images.filter((img) => !img.complete).length];
    }, pattern.source);
    still = count > 0 && waiting === 0 && count === last ? still + 1 : 0;
    if (still >= 3) return true;
    last = count;
    await pause(0.5);
  }
  return false;
}
