"""동행복권에서 새 로또 6/45 당첨번호를 받아 LottoHistory.csv 끝에 덧붙인다. (표준 라이브러리만 사용)

종료 코드: 0 = 최신이거나 추가함, 또는 결과가 아직 올라오지 않음 / 1 = 받기·검증 실패, 또는 추첨 후 GRACE가 지나도 결과가 없음
"""
import csv
import json
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

CSV_PATH = Path(__file__).with_name("LottoHistory.csv")
HEADER = "draw,date,n1,n2,n3,n4,n5,n6,bonus"
ENDPOINT = "https://www.dhlottery.co.kr/lt645/selectPstLt645InfoNew.do"
PAGE_SIZE = 10
MAX_PAGES = 20
RETRIES = 3

KST = timezone(timedelta(hours=9))
FIRST_DRAW = datetime(2002, 12, 7, 21, 0, tzinfo=KST)  # 1회. 결과가 올라오는 21시 기준
GRACE = timedelta(hours=11)  # 추첨 뒤 이만큼 지나도 결과가 없으면 실패로 알린다 (일요일 아침)


def round_date(no):
    return date(2002, 12, 7) + timedelta(days=7 * (no - 1))


def expected_latest(now):
    return (now - FIRST_DRAW) // timedelta(days=7) + 1


def check(row, no):
    """row = [회차, 날짜, 번호 6개, 보너스]. 잘못됐으면 예외."""
    nums, bonus = row[2:8], row[8]
    if row[0] != no:
        raise ValueError(f"{no}회 자리에 {row[0]}회가 있음")
    if row[1] != round_date(no).isoformat():
        raise ValueError(f"{no}회 추첨일이 {row[1]} (예상 {round_date(no)})")
    if len(set(nums)) != 6 or not all(1 <= n <= 45 for n in nums) or nums != sorted(nums):
        raise ValueError(f"{no}회 번호가 이상함: {nums}")
    if not 1 <= bonus <= 45 or bonus in nums:
        raise ValueError(f"{no}회 보너스가 이상함: {bonus}")


def load():
    lines = CSV_PATH.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != HEADER:
        raise ValueError("CSV 첫 줄이 예상과 다름")
    rows = []
    for no, cols in enumerate(csv.reader(lines[1:]), start=1):
        if len(cols) != 9:
            raise ValueError(f"{no}회 줄의 칸 수가 {len(cols)}")
        row = [int(cols[0]), cols[1], *map(int, cols[2:])]
        check(row, no)
        rows.append(row)
    return rows


def get_page(cursor):
    req = urllib.request.Request(
        f"{ENDPOINT}?srchDir=latest&srchCursorLtEpsd={cursor}",
        headers={"X-Requested-With": "XMLHttpRequest", "User-Agent": "Mozilla/5.0 (compatible; lotto-data)"},
    )
    for attempt in range(1, RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=20) as res:
                items = json.loads(res.read().decode("utf-8"))["data"]["list"]
            break
        except Exception as e:
            print(f"요청 실패 ({attempt}/{RETRIES}): {e!r}", file=sys.stderr)
            if attempt == RETRIES:
                raise
            time.sleep(5 * attempt)

    rows = []
    for it in items or []:
        ymd = str(it["ltRflYmd"])
        rows.append([
            int(it["ltEpsd"]), f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]}",
            *sorted(int(it[f"tm{k}WnNo"]) for k in range(1, 7)), int(it["bnsWnNo"]),
        ])
    return rows


def fetch_after(last):
    """last 다음 회차부터 이어지는 결과."""
    found, cursor = {}, last
    for _ in range(MAX_PAGES):
        page = get_page(cursor)
        found.update({r[0]: r for r in page if r[0] > last})
        newest = max((r[0] for r in page), default=cursor)
        if newest <= cursor or len(page) < PAGE_SIZE:
            break
        cursor = newest
    return [found[no] for no in sorted(found)]


def main():
    rows = load()
    last = len(rows)
    now = datetime.now(KST)
    expected = expected_latest(now)
    if last >= expected:
        print(f"이미 최신 ({last}회)")
        return 0

    added = fetch_after(last)
    for no, row in enumerate(added, start=last + 1):
        check(row, no)
        if no > expected:
            raise ValueError(f"아직 추첨하지 않은 {no}회가 들어 있음")

    if added:
        text = "\n".join([HEADER, *(",".join(map(str, r)) for r in rows + added)]) + "\n"
        CSV_PATH.write_text(text, encoding="utf-8", newline="\n")
        print(f"추가: {last + 1}~{last + len(added)}회")
        last += len(added)

    if last < expected:
        late = now - FIRST_DRAW - timedelta(days=7 * (expected - 1)) >= GRACE or last < expected - 1
        print(f"{expected}회 결과가 아직 없음 (마지막 {last}회)", file=sys.stderr if late else sys.stdout)
        return 1 if late else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
