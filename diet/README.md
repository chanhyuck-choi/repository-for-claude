# 다이어트

다이어트 관련 자료(식단, 영양성분, 기록 등)를 모아두는 디렉토리입니다.

## 목록

- [다이어트 계획 (식단·운동·스트레스)](plan.md)
- [헬스 루틴 (주 4회)](workout-routine.html)
- [일일 기록](daily-log.csv)
- [식사 계획 검토 기록](meal-reviews/)
- [주간 캐릭터 이미지 (DUSK)](progress/)
- [주간 상태 카드 생성 스크립트](tools/weekly_card.py)
- [대시보드: DUSK 17주 감량 지도](https://claude.ai/artifact/EKnSCr4dPo1WT8C9UKVwMm) (페이지 원본: [dashboard/index.html](dashboard/index.html))
- [식사 계획 검토 지침](CLAUDE.md)
- [닭가슴살 100g 영양성분](chicken-breast-100g.md)

## 주간 상태 카드 만들기

```bash
python3 diet/tools/weekly_card.py            # 기록이 있는 마지막 주 → diet/progress/week-NN.svg
python3 diet/tools/weekly_card.py --week 3   # 특정 주차
```

`daily-log.csv`의 `workout` 칸에는 `상체A`, `하체A`, `상체B`, `하체B`, `테니스`, `휴식` 중 하나를 적습니다.
카드의 몸은 체중(87 → 77 kg)에 따라 배가 들어가고, 누적 운동 횟수에 따라 어깨와 팔이 커집니다.
