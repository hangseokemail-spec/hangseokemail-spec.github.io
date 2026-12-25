// 순위 기준(점수) 설명: 수식(영어 원래 표현 + 괄호 안 한국말)과 '자세한 의미 해석'(의미 · 어떤 회사가 골라지나 · 왜 의미가 있나).
// 전략 찾기 카드의 '점수' 단계와 백테스트 순위 기준 설명이 같이 쓴다.
import { FACTORS } from './factors.js';

const TTM = 'TTM(최근 4분기 합)';
const D = {
  mcap: {
    name: 'Market Cap(시가총액)',
    formula: 'Market Cap(시가총액) = Price(주가) × Shares Outstanding(상장 주식 수)',
    order: '값이 큰 순서',
    meaning: '지금 주가로 회사를 통째로 살 때 드는 돈이에요. 시장이 그 회사가 앞으로 벌 이익을 모두 합쳐 매긴 가격이라고 볼 수 있어요.',
    picks: '애플·마이크로소프트·엔비디아(미국), 삼성전자·SK하이닉스(국내)처럼 그 시장을 대표하는 가장 큰 회사들이 뽑혀요.',
    why: '시가총액 상위만 담으면 지수(S&P 500·코스피200)를 몇 종목으로 압축한 것과 비슷해요. 거래가 많고 파산 위험이 작지만, 이미 많이 오른 회사를 비싸게 사게 될 수 있어요(사이즈 팩터와 반대 방향).',
  },
  lowvol: {
    name: 'Volatility(변동성)',
    formula: 'Volatility(변동성) = Std Dev(표준편차) of Monthly Return(월 수익률) × √12 — 낮을수록 상위',
    order: '값이 낮은 순서',
    meaning: '최근 12개월 동안 월 수익률이 평균에서 얼마나 크게 벗어났는지를 연간 기준으로 환산한 숫자예요.',
    picks: '통신·유틸리티·필수소비재·보험·제약처럼 경기 영향을 덜 받고 주가 변동성이 작은 회사들이 많이 뽑혀요.',
    why: '이론상 위험이 크면 수익도 커야 하지만, 실제로는 변동성이 작은 주식의 위험 대비 수익(샤프)이 더 높았어요(저위험 이상현상). 사람들이 큰 수익을 노리고 변동성이 큰 주식을 비싸게 사기 때문이라는 설명이 많아요.',
  },
  'f:rev_yoy': { name: 'Revenue Growth YoY(매출 성장률, 전년 같은 분기 대비)', formula: 'Revenue Growth YoY = Revenue(이번 분기 매출) ÷ Revenue(1년 전 같은 분기 매출) − 1', order: '값이 높은 순서', meaning: '1년 전 같은 분기보다 매출이 얼마나 늘었는지예요. 같은 분기끼리 비교해 계절 영향을 없앴어요.', picks: '새 제품이 잘 팔리거나 업황이 좋아지는 회사(반도체 호황 때 반도체, 신약이 나온 제약사 등)가 상위에 올라요.', why: '매출은 회계 처리로 부풀리기 어려워서 사업이 실제로 커지는지 가장 먼저 보여 줘요. 다만 이미 주가에 반영됐을 수 있어 단독으로 쓰면 효과가 일정하지 않아요.' },
  'f:rev_qoq': { name: 'Revenue Growth QoQ(매출 성장률, 직전 분기 대비)', formula: 'Revenue Growth QoQ = Revenue(이번 분기) ÷ Revenue(직전 분기) − 1', order: '값이 높은 순서', meaning: '바로 앞 분기보다 매출이 얼마나 늘었는지예요. 변화를 빨리 포착하지만 계절 영향도 섞여요.', picks: '연말 성수기가 있는 회사는 4분기에 늘 높게 나와요. 갑자기 주문이 몰린 회사도 상위에 올라요.', why: '추세가 바뀌는 순간을 빨리 포착할 수 있지만, 계절 때문에 생기는 착시가 커서 YoY와 함께 보는 게 좋아요.' },
  'f:oi_yoy': { name: 'Operating Income Growth YoY(영업이익 성장률, 전년 같은 분기 대비)', formula: 'Operating Income Growth YoY = Operating Income(이번 분기 영업이익) ÷ Operating Income(1년 전 같은 분기) − 1 (1년 전이 적자면 계산 안 함)', order: '값이 높은 순서', meaning: '본업으로 번 이익이 1년 전보다 얼마나 늘었는지예요.', picks: '이익이 바닥에서 막 회복하는 회사(업황 회복기의 경기민감주)는 순위가 크게 올라가요.', why: '주가는 결국 이익을 따라가요. 이익 증가 속도가 빠른 회사는 시장 기대를 넘는 일이 많지만, 기저 효과(작년이 너무 나빴던 경우)로 증가율이 실제보다 커 보일 수 있어요.' },
  'f:oi_qoq': { name: 'Operating Income Growth QoQ(영업이익 성장률, 직전 분기 대비)', formula: 'Operating Income Growth QoQ = Operating Income(이번 분기) ÷ Operating Income(직전 분기) − 1', order: '값이 높은 순서', meaning: '바로 앞 분기보다 영업이익이 얼마나 늘었는지예요.', picks: '이익이 막 반등하기 시작한 회사가 상위에 올라요.', why: '변화를 빨리 보여 주지만 일회성 비용·계절 영향을 크게 받아요.' },
  'f:ni_yoy': { name: 'Net Income Growth YoY(순이익 성장률, 전년 같은 분기 대비)', formula: 'Net Income Growth YoY = Net Income(이번 분기 순이익) ÷ Net Income(1년 전 같은 분기) − 1', order: '값이 높은 순서', meaning: '세금·이자까지 뺀 최종 이익이 1년 전보다 얼마나 늘었는지예요.', picks: '본업이 회복한 회사뿐 아니라 자산 매각 이익처럼 일회성 이익이 생긴 회사도 상위에 오를 수 있어요.', why: '주주에게 돌아가는 이익의 변화를 바로 보여 주지만, 일회성 항목이 섞이기 쉬워 영업이익 성장률보다 잡음이 커요.' },
  'f:ni_qoq': { name: 'Net Income Growth QoQ(순이익 성장률, 직전 분기 대비)', formula: 'Net Income Growth QoQ = Net Income(이번 분기) ÷ Net Income(직전 분기) − 1', order: '값이 높은 순서', meaning: '바로 앞 분기보다 순이익이 얼마나 늘었는지예요.', picks: '한 분기 만에 이익이 크게 뛴 회사가 상위에 올라요.', why: '빨리 반응하지만 잡음이 가장 많은 지표예요.' },
  'f:eps_yoy': { name: 'EPS Growth YoY(주당순이익 성장률, 전년 같은 분기 대비)', formula: 'EPS Growth YoY = EPS(이번 분기 주당순이익) ÷ EPS(1년 전 같은 분기) − 1', order: '값이 높은 순서', meaning: '주식 한 주당 이익이 1년 전보다 얼마나 늘었는지예요. 자사주를 사서 주식 수가 줄어도 올라가요.', picks: '이익이 늘거나 자사주 매입을 많이 한 회사가 상위에 올라요.', why: '실적 발표 때 시장이 가장 먼저 보는 숫자예요. 실적 발표 뒤 주가가 같은 방향으로 더 움직이는 현상(PEAD)을 다룬 연구도 여기서 출발했어요.' },
  'f:eps_qoq': { name: 'EPS Growth QoQ(주당순이익 성장률, 직전 분기 대비)', formula: 'EPS Growth QoQ = EPS(이번 분기) ÷ EPS(직전 분기) − 1', order: '값이 높은 순서', meaning: '바로 앞 분기보다 주당순이익이 얼마나 늘었는지예요.', picks: '한 분기 만에 이익이 크게 뛴 회사가 상위에 올라요.', why: '변화를 빨리 보여 주지만 계절·일회성 영향이 커요.' },
  'f:opm': { name: 'Operating Margin(영업이익률)', formula: `Operating Margin(영업이익률) = Operating Income(영업이익, ${TTM}) ÷ Revenue(매출, ${TTM}) — 이익이 매출보다 크면 제외`, order: '값이 높은 순서', meaning: '100원어치 팔아서 본업으로 몇 원을 남기는지예요.', picks: '소프트웨어·플랫폼·반도체 설계·신약처럼 원가가 낮고 가격 결정력이 있는 회사가 상위에 올라요(엔비디아, 알테오젠 등).', why: '이익률이 높다는 건 경쟁자가 쉽게 따라 하지 못하는 해자가 있다는 뜻일 때가 많아요. 수익성(퀄리티) 팩터의 한 형태예요.' },
  'f:npm': { name: 'Net Margin(순이익률)', formula: `Net Margin(순이익률) = Net Income(순이익, ${TTM}) ÷ Revenue(매출, ${TTM})`, order: '값이 높은 순서', meaning: '100원어치 팔아서 세금·이자까지 다 내고 몇 원이 남는지예요.', picks: '영업이익률이 높은 회사에 더해, 빚이 적고 세금 부담이 낮은 회사가 상위에 올라요.', why: '주주에게 실제로 남는 비율이라 이해하기 쉽지만, 일회성 이익이 섞이면 높아 보일 수 있어요.' },
  'f:roe': { name: 'ROE(Return on Equity, 자기자본이익률)', formula: `ROE(자기자본이익률) = Net Income(순이익, ${TTM}) ÷ Average Equity(평균 지배주주 자본, 지금과 1년 전)`, order: '값이 높은 순서', meaning: '주주가 맡긴 돈 100원으로 1년에 몇 원을 버는지예요.', picks: '적은 자본으로 많이 버는 회사(브랜드·플랫폼·소프트웨어), 그리고 자사주를 많이 사서 자본이 줄어든 회사가 상위에 올라요.', why: '워런 버핏이 가장 중요하게 본 지표 중 하나예요. 높은 ROE가 오래 유지되면 회사가 번 돈을 다시 투자해 빠르게 불릴 수 있어요. 다만 빚을 많이 쓰거나 자본이 아주 작으면 실제보다 높게 보여요.' },
};

