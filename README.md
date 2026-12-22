# lotto-data

로또 6/45 역대 당첨번호 CSV. 매주 토요일 추첨 뒤 GitHub Actions가 새 회차를 덧붙인다.

- 파일: [`LottoHistory.csv`](LottoHistory.csv) (1회부터 회차순)
- 주소: `https://raw.githubusercontent.com/BlessBullet/lotto-data/master/LottoHistory.csv`
- 열: `draw`(회차), `date`(추첨일), `n1`~`n6`(당첨번호, 오름차순), `bonus`(보너스 번호)

앱이 위 주소를 직접 읽으므로 저장소 이름, 브랜치 이름, 파일 이름, 열 순서를 바꾸지 않는다.

## 직접 갱신하기

- GitHub: Actions → Update lotto history → Run workflow
- PC: `uv run update.py` 또는 `python update.py` 실행 후 커밋 (Python 3.9 이상, 추가 패키지 없음)

동행복권 결과를 옮긴 비공식 자료다. 당첨 여부는 반드시 [동행복권](https://www.dhlottery.co.kr) 공식 결과로 확인할 것.
