"""Đo độ mạnh của một bảng test bằng các bản lỗi cố ý, cho hàm tính giá sỉ trên KiotViet."""


def bulk_price(quantity, price):
    """Có sẵn. Bản đúng: tiền hàng giá sỉ (nghìn đồng); từ 10 món giảm 5%, từ 50 món giảm 10%, làm tròn xuống."""
    percent = 0
    if quantity >= 50:
        percent = 10
    elif quantity >= 10:
        percent = 5
    return quantity * price * (100 - percent) // 100


def make_variant(tier1, tier2, percent1, percent2, floor):
    """Có sẵn. Tạo một bản lỗi của bulk_price từ hai điều kiện mốc, hai mức giảm và số lượng tối thiểu."""
    def price_of(quantity, price):
        quantity = max(quantity, floor)
        percent = 0
        if tier2(quantity):
            percent = percent2
        elif tier1(quantity):
            percent = percent1
        return quantity * price * (100 - percent) // 100
    return price_of


MUTANTS = [
    make_variant(lambda q: q > 10, lambda q: q >= 50, 5, 10, 0),   # bản lỗi 1: nhầm >= thành > ở mốc 10
    make_variant(lambda q: q >= 10, lambda q: q > 50, 5, 10, 0),   # bản lỗi 2: nhầm >= thành > ở mốc 50
    make_variant(lambda q: q >= 10, lambda q: q >= 50, 10, 10, 0),  # bản lỗi 3: mốc 10 giảm nhầm 10%
    make_variant(lambda q: q >= 10, lambda q: q >= 50, 5, 5, 0),    # bản lỗi 4: mốc 50 chỉ giảm 5%
    make_variant(lambda q: q >= 10, lambda q: q >= 50, 5, 10, 1),   # bản lỗi 5: số lượng 0 bị tính thành 1
]
TABLE = [((5, 20), 100), ((10, 20), 190), ((9, 20), 180), ((50, 20), 900), ((49, 20), 931), ((0, 20), 0), ((100, 10), 900), ((1, 7), 7)]
WEAK = [((5, 20), 100), ((9, 20), 180), ((1, 7), 7), ((60, 10), 540)]


def killed_by(case, mutants):
    """List số thứ tự (từ 1) các bản lỗi mà dòng ((quantity, price), expected) bắt được; báo lỗi cũng là bị bắt."""
    args, expected = case
    killed = []
    for index, mutant in enumerate(mutants, 1):
        try:
            result = mutant(*args)
        except Exception:
            # Bản lỗi ném ngoại lệ (vd ZeroDivisionError) vẫn được tính là bị bắt
            killed.append(index)
        else:
            if result != expected:
                killed.append(index)
    return killed


def survivors(cases, mutants):
    """List số thứ tự các bản lỗi không bị dòng nào bắt."""
    covered = set()
    for case in cases:
        covered.update(killed_by(case, mutants))
    return [index for index in range(1, len(mutants) + 1) if index not in covered]


def score_line(cases, mutants):
    """Dòng điểm đột biến: số bản lỗi bị bắt trên tổng số, phần trăm làm tròn xuống, và các bản lọt."""
    total = len(mutants)
    missed = survivors(cases, mutants)
    killed_count = total - len(missed)
    percent = 100 if total == 0 else (killed_count * 100) // total
    missed_text = ", ".join(f"bản {index}" for index in missed) if missed else "không"
    return f"điểm đột biến {killed_count}/{total} ({percent}%), lọt: {missed_text}"


def useless_rows(cases, mutants):
    """List số thứ tự (từ 1) các dòng không bắt được bản lỗi nào."""
    return [
        row_number
        for row_number, case in enumerate(cases, 1)
        if not killed_by(case, mutants)
    ]


def minimize(cases, mutants):
    """Tham lam: chọn dần dòng bắt được nhiều bản lỗi CHƯA bị bắt nhất (hòa thì dòng đứng trước); trả list số thứ tự theo thứ tự chọn."""
    if not cases or not mutants:
        return []

    kills_per_row = [set(killed_by(case, mutants)) for case in cases]
    covered = set()
    selected = []
    used = set()

    while True:
        best_row = None
        best_gain = 0
        for index, row_kills in enumerate(kills_per_row):
            row_number = index + 1
            if row_number in used:
                continue
            gain = len(row_kills - covered)
            # Dùng > nghiêm ngặt để khi hòa thì giữ dòng đứng trước
            if gain > best_gain:
                best_gain = gain
                best_row = row_number

        # Không còn dòng nào bắt thêm được bản lỗi chưa bị bắt thì dừng
        if best_row is None:
            break

        selected.append(best_row)
        used.add(best_row)
        covered.update(kills_per_row[best_row - 1])

    return selected


if __name__ == "__main__":
    print("Bảng của đồng nghiệp:", score_line(WEAK, MUTANTS))
    print("Bảng tám dòng       :", score_line(TABLE, MUTANTS))
    for number, case in enumerate(TABLE, 1):
        print(f"  dòng {number} {case} bắt {killed_by(case, MUTANTS)}")
    print("Dòng không bắt được gì:", useless_rows(TABLE, MUTANTS))
    print("Bảng rút gọn gồm các dòng:", minimize(TABLE, MUTANTS))