// 팩터(논문 기준): 수식과 해석
const X = {
  'x:mom121': { name: 'Momentum 12-1(12개월 모멘텀, 최근 1개월 제외)', formula: 'Momentum 12-1 = P(t−1)(지난달 말 가격) ÷ P(t−12)(12개월 전 월말 가격) − 1 · 배당 재투자 가격', meaning: '1년 동안 얼마나 올랐는지를 보되, 직전 한 달은 빼고 봐요.', picks: '최근 1년 시장을 이끈 종목들(반도체 호황기의 반도체, AI 붐의 빅테크 등)이 뽑혀요. 업종이 한쪽으로 쏠리기 쉬워요.', why: '좋은 소식은 주가에 한 번에 반영되지 않고 천천히 반영돼서, 오른 주식이 몇 달 더 오르는 경향이 수십 년 동안 여러 나라에서 확인됐어요. 지난 한 달은 오히려 되돌림(단기 반전)이 있어서 빼요.' },
  'x:rmom': { name: 'Risk-Adjusted Momentum(위험 조정 모멘텀)', formula: 'Risk-Adjusted Momentum = Momentum 12-1(최근 1개월 뺀 1년 수익률) ÷ Volatility(같은 기간 월 수익률 변동성 × √12)', meaning: '상승률을 같은 기간의 변동성으로 나눈 값이에요. 같은 30% 상승이라도 꾸준히 오른 쪽이 순위가 더 높아요.', picks: '롤러코스터처럼 급등락한 주식보다 계단처럼 꾸준히 오른 대형 성장주가 뽑혀요.', why: 'S&P 500 모멘텀 지수가 이 방식이에요. 모멘텀의 가장 큰 약점인 급락(모멘텀 크래시)이 주로 변동성이 큰 종목에서 나와서, 변동성으로 나누면 급락이 줄고 샤프 지수가 높아졌다는 연구가 있어요(Barroso·Santa-Clara 2015).' },
  'x:hi52': { name: '52-Week High Ratio(52주 최고가 근접도)', formula: '52-Week High Ratio = P(t)(지금 월말 가격) ÷ Max P(최근 12번 월말 가격 중 최고)', meaning: '지금 가격이 1년 중 가장 높았던 가격에 얼마나 가까운지예요. 1이면 바로 지금이 최고가예요.', picks: '신고가를 새로 쓰고 있는 종목들이 뽑혀요.', why: '투자자들은 52주 최고가 근처에서 "너무 올랐다"며 덜 사는 경향이 있어서, 좋은 소식이 있어도 주가가 늦게 따라가요. 그래서 최고가 근처 종목이 그 뒤에 더 오르는 일이 많았어요(George·Hwang 2004).' },
  'x:rev1': { name: 'Short-Term Reversal(단기 반전)', formula: 'Short-Term Reversal = −(P(t) ÷ P(t−1) − 1) — 지난달 수익률이 낮을수록 상위', meaning: '지난 한 달 가장 많이 떨어진(덜 오른) 종목을 사요.', picks: '한 달 사이 악재나 수급 영향으로 급락한 종목이 뽑혀요.', why: '한 달 단위로는 과도하게 떨어진 주가가 되돌아오는 경향이 있었어요. 하지만 매달 종목 대부분을 바꿔야 해서 거래비용을 넣으면 효과가 크게 줄어요.' },
  'x:lowbeta': { name: 'Low Beta(낮은 베타)', formula: 'Beta(베타) = Cov(종목 수익률, 시장 수익률) ÷ Var(시장 수익률) · 최근 36개월 월 수익률 — 낮을수록 상위', meaning: '시장이 1% 움직일 때 이 종목이 평균 몇 % 움직였는지예요. 0.5면 시장의 절반만 움직여요.', picks: '보험·통신·필수소비재·유틸리티·대형 제약처럼 시장과 따로 움직이는 회사들이 뽑혀요.', why: '베타가 낮은 주식이 위험 대비 수익이 더 좋았다는 BAB(Betting Against Beta) 연구가 있어요. 레버리지를 못 쓰는 투자자들이 높은 수익을 노리고 고베타 주식을 비싸게 사기 때문이라고 설명해요.' },
  'x:highbeta': { name: 'High Beta(높은 베타)', formula: 'Beta(베타) = Cov(종목 수익률, 시장 수익률) ÷ Var(시장 수익률) · 최근 36개월 — 높을수록 상위', meaning: '시장보다 크게 움직이는 종목을 사요. 1.5면 시장이 10% 오를 때 평균 15% 올라요.', picks: '반도체·성장 기술주·소형 바이오·경기민감주처럼 주가 변동성이 큰 회사들이 뽑혀요.', why: '강세장에서 시장보다 더 벌려는 전략이에요(S&P 500 High Beta 지수). 하락장에서는 그만큼 손실도 커서, 위험 대비 효율은 대개 낮아요.' },
  'x:ep': { name: 'E/P(Earnings Yield, 이익수익률) = 1 ÷ PER', formula: `E/P(이익수익률) = Net Income(순이익, ${TTM}) ÷ Market Cap(그달 말 시가총액) = 1 ÷ PER(주가수익비율)`, meaning: '지금 시가총액으로 회사를 통째로 사면, 1년 이익이 매입 가격의 몇 %인지예요. PER 10배면 E/P 10%예요.', picks: '은행·보험·자동차·철강·에너지처럼 이익에 비해 싸게 거래되는 회사가 뽑혀요. 적자 회사는 하위로 밀려요.', why: '가치 팩터예요. 사람들이 전망이 어두워 보이는 회사를 지나치게 싸게 팔기 때문에, 싼 주식이 평균적으로 더 높은 수익을 냈어요(Basu 1977). 다만 싼 이유가 따로 있는 회사(가치 함정)도 섞여 있어요.' },
  'x:sp': { name: 'S/P(Sales Yield, 매출수익률) = 1 ÷ PSR', formula: `S/P(매출수익률) = Revenue(매출, ${TTM}) ÷ Market Cap(그달 말 시가총액) = 1 ÷ PSR(주가매출비율)`, meaning: '시가총액 1원당 매출이 얼마나 되는지예요.', picks: '유통·자동차·건설·정유처럼 매출은 크지만 이익률이 낮은 회사가 많이 뽑혀요.', why: '이익은 마이너스일 수 있지만 매출은 늘 양수라, 이익이 일시적으로 무너진 회사도 가치를 평가할 수 있어요. 대신 이익을 못 내는 회사도 상위에 오를 수 있어요.' },
  'x:bm': { name: 'B/M(Book-to-Market, 시가총액 대비 장부가) = 1 ÷ PBR', formula: 'B/M(시가총액 대비 장부가) = Book Equity(지배주주 자본, 그 분기말) ÷ Market Cap(그달 말 시가총액) = 1 ÷ PBR(주가순자산비율)', meaning: '회사가 장부에 가진 순자산(자산 − 빚)이 시가총액의 몇 배인지예요. PBR 0.5면 B/M 2예요.', picks: '은행·보험·전력·철강·조선·지주회사처럼 자산은 많은데 주가가 낮은 회사가 뽑혀요(국내: 한국전력·기업은행·POSCO홀딩스 등).', why: 'Fama·French 3팩터 모형의 가치 팩터(HML)가 바로 이 값이에요. 수십 년 동안 장부가에 비해 싼 주식이 비싼 주식보다 수익률이 더 높았지만, 장부가가 브랜드·기술 같은 무형자산을 반영하지 못해 2007~2020년에는 오래 부진했어요.' },
  'x:fcfy': { name: 'FCF Yield(잉여현금흐름 수익률)', formula: `FCF Yield = (CFO(영업현금흐름) − CapEx(설비투자), ${TTM}) ÷ Market Cap(시가총액)`, meaning: '회사가 본업으로 현금을 벌어 공장·설비에 다시 투자하고 실제로 남은 현금이 시가총액의 몇 %인지예요.', picks: '돈을 꾸준히 벌면서 큰 투자가 끝난 회사(통신·담배·성숙한 기술주·금융지주 등)가 뽑혀요.', why: '이익은 회계 처리로 달라질 수 있지만 현금은 조작하기 어려워요. 남는 현금이 많아야 배당·자사주 매입·부채 상환을 할 수 있어서, 가치 지표 중 가장 믿을 만하다고 보는 사람이 많아요.' },
  'x:shy': { name: 'Shareholder Yield(주주환원 수익률)', formula: `Shareholder Yield = (Dividends Paid(배당 지급) + Buybacks(자사주 매입), ${TTM}) ÷ Market Cap(시가총액)`, meaning: '1년 동안 회사가 주주에게 돌려준 돈(배당 + 자사주 매입)이 시가총액의 몇 %인지예요.', picks: '애플·은행·석유회사처럼 배당과 자사주 매입을 많이 하는 회사가 뽑혀요.', why: '미국 회사들은 배당보다 자사주 매입으로 더 많이 돌려줘서, 배당수익률만 보면 놓치는 게 많아요. 배당+자사주를 합친 수익률이 앞으로의 수익률을 더 잘 설명했어요(Boudoukh 외 2007).' },
  'x:gpa': { name: 'GP/A(Gross Profitability, 매출총이익/총자산)', formula: `GP/A = Gross Profit(매출총이익 = 매출 − 매출원가, ${TTM}) ÷ Total Assets(총자산, 그 분기말)`, meaning: '보유 자산 100원으로 1년에 매출총이익을 몇 원 내는지예요.', picks: '소프트웨어·반도체·소비재 브랜드처럼 원가가 낮고 자산을 적게 쓰는 회사가 뽑혀요(국내: SK하이닉스·삼성전자·한미반도체·에이피알 등). 은행·보험은 매출총이익이 없어 빠져요.', why: '매출총이익은 판관비·이자·세금을 빼기 전이라 회계 처리로 부풀리기 어려운, 가장 왜곡이 적은 이익이에요. Novy-Marx(2013)는 이 값이 B/M만큼 수익률을 잘 예측하고, 둘을 같이 쓰면 훨씬 좋아진다고 밝혔어요.' },
  'x:roe': { name: 'ROE(Return on Equity, 자기자본이익률)', formula: `ROE = Net Income(순이익, ${TTM}) ÷ Average Equity(평균 지배주주 자본)`, meaning: '주주가 맡긴 돈 100원으로 1년에 몇 원을 버는지예요.', picks: '적은 자본으로 많이 버는 회사가 뽑혀요. 자본이 0 이하인 회사는 빠져요.', why: 'q-팩터 모형(Hou·Xue·Zhang)의 수익성 팩터가 ROE예요. 수익성이 높은 회사는 그 뒤에도 수익률이 높았어요.' },
  'x:ag': { name: 'Asset Growth(자산성장률) — 낮은 순', formula: 'Asset Growth = Total Assets(총자산, 이번 분기말) ÷ Total Assets(1년 전 같은 분기말) − 1 — 낮을수록 상위', meaning: '1년 동안 회사의 총자산이 얼마나 늘었는지예요. 낮은 순서로 골라요.', picks: '큰 인수합병이나 공격적인 증설을 하지 않고 있던 사업을 차분히 운영하는 회사가 뽑혀요.', why: '자산을 빠르게 늘린 회사(큰 인수, 대규모 증자·차입 투자)는 그 뒤 수익률이 낮았어요(Cooper·Gulen·Schill 2008). Fama·French 5팩터의 투자 팩터(CMA)도 같은 원리예요. 경영진이 업황이 좋을 때 과도하게 투자하는 경향 때문이라고 봐요.' },
  'x:acc': { name: 'Accruals(발생액) — 낮은 순', formula: `Accruals = (Net Income(순이익) − CFO(영업현금흐름), ${TTM}) ÷ Average Total Assets(평균 총자산) — 낮을수록 상위`, meaning: '장부상 이익 중 아직 현금으로 들어오지 않은 부분이 자산에 비해 얼마나 큰지예요. 낮을수록 이익이 현금으로 뒷받침돼요.', picks: '번 만큼 현금이 실제로 들어오는 회사가 뽑혀요. 외상 매출·재고가 갑자기 쌓인 회사는 하위로 밀려요.', why: '현금이 뒷받침되지 않는 이익은 다음 해에 사라지기 쉬운데, 시장이 이를 늦게 알아챘어요(Sloan 1996). 이익의 질을 보는 지표예요.' },
  'x:vm': { name: 'Value + Momentum(가치 + 모멘텀)', formula: 'Score = ½ × Rank(E/P 이익수익률) + ½ × Rank(Momentum 12-1) · Rank = 후보 안 순위를 0~1로', meaning: '싼 정도와 최근 오른 정도를 반반 섞은 점수예요.', picks: '싸면서도 주가가 이미 오르기 시작한 회사가 뽑혀요(가치 함정을 피하는 효과).', why: '가치와 모멘텀은 서로 반대로 움직일 때가 많아서(음의 상관), 같이 쓰면 한쪽이 부진할 때 다른 쪽이 메워 줘요. 8개 시장·자산군 모두에서 확인됐어요(Asness·Moskowitz·Pedersen 2013).' },
  'x:vq': { name: 'Value + Profitability(가치 + 수익성, E/P·영업이익률)', formula: 'Score = ½ × Rank(E/P 이익수익률) + ½ × Rank(Operating Margin 영업이익률)', meaning: '싼 정도와 돈 버는 능력을 반반 섞은 점수예요.', picks: '주가는 싸지만 수익성은 좋은 회사가 뽑혀요.', why: '싼 주식 중에는 정말 부실한 회사가 섞여 있는데, 수익성으로 거르면 그런 회사가 빠져요.' },
  'x:bmgpa': { name: 'Value + Profitability(가치 + 수익성, B/M·GP/A)', formula: 'Score = ½ × Rank(B/M 시가총액 대비 장부가) + ½ × Rank(GP/A 매출총이익/총자산)', meaning: 'Novy-Marx(2013) 원 논문 그대로의 조합이에요.', picks: '자산에 비해 싸면서 자산으로 이익을 잘 내는 회사가 뽑혀요. 은행·보험은 빠져요.', why: '가치주는 대개 수익성이 낮고 우량주는 대개 비싸서, 둘은 성격이 서로 반대예요. 둘을 같이 만족하는 회사를 고르면 하나씩 따로 볼 때보다 훨씬 좋은 성과를 냈어요. 특히 대형주에서 효과가 컸어요.' },
  'x:multi4': { name: 'Four-Factor Composite(네 팩터 평균)', formula: 'Score = ¼ × [Rank(E/P) + Rank(Momentum 12-1) + Rank(Operating Margin) + Rank(Low Volatility)]', meaning: '가치·모멘텀·수익성·낮은 변동성 네 가지를 똑같이 섞은 점수예요.', picks: '네 가지 중 어느 하나도 크게 뒤처지지 않고 고르게 양호한 회사들이 뽑혀요.', why: '팩터마다 잘 되는 시기가 달라서, 여러 개를 섞으면 한 팩터가 오래 부진할 때도 덜 흔들려요.' },
  'x:multi5': { name: 'Five-Factor Composite(다섯 팩터 평균)', formula: 'Score = ⅕ × [Rank(B/M) + Rank(Momentum 12-1) + Rank(GP/A) + Rank(−Asset Growth) + Rank(Low Volatility)]', meaning: '여러 시장에서 반복해 확인된 다섯 계열(가치·모멘텀·수익성·투자·저위험)을 똑같이 섞은 점수예요.', picks: '주가가 싸면서 오르고 있고, 돈을 잘 벌고, 무리하게 자산을 늘리지 않고, 변동성이 작은 회사가 뽑혀요.', why: '서로 상관관계가 낮은 팩터를 묶을수록 근거가 탄탄하고, Jensen·Kelly·Pedersen(2023)은 대부분의 팩터가 93개국에서 재현되고 13개 테마로 묶인다고 밝혔어요.' },
};

