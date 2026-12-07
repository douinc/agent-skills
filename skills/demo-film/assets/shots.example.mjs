/**
 * 장면 목록 예시(shoot.example.ts 의 촬영본용). 실제 영상에서는 film/shots.film.mjs 로 복사해 고친다.
 * 시각은 모두 촬영 표시에서 몇 초 떨어졌는지로 적는다. 다시 찍어도 그대로 맞는다.
 * 소리 파일(n-*.wav)이 assets/audio 에 없으면 assemble 이 빼고 알린다. 처음엔 자막만으로 흐름을 보고, 내레이션은 나중에 넣어도 된다.
 *
 * 조립: node <SKILL_DIR>/scripts/assemble.mjs <촬영 폴더> <이 파일> <HyperFrames 프로젝트>
 */
export default ({ t, box }) => {
  const ready = t("intake", "ready"), send = t("intake", "send", "click"), sent = t("intake", "sent");
  const typing = t("intake", "title.typing");
  const arrived = t("review", "arrived"), approve = t("review", "approve", "click"), approved = t("review", "approved");
  const result = t("intake", "result");
  const pad = (b, x, y = x) => ({ x: b.x - x, y: b.y - y, w: b.w + x * 2, h: b.h + y * 2 });

  const shots = [
    // 제목: 무엇의 시연인지와 "지어낸 자료" 고지.
    { id: "title", card: { title: "요청에서 승인까지", sub: "한 건의 요청을 두 자리에서 따라갑니다", note: "시연용 화면입니다. 내용은 지어낸 자료입니다.", dur: 4.0 },
      audio: [{ at: 0.6, file: "n-title.wav" }] },
    {
      id: "intake", seat: "intake", label: "접수 창구",
      // 처음은 넓게 보여 주고, 글을 쓰는 동안 양식으로 다가간다. 보내기 직후 결과 줄로 옮긴다.
      pieces: [[ready - 0.2, sent + 1.6]],
      cam: [
        { at: typing - 0.6, box: pad(box("intake", "form"), 20), zoom: 1.45, dur: 1.0 },
        { at: sent + 0.1, box: pad(box("intake", "sent-item"), 30), zoom: 1.6, dur: 0.8 },
      ],
      rings: [{ from: sent + 0.2, to: sent + 1.5, box: box("intake", "sent-item"), dim: false }],
      captions: [
        { at: typing - 0.3, dur: 3.6, text: "접수 창구에서 요청을 씁니다." },
        { at: send - 1.0, dur: 2.8, text: "보내기를 누르면 바로 검토실로 갑니다." },
      ],
      audio: [{ at: typing - 0.3, file: "n-intake1.wav" }, { at: send - 1.0, file: "n-intake2.wav" }],
    },
    {
      id: "review", seat: "review", label: "검토실",
      // 도착 직전부터 승인 결과까지. 목록 줄은 화면 폭만큼 넓어 통째로는 크게 확대할 수 없다.
      // 읽어야 할 왼쪽(제목·내용·승인 단추)만 잘라 그 부분으로 다가간다.
      pieces: [[arrived - 0.8, approved + 1.8]],
      cam: [
        { at: arrived + 0.2, box: pad({ ...box("review", "inbox-item"), w: 760 }, 24), zoom: 1.9, dur: 0.9 },
      ],
      rings: [{ from: arrived + 0.4, to: approve - 0.6, box: box("review", "inbox-item") }],
      captions: [
        { at: arrived - 0.3, dur: 3.0, text: "같은 시각, 검토실 목록에 요청이 뜹니다." },
        { at: approve - 0.9, dur: 2.6, text: "검토자는 한 번에 승인합니다." },
      ],
      audio: [{ at: arrived, file: "chime.wav", volume: 0.4, kind: "sfx" }, { at: arrived - 0.3, file: "n-review1.wav" }, { at: approve - 0.9, file: "n-review2.wav" }],
    },
    {
      id: "result", seat: "intake", label: "접수 창구",
      pieces: [[result - 1.0, result + 2.6]],
      cam: [{ at: result - 0.9, box: pad(box("intake", "status"), 120, 60), zoom: 2.0, dur: 0.05 }],
      rings: [{ from: result + 0.1, to: result + 2.4, box: box("intake", "status"), dim: false, pad: 6 }],
      captions: [{ at: result - 0.6, dur: 3.0, text: "결과는 요청한 사람 화면에 바로 돌아옵니다." }],
      audio: [{ at: result - 0.6, file: "n-result.wav" }],
    },
    // 되짚기: 자리별 한 줄. 끝 화면 전에 흐름 전체를 한 번 더.
    { id: "recap", card: { title: "한 건의 요청, 두 자리가 하나로", dur: 6.5, steps: [
      { at: 0.6, who: "접수 창구", what: "요청을 쓰고 보내면" },
      { at: 2.0, who: "검토실", what: "바로 목록에 떠서 승인하고" },
      { at: 3.4, who: "접수 창구", what: "결과가 그대로 돌아옵니다" },
    ] }, captions: [{ at: 0.5, dur: 5.6, text: "요청부터 승인까지, 한 화면씩 이어집니다." }],
      audio: [{ at: 0.5, file: "n-recap.wav" }] },
    { id: "end", card: { title: "예시 앱", sub: "파이프라인 시험용 영상", dur: 3.0 } },
  ];
  // shots.music = { file: "music.mp3", volume: 0.14 };   // 배경음악(영상 길이에 맞춰 자르고 끝을 줄인다)
  shots.style = { accent: "#2f6bff", warm: "#ffd65a" };     // logo: "assets/logo.svg" 를 주면 제목·끝 화면에 얹는다
  return shots;
};
