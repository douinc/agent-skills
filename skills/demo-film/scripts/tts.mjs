/**
 * 대사 한 줄(또는 대본 한 덩어리)을 OpenRouter 음성 합성으로 만든다.
 * 사용: node tts.mjs <결과.wav|mp3> <모델> <목소리|-> <지시문|-> <대사>
 *   google/·heygen/ 모델은 PCM 으로 받아 WAV 머리를 붙이고, 나머지는 mp3 로 받는다.
 *   ZDR(데이터 보관 안 함)·학습 거부를 요청에 늘 넣는다. 대본에 실명·개인 정보가 없어도 기본값으로 둔다.
 * 키는 환경 변수 OPENROUTER_API_KEY 로 받는다. 키를 파일·명령줄에 적지 않는다(references/voice.md "키").
 */
import { writeFileSync } from "node:fs";

const [out, model, voice, instructions, text] = process.argv.slice(2);
const key = process.env.OPENROUTER_API_KEY;
if (!key) throw new Error("OPENROUTER_API_KEY 가 없습니다. 키를 환경 변수로 넣어 실행하세요(references/voice.md \"키\").");
const pcm = /^(google|heygen)\//.test(model);
const body = { model, input: text, response_format: pcm ? "pcm" : "mp3", provider: { zdr: true, data_collection: "deny" } };
if (voice && voice !== "-") body.voice = voice;
if (instructions && instructions !== "-") body.instructions = instructions;
const response = await fetch("https://openrouter.ai/api/v1/audio/speech", {
  method: "POST",
  headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
  body: JSON.stringify(body),
});
if (!response.ok) throw new Error(`합성 실패 ${response.status}: ${(await response.text()).slice(0, 300)}`);
let audio = Buffer.from(await response.arrayBuffer());
if (pcm) {
  const mime = response.headers.get("content-type") ?? "";
  const rate = Number(/rate=(\d+)/.exec(mime)?.[1] ?? 24000);
  const header = Buffer.alloc(44);
  header.write("RIFF", 0); header.writeUInt32LE(36 + audio.length, 4); header.write("WAVEfmt ", 8);
  header.writeUInt32LE(16, 16); header.writeUInt16LE(1, 20); header.writeUInt16LE(1, 22);
  header.writeUInt32LE(rate, 24); header.writeUInt32LE(rate * 2, 28); header.writeUInt16LE(2, 32); header.writeUInt16LE(16, 34);
  header.write("data", 36); header.writeUInt32LE(audio.length, 40);
  audio = Buffer.concat([header, audio]);
}
writeFileSync(out, audio);
console.log(`${out} ${(audio.length / 1024).toFixed(0)}KB`);