/** 순위 설정 → {name, formula, order, meaning, picks, why, paper} */
export function metricDoc(r) {
  const m = r.metric;
  if (m === 'mom') {
    const L = r.lookback || 12, S = r.skip || 0;
    return {
      name: `Momentum ${L}${S ? `-${S}` : ''}(${L}개월 모멘텀${S ? `, 최근 ${S}개월 제외` : ''})`,
      formula: `Momentum = P(t${S ? `−${S}` : ''})(${S ? `${S}개월 전` : '이번 달'} 말 가격) ÷ P(t−${L + S})(${L + S}개월 전 말 가격) − 1 · 배당 재투자 가격`,
      order: '값이 높은 순서',
      meaning: `최근 ${L}개월 동안 얼마나 올랐는지예요${S ? `. 직전 ${S}개월은 빼고 봐요` : ''}.`,
      picks: '최근 시장을 이끈 종목들이 뽑혀요. 업종이 한쪽으로 쏠리기 쉬워요.',
      why: '좋은 소식은 주가에 천천히 반영돼서, 오른 주식이 몇 달 더 오르는 경향이 있어요(Jegadeesh·Titman 1993). 급락장에서는 크게 하락할 수 있어요.',
      paper: 'Jegadeesh·Titman(1993)',
    };
  }
  if (m === 'lowvol' && r.lookback && r.lookback !== 12) {
    const d = D.lowvol;
    return { ...d, formula: d.formula.replace('Monthly Return(월 수익률)', `Monthly Return(최근 ${r.lookback}개월 월 수익률)`), paper: 'Ang 외(2006), Frazzini·Pedersen(2014)' };
  }
  const d = X[m] || D[m];
  if (!d) return null;
  return { order: m === 'x:ag' || m === 'x:acc' || m === 'x:lowbeta' || m === 'x:rev1' ? '점수가 높은 순서(값은 낮을수록 상위)' : '값이 높은 순서', ...d, paper: FACTORS[m]?.paper || (m === 'lowvol' ? 'Ang 외(2006), Frazzini·Pedersen(2014)' : m === 'mcap' ? '지수 구성 방식' : 'Fama·French·Novy-Marx 등 수익성·성장 연구') };
}

