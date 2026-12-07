/**
 * 촬영 스크립트 예시: 두 자리(접수 창구, 검토실)에서 한 사건(요청 → 도착 → 승인 → 결과)을 동시에 찍는다.
 * 실제 제품에서는 이 파일을 capture/shoot.ts 로 복사해 주소·로그인·누를 것·표시만 바꾼다.
 *
 * 사용: node shoot.example.ts <결과 폴더> [앱 주소]
 *   앱 주소를 생략하면 같은 폴더의 demo-app.html 을 쓴다(파이프라인 시험용).
 *   실제 제품: 로그인 계정은 환경 변수(FILM_EMAIL, FILM_PASSWORD)로만 받고, 촬영 결과·로그에 남기지 않는다.
 */
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
// 스킬 폴더 밖으로 복사해 쓸 때는 이 경로를 <SKILL_DIR>/scripts/seat.ts 절대 경로로 바꾼다.
const { launch, pause, Shoot } = await import(pathToFileURL(join(here, "../scripts/seat.ts")).href);

const out = resolve(process.argv[2] ?? "takes/example");
const app = process.argv[3] ?? pathToFileURL(join(here, "demo-app.html")).href;
const { browser, context } = await launch();
const shoot = new Shoot(out);
let failed: unknown;

const intakePage = await context.newPage();
await intakePage.goto(`${app}?seat=intake`);
await intakePage.evaluate(() => localStorage.clear()); // 시연 데이터 초기화: 매번 같은 상태에서 시작
const intake = await shoot.seat("intake", intakePage, `${app}?seat=intake`);
const review = await shoot.seat("review", await context.newPage(), `${app}?seat=review`);
await shoot.record();

try {
  // ── 접수 창구: 요청을 쓰고 보낸다 ──
  const a = intake.page;
  intake.mark("ready");
  await pause(1.2);
  await intake.type("title", a.getByTestId("title"), "3층 회의실 프로젝터 교체");
  await intake.type("detail", a.getByTestId("detail"), "화면이 깜빡여 발표가 어렵습니다. 오늘 오후 회의 전에 부탁드립니다.", 0.045);
  await intake.box("form", a.locator("section").first());
  await intake.click("send", a.getByTestId("send"));
  // 보낸 결과가 화면에 뜬 때를 적는다(누른 때와 따로).
  await intake.markWhen("sent", () => a.locator("[data-testid^=sent-]").first().isVisible());
  await intake.box("sent-item", a.locator("[data-testid^=sent-]").first());

  // ── 검토실: 요청이 도착한다 ──
  const b = review.page;
  await review.markWhen("arrived", () => b.locator("[data-testid^=inbox-]").first().isVisible());
  await review.box("inbox-item", b.locator("[data-testid^=inbox-]").first());
  await pause(3.4); // 내레이션 한 줄(약 3초)이 들어갈 만큼 보여 준 뒤 누른다
  await review.click("approve", b.locator("[data-testid^=approve-]").first());
  await review.markWhen("approved", async () => (await b.locator(".pill.ok").count()) > 0);

  // ── 접수 창구: 결과가 돌아온다 ──
  await intake.markWhen("result", async () => (await a.locator("[data-testid^=status-]").first().innerText()) === "승인");
  await intake.box("status", a.locator("[data-testid^=status-]").first());
  await pause(2.5);
  intake.mark("end"); review.mark("end");
} catch (error) {
  failed = error;
  console.log(`실패: ${(error as Error).message.split("\n")[0]}`);
  for (const seat of shoot.seats) await seat.page.screenshot({ path: join(out, `failed-${seat.name}.png`) }).catch(() => {});
} finally {
  await shoot.finish({ app: app.startsWith("file:") ? "demo-app.html" : new URL(app).host });
  await browser.close();
}
if (failed) process.exit(1);
