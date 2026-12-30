# Phân tích và thiết kế: đo độ mạnh của bảng test

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `killed_by` | `case`: `tuple` dạng `((quantity, price), expected)`; `mutants`: `list[callable]` | `list[int]`: số thứ tự (từ 1) các bản lỗi trả khác `expected` hoặc ném ngoại lệ | **Bẫy 1 (bản lỗi báo lỗi):** bắt `Exception`, coi bản đó bị bắt và không làm chương trình dừng. **Bẫy 4 (`mutants` rỗng):** trả `[]`. |
| `survivors` | `cases`: `list` các dòng test; `mutants`: `list[callable]` | `list[int]`: số thứ tự (từ 1) các bản lỗi không bị dòng nào trong `cases` bắt | **Bẫy 1:** thừa kế từ `killed_by`. **Bẫy 4 (`cases` rỗng):** trả `[1, 2, ..., len(mutants)]`; **`mutants` rỗng:** trả `[]`. |
| `score_line` | `cases`: `list` các dòng test; `mutants`: `list[callable]` | `str`: `"điểm đột biến <bị bắt>/<tổng> (<phần trăm>%), lọt: bản 1, bản 2"` hoặc `lọt: không`; phần trăm làm tròn xuống `//` | **Bẫy 4 (`mutants` rỗng):** trả `"điểm đột biến 0/0 (100%), lọt: không"`, không chia cho 0. **`cases` rỗng:** `0/<tổng> (0%)`, liệt kê toàn bộ bản lỗi. |
| `useless_rows` | `cases`: `list` các dòng test; `mutants`: `list[callable]` | `list[int]`: số thứ tự (từ 1) các dòng có `killed_by(case, mutants) == []` | **Bẫy 2:** xác định đúng các dòng không bắt được bản lỗi nào trong bộ `mutants` hiện tại. **Bẫy 4 (`cases` rỗng):** trả `[]`; **`mutants` rỗng:** trả toàn bộ `[1, ..., len(cases)]`. |
| `minimize` | `cases`: `list` các dòng test; `mutants`: `list[callable]` | `list[int]`: số thứ tự các dòng theo thứ tự chọn tham lam (lợi ích còn lại lớn nhất, hòa lấy dòng đứng trước) | **Bẫy 3:** chỉ đếm các bản lỗi *chưa bị bắt* (`row_kills - covered`). **Bẫy 4 (`cases` hoặc `mutants` rỗng):** trả `[]`. Nếu mọi dòng đều có lợi ích 0 thì trả `[]`. |

## 2. Năm bản lỗi

Hàm đúng `bulk_price(quantity, price)`: từ `50` món giảm `10%`, từ `10` món giảm `5%`, dưới `10` món giảm `0%`, tính `quantity * price * (100 - percent) // 100`.

| Bản lỗi | Chỗ sai | Một dòng bắt được (tính tay) | Vì sao bảng của đồng nghiệp để lọt |
|---|---|---|---|
| 1 | `q > 10` thay vì `q >= 10` ở mốc 10 | `((10, 20), 190)`: đúng là `10 * 20 * 95 // 100 = 190`; bản lỗi giảm 0% nên ra `200 != 190`. | `WEAK` chỉ có `q = 5, 9, 1, 60`, không có dòng đúng tại mốc `q = 10`. |
| 2 | `q > 50` thay vì `q >= 50` ở mốc 50 | `((50, 20), 900)`: đúng là `50 * 20 * 90 // 100 = 900`; bản lỗi chỉ giảm 5% nên ra `950 != 900`. | `WEAK` chỉ có `q = 60` (lớn hơn hẳn 50), không có dòng đúng tại mốc `q = 50`. |
| 3 | Mốc 10 giảm nhầm `10%` thay vì `5%` | `((10, 20), 190)`: đúng ra `190`; bản lỗi giảm 10% ra `180 != 190`. | `WEAK` không có giá trị nào trong khoảng `[10, 49]`. |
| 4 | Mốc 50 chỉ giảm `5%` thay vì `10%` | `((50, 20), 900)`: đúng ra `900`; bản lỗi giảm 5% ra `950 != 900`. | **Không lọt**: dòng 4 của `WEAK` là `((60, 10), 540)` bắt được (bản lỗi ra `570 != 540`). |
| 5 | `floor = 1` (số lượng `0` bị tính thành `1`) | `((0, 20), 0)`: đúng là `0`; bản lỗi tính với `q = 1` nên ra `20 != 0`. | `WEAK` không có dòng biên rỗng `q = 0`. |

## 3. Giải thuật minimize, lưu đồ và chạy tay