/** '자세한 의미 해석' 접기 HTML(esc는 호출하는 쪽 것) */
export function metricDocHtml(doc, esc) {
  if (!doc) return '';
  return `<details class="mdoc"><summary>자세한 의미 해석</summary>
    <dl><dt>무엇을 측정하나</dt><dd>${esc(doc.meaning)}</dd>
    <dt>어떤 회사가 뽑히나</dt><dd>${esc(doc.picks)}</dd>
    <dt>왜 의미가 있나</dt><dd>${esc(doc.why)}</dd>
    <dt>근거</dt><dd>${esc(doc.paper)}</dd></dl></details>`;
}

// ------------------------------------------------------------------ 수식을 수식 모양으로(2026-11-23): 나누기는 분수, 한국말 설명은 작게
const OPS = [' + ', ' − ', ' × ', ' ÷ '];
/** 괄호([], ()) 밖에서만 seps로 자르기 → [조각, 구분자, 조각, …] */
function splitTop(str, seps) {
  const out = []; let depth = 0, last = 0;
  for (let i = 0; i < str.length; i++) {
    const c = str[i];
    if (c === '(' || c === '[') depth++;
    else if (c === ')' || c === ']') depth = Math.max(0, depth - 1);
    else if (depth === 0) {
      const sep = seps.find((s) => str.startsWith(s, i));
      if (sep) { out.push(str.slice(last, i), sep); i += sep.length - 1; last = i + 1; }
    }
  }
  out.push(str.slice(last));
  return out;
}
/** 맨 바깥이 한 쌍의 괄호로 싸여 있으면 [여는, 안, 닫는] */
function wrapped(str) {
  const o = str[0], c = o === '(' ? ')' : o === '[' ? ']' : null;
  if (!c || str[str.length - 1] !== c) return null;
  let d = 0;
  for (let i = 0; i < str.length; i++) {
    if (str[i] === '(' || str[i] === '[') d++;
    else if (str[i] === ')' || str[i] === ']') { d--; if (d === 0 && i < str.length - 1) return null; }
  }
  return [o, str.slice(1, -1), c];
}
const FRAC_CH = { '½': [1, 2], '¼': [1, 4], '⅕': [1, 5], '⅓': [1, 3] };
const frac = (n, d, cls = '') => `<span class="frac${cls}"><span class="fn">${n}</span><span class="fd">${d}</span></span>`;
function term(str, esc, bare = false) {
  const t = str.trim();
  if (FRAC_CH[t]) return frac(...FRAC_CH[t], ' sm');
  if (/^−[([]/.test(t)) return `−${term(t.slice(1), esc)}`;
  const w = wrapped(t);
  if (w && (splitTop(w[1], OPS).length > 1 || splitTop(w[1], [', ']).length > 1)) {
    const [main, , ...tail] = splitTop(w[1], [', ']);
    const inner = expr(main, esc) + (tail.length ? `<span class="fx-k">, ${esc(tail.filter((_, i) => i % 2 === 0).join(', '))}</span>` : '');
    return bare ? inner : `${w[0]}${inner}${w[2]}`;
  }
  // 이름 뒤 한국말 괄호는 작게: Revenue(매출) → Revenue (매출). 괄호 안에 괄호가 있어도 바깥 괄호째로
  let out = '', i = 0;
  while (i < t.length) {
    if (t[i] === '(') {
      let d = 0, j = i;
      for (; j < t.length; j++) { if (t[j] === '(') d++; else if (t[j] === ')') { d--; if (d === 0) break; } }
      const grp = t.slice(i, j + 1);
      const fn = /(Cov|Var|Rank|Max|Min)$/.test(t.slice(0, i)); // 함수 인자는 그대로
      out += /[가-힣]/.test(grp) && !fn ? `<span class="fx-k">${esc(grp)}</span>` : esc(grp);
      i = j + 1;
    } else { out += esc(t[i]); i++; }
  }
  return `<span class="fx-t">${out}</span>`;
}
function expr(str, esc) {
  const parts = splitTop(str.trim(), OPS);
  const items = [parts[0]];
  const ops = [];
  for (let i = 1; i < parts.length; i += 2) { ops.push(parts[i].trim()); items.push(parts[i + 1]); }
  // 나누기는 바로 앞뒤 항을 분수로
  const html = [{ h: term(items[0], esc), i: 0 }];
  for (let i = 0; i < ops.length; i++) {
    if (ops[i] === '÷') { const prev = html.pop(); html.push({ h: frac(prev.frac ? prev.h : term(items[prev.i], esc, true), term(items[i + 1], esc, true)), frac: true }); }
    else { html.push({ h: `<span class="fx-op">${ops[i]}</span>` }); html.push({ h: term(items[i + 1], esc), i: i + 1 }); }
  }
  return html.map((x) => x.h).join('');
}
/** 'A = B ÷ C − 1 · 설명' → 수식 HTML(분수) + 아래 설명 */
export function formulaHtml(f, esc) {
  if (!f) return '';
  const cut = splitTop(f, [' · ', ' — ']);
  const main = cut[0], notes = cut.slice(2).filter((_, i) => i % 2 === 0);
  const sides = splitTop(main, [' = ']).filter((_, i) => i % 2 === 0);
  return `<div class="fx-math"><div class="fx-eq">${sides.map((sd) => `<span class="fx-side">${expr(sd, esc)}</span>`).join('<span class="fx-op fx-eqs">=</span>')}</div>${notes.length ? `<div class="fx-notes">${esc(notes.join(' · '))}</div>` : ''}</div>`;
}
