// 뉴스 · 공시 검색 화면의 선택지 (spec/08-뉴스공시검색.md). 칩을 늘리거나 바꿀 때는 여기만 고친다
export const KINDS = [
  { key: 'all', label: '전체' },
  { key: 'news', label: '뉴스' },
  { key: 'disclosure', label: '공시' },
]

export const PERIODS = [
  { key: '7d', label: '7일' },
  { key: '30d', label: '30일' },
  { key: '90d', label: '90일' },
  { key: '1y', label: '1년' },
]

// 자주 치는 검색어. 누르면 검색창에 들어간다
export const KEYWORDS = ['유상증자', 'CB', '공급계약', '특징주', '단독']

export const DEFAULT_FILTER = { kind: 'all', period: '30d' }
