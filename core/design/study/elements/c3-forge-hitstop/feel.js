// 손맛 조각 (바깥 파일 없음, 캔버스와 DOM 어디에나). 값의 출처는 card.json의 measured
export const feel = {
  // 1. 멈춤: 맞는 순간 세상의 시간만 0. 남은 ms를 빼지 말고 끝나는 시각으로 잰다(빼는 식은 100ms가 76ms로 짧아졌다)
  until: 0,
  stop(ms) { this.until = Math.max(this.until, performance.now() + ms) },      // 톡 50, 탕 80, 쾅 100
  dt(real) { return performance.now() < this.until ? 0 : real },
  // 2. 흔들림: 놀람(0~1)을 더하고, 화면은 놀람의 제곱만큼만 흔든다
  trauma: 0,
  hit(t) { this.trauma = Math.min(1, this.trauma + t) },                       // 톡 .35, 탕 .65, 쾅 .95
  shake(realDt, now, max = { x: 30, y: 22, rot: .026 }) {                      // now는 초, 멈춤 중에도 흐르는 시계
    this.trauma = Math.max(0, this.trauma - 1.5 * realDt);
    if (matchMedia('(prefers-reduced-motion:reduce)').matches) return { x: 0, y: 0, rot: 0 };
    const q = this.trauma ** 2, t = now * 17;
    return { x: max.x * q * noise(1, t), y: max.y * q * noise(2, t), rot: max.rot * q * noise(3, t) }
  },
  // 3. 찌그러짐: 바로 [가로, 세로]를 주고 1로 되돌린다. 뜀 [.6,1.4], 닿음 [1.4,.6]
  back(v, dt, speed = 3.2) { return v < 1 ? Math.min(1, v + speed * dt) : Math.max(1, v - speed * dt) },
  // 4. 봐주기: 땅을 떠난 뒤 100ms, 닿기 전 100ms 안의 누름은 받아 준다
  canJump(sinceGround, sincePress) { return sincePress >= 0 && sincePress <= .1 && sinceGround <= .1 },
  // 5. 차례로 터뜨리기: i번째가 터질 시각(ms). 90에서 시작해 .86배씩, 36 밑으로는 안 줄인다
  popAt(i, first = 90, k = .86, min = 36) { let t = 0, g = first; while (i-- > 0) { t += g; g = Math.max(min, g * k) } return t },
  // 6. 이어질수록 오르는 소리(5음계)
  pitch(i, base = 262) { return base * 2 ** ([0, 2, 4, 7, 9][i % 5] / 12 + Math.floor(i / 5)) }
};
function noise(seed, t) { const h = n => { const x = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453; return (x - Math.floor(x)) * 2 - 1 }, i = Math.floor(t), f = t - i, u = f * f * (3 - 2 * f); return h(i) + (h(i + 1) - h(i)) * u }