### Các bước giải thuật
1. Nếu `cases` rỗng hoặc `mutants` rỗng thì trả `[]`.
2. Tính sẵn tập `kills_per_row[i]` là tập số thứ tự các bản lỗi mà dòng `i + 1` bắt được.
3. Khởi tạo `covered = set()`, `selected = []`, `used = set()`.
4. Lặp:
   - Duyệt từng dòng chưa chọn (`row_number not in used`), tính **lợi ích còn lại** `gain = len(row_kills - covered)`.
   - Nếu `gain > best_gain` (dùng `>` nghiêm ngặt để khi hòa giữ dòng đứng trước), cập nhật `best_gain = gain`, `best_row = row_number`.
   - Nếu `best_row is None` (không còn dòng nào bắt thêm được bản lỗi nào), dừng vòng lặp.
   - Thêm `best_row` vào `selected`, đánh dấu vào `used`, hợp `kills_per_row[best_row - 1]` vào `covered`.
5. Trả về `selected`.

### Lưu đồ

```mermaid
flowchart TD
    A["Bắt đầu"] --> B{"cases rỗng hoặc mutants rỗng?"}
    B -- Có --> C["Trả []"]
    B -- Không --> D["Tính kills_per_row cho từng dòng<br/>covered = {}, selected = [], used = {}"]
    D --> E["Tìm dòng chưa dùng có<br/>gain = |kills - covered| lớn nhất<br/>(hòa thì lấy dòng đứng trước)"]
    E --> F{"best_row tồn tại?"}
    F -- Không --> G["Trả selected"]
    F -- Có --> H["Thêm best_row vào selected và used<br/>covered = covered U kills[best_row]"]
    H --> E
```

### Chạy tay trên bảng tám dòng (`TABLE`)

Tập bản lỗi bắt được của từng dòng:
- Dòng 1: `{}`
- Dòng 2: `{1, 3}`
- Dòng 3: `{}`
- Dòng 4: `{2, 4}`
- Dòng 5: `{3}`
- Dòng 6: `{5}`
- Dòng 7: `{4}`
- Dòng 8: `{}`

| Lượt | Lợi ích còn lại của từng dòng | Dòng được chọn | Bản lỗi đã bị bắt |
|---|---|---|---|
| 1 | d1: 0, **d2: 2**, d3: 0, d4: 2, d5: 1, d6: 1, d7: 1, d8: 0 | **2** (hòa với d4 đều là 2, lấy dòng đứng trước) | `{1, 3}` |
| 2 | d1: 0, (d2 đã chọn), d3: 0, **d4: 2**, d5: 0, d6: 1, d7: 1, d8: 0 | **4** | `{1, 2, 3, 4}` |
| 3 | d1: 0, (d2 đã chọn), d3: 0, (d4 đã chọn), d5: 0, **d6: 1**, d7: 0, d8: 0 | **6** | `{1, 2, 3, 4, 5}` |
| 4 | Mọi dòng còn lại đều có lợi ích 0 | Dừng | `{1, 2, 3, 4, 5}` |

Kết quả: `[2, 4, 6]`.

## 4. Bảng rút gọn có thay được bảng đầy đủ không

**Không nên thay thế hoàn toàn bảng tám dòng bằng bảng rút gọn ba dòng.**

- Điểm đột biến `5/5 (100%)` chỉ cho biết bảng test bắt được toàn bộ **năm bản lỗi đã biết** trong `MUTANTS`, không bảo đảm hàm đúng trên mọi đầu vào hay mọi lỗi có thể xảy ra.
- Bảng rút gọn `[2, 4, 6]` chỉ gồm `q = 10, 50, 0`, đã làm mất các nhóm biên quan trọng khác như **dưới mốc** (`q = 9, 49`), **một phần tử** (`q = 1`), và **lớn hơn hẳn mốc** (`q = 100`).
- **Ví dụ bản lỗi thứ sáu** (bảng rút gọn để lọt nhưng bảng tám dòng bắt được): lỗi gán nhầm `percent = 5` khi `quantity >= 9` thay vì `quantity >= 10`.
  - Bảng rút gọn (`q = 10, 50, 0`) vẫn trả đúng `190, 900, 0` nên **để lọt**.
  - Bảng tám dòng có **dòng 3** `((9, 20), 180)`: bản lỗi giảm 5% ra `171 != 180` nên **bắt được**.

## 5. Độ phức tạp

Gọi $r$ là số dòng trong `cases` và $m$ là số bản lỗi trong `mutants`.

- Bước tiền xử lý `kills_per_row`: gọi mỗi bản lỗi trên mỗi dòng một lần, tốn $O(r \cdot m)$.
- Vòng lặp tham lam `minimize`:
  - Số lượt chọn tối đa là $\min(r, m)$ (mỗi lượt phủ thêm ít nhất 1 bản lỗi chưa bị bắt và dùng 1 dòng chưa chọn).
  - Trong mỗi lượt, duyệt tối đa $r$ dòng; mỗi dòng tính hiệu hai tập hợp kích thước tối đa $m$, tốn $O(m)$.
  - Do đó tổng chi phí vòng lặp là $O(\min(r, m) \cdot r \cdot m)$, hay viết gọn theo trường hợp tổng quát là $O(r^2 \cdot m)$.
- Tổng độ phức tạp thời gian: **$O(r \cdot m \cdot \min(r, m))$** (tối đa **$O(r^2 \cdot m)$**).
- Độ phức tạp bộ nhớ: **$O(r \cdot m)$** để lưu `kills_per_row`.
