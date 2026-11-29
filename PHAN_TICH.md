# Phân tích và thiết kế: tối ưu báo cáo cuối ngày

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `daily_report` (bản cũ, không sửa) | `orders`: list các dict `{"code": str, "buyer": str, "amount": int}` | dict 5 khóa `total`, `buyers`, `best_buyer`, `big_orders`, `largest`. Với 7 đơn mẫu: `{'total': 4100000, 'buyers': 4, 'best_buyer': 'binh', 'big_orders': ['DH02', 'DH06'], 'largest': 'DH06'}` | Bẫy 1, 2: đúng như đề mô tả (lấy người/đơn đứng trước). Bẫy 3: sai, list bị sắp lại theo tiền giảm dần. Bẫy 4: lỗi `IndexError` ở `orders[0]["code"]` (vòng đơn lớn không chạy lần nào nên chưa chia cho 0, nhưng list rỗng thì không có `orders[0]`). Bẫy 5: không xong trong 3 giây |
| `daily_report_fast` | giống trên, n từ 0 đến 200.000 đơn, k khách | dict giống hệt `daily_report` với mọi list không rỗng | Bẫy 1: `best_buyer = 'binh'` (binh và dung cùng 1.600.000, binh xuất hiện trước). Bẫy 2: `largest` là mã đơn đứng trước trong các đơn cùng giá trị cao nhất. Bẫy 3: `orders` giữ nguyên thứ tự `DH01..DH07`. Bẫy 4: `{'total': 0, 'buyers': 0, 'best_buyer': None, 'big_orders': [], 'largest': None}`. Bẫy 5: 200.000 đơn / 50.000 khách chạy khoảng 0,38 giây |
| `group_by_buyer` (hàm phụ) | `orders` như trên, khác rỗng | list các bộ `(buyer, spent, first)`, mỗi khách một bộ: tên khách, tổng tiền khách đó chi, vị trí đơn đầu tiên của khách trong `orders`. Thứ tự các bộ theo tên khách | Không sửa `orders`, vì chỉ sắp xếp list các chỉ số `0..n-1` |

## 2. Các phần của bản đang chạy

n là số đơn, k là số khách khác nhau (k ≤ n).

| Phần | Số bước theo n, k | Big-O | Cách viết lại | Big-O sau khi viết lại |
|---|---|---|---|---|
| Tổng tiền | 1 vòng qua n đơn: n bước | O(n) | Giữ nguyên, gộp chung vòng lặp với việc tìm đơn cao nhất | O(n) |
| Đếm khách | Với mỗi đơn, `not in buyers` quét list `buyers` dài tối đa k: khoảng n·k bước | O(n·k) | Không dùng list `buyers` nữa. Sắp xếp các chỉ số đơn theo tên khách, khi đó các đơn của cùng một khách nằm liền nhau, đếm số đoạn liền nhau là ra số khách | O(n log n) |
| Khách chi nhiều nhất | Với mỗi khách trong k khách, quét lại cả n đơn để cộng tiền: k·n bước | O(n·k) | Dùng luôn các đoạn ở trên: cộng tiền trong từng đoạn (tổng cộng n bước), rồi duyệt k đoạn để chọn người chi nhiều nhất | O(n log n) cho sắp xếp, phần còn lại O(n + k) |
| Đơn lớn | Với mỗi đơn lại gọi `sum(...)` qua cả n đơn để tính trung bình: n·n = n² bước | O(n²) | Trung bình không đổi trong vòng lặp nên tính một lần `total / n` trước, rồi duyệt n đơn | O(n) |
| Đơn cao nhất | `orders.sort(...)` cả list: khoảng n log n bước, lại còn sửa `orders` | O(n log n) | Không sắp xếp, chỉ duyệt một lượt giữ chỉ số đơn lớn nhất (so sánh `>`) | O(n) |

Phần làm báo cáo chạy cả đêm:

Chủ yếu là phần **đơn lớn**: dòng `average = sum(x["amount"] for x in orders) / len(orders)` nằm trong vòng `for o in orders`, nên trung bình bị tính lại n lần, mỗi lần n bước. Với 200.000 đơn là 4·10¹⁰ bước. Phần **khách chi nhiều nhất** đứng thứ hai (200.000 × 50.000 = 10¹⁰ bước), còn **đếm khách** cũng O(n·k) nhưng `in` trên list chạy bằng C nên nhanh hơn nhiều so với vòng `for` Python.

Mình đo riêng từng phần với n = 4.000 (k ≈ 1.000) để chắc chắn:

| Phần | Thời gian (giây) |
|---|---|
| Tổng tiền | 0,0001 |
| Đếm khách | 0,0144 |
| Khách chi nhiều nhất | 0,1394 |
| Đơn lớn | 0,4688 |
| Sắp xếp | 0,0007 |

Phần đơn lớn chiếm khoảng 75% thời gian, đúng như dự đoán.

## 3. Đo bản đang chạy bằng timeit

Dữ liệu sinh ngẫu nhiên giống tỉ lệ ngày sale: k ≈ n/4 khách (hàm `make_orders` trong `nghien_cuu.py`). Mỗi lần đo lấy `min(timeit.repeat(lambda: daily_report(data), number=1, repeat=3))`.

| n | Thời gian (giây) | Tỉ lệ so với lần trước |
|---|---|---|
| 1.000 (k = 246) | 0,0278 | |
| 2.000 (k = 491) | 0,1333 | ≈ 4,8 |
| 4.000 (k = 984) | 0,6471 | ≈ 4,9 |

n gấp đôi thì thời gian tăng gần 5 lần, tức xấp xỉ 2² = 4, khớp với O(n² + n·k) = O(n²) (vì k tỉ lệ với n). Tỉ lệ hơi lớn hơn 4 một chút, mình nghĩ do dữ liệu to hơn nên không còn nằm gọn trong cache CPU. Nếu cứ tăng 4 lần mỗi khi n gấp đôi thì từ 4.000 lên 200.000 (gấp 50 lần) sẽ mất khoảng 0,65 × 50² ≈ 1.600 giây, gần nửa tiếng, nếu theo tỉ lệ 4,9 thì còn lâu hơn nhiều. Vì vậy báo cáo "chạy cả đêm".

Bản mới với 200.000 đơn / 50.000 khách: khoảng **0,38 giây**.

Phiên bản Python và máy đo: Python 3.13.18, Linux x86_64, CPU Intel Xeon 2,10 GHz.

## 4. Giữ đúng bẫy 1 và bẫy 2

**Bẫy 1 (hai khách chi bằng nhau).** Bản cũ duyệt khách theo thứ tự xuất hiện lần đầu và chỉ đổi khi `spent > best_spent` (lớn hơn hẳn), nên khi bằng nhau thì người xuất hiện trước được giữ. Bản mới thì các nhóm khách lại xếp theo tên, không theo thứ tự xuất hiện, nên mình phải lưu thêm `first` là vị trí đơn đầu tiên của mỗi khách. Vì `sorted` ổn định (giữ thứ tự gốc của các phần tử có khóa bằng nhau) nên trong mỗi nhóm, chỉ số đầu tiên chính là đơn sớm nhất của khách đó. Khi chọn: lấy người có `spent` lớn hơn, nếu bằng thì lấy người có `first` nhỏ hơn. Ví dụ mẫu: binh có `first = 1`, dung có `first = 5`, cùng 1.600.000 nên chọn binh.

**Bẫy 2 (hai đơn cùng giá trị cao nhất).** Bản cũ dùng `orders.sort(key=..., reverse=True)`. Theo tài liệu Python, sort ổn định và `reverse=True` vẫn giữ thứ tự gốc của các phần tử bằng nhau, nên `orders[0]` là đơn có giá trị cao nhất đứng trước. Bản mới duyệt từ đầu đến cuối và chỉ đổi `largest_index` khi gặp đơn lớn hơn hẳn (`>`), nên đơn cao nhất đứng trước được giữ lại, cho cùng kết quả.

Ngoài ra trung bình: bản cũ tính `sum(...) / len(orders)`, bản mới tính `total / n`. `total` là tổng các số nguyên nên đúng bằng `sum(...)`, phép chia cho cùng một số float, nên điều kiện `amount > 2 * average` giống hệt nhau. `kiem_tra.py` mục "cùng kết quả với bản đang chạy" thử 400 bộ dữ liệu ngẫu nhiên (có nhiều giá trị trùng) đều khớp.

## 5. Độ phức tạp cả báo cáo

| | Thời gian | Bộ nhớ phụ |
|---|---|---|
| Bản đang chạy | O(n² + n·k), với k cỡ n thì là O(n²) | O(k) cho list `buyers` cộng O(n) cho list `big` (sort của Python cũng cần thêm tối đa O(n)) |
| Bản mới | O(n log n) (do sắp xếp chỉ số, các vòng còn lại đều O(n)) | O(n) cho list chỉ số đã sắp, O(k) cho list nhóm khách, O(n) cho `big` → O(n) |

## Nghiên cứu mở rộng

cProfile: các cột và cách đọc:

cProfile là bộ đo có sẵn trong Python, nó ghi lại mỗi lần một hàm được gọi và trả về, rồi in bảng thống kê theo từng hàm. Chạy `python -m cProfile -s cumtime nghien_cuu.py` thì bảng được sắp theo cột `cumtime` giảm dần. Các cột:

- `ncalls`: số lần hàm được gọi. Nếu có dạng `4/1` thì số đầu là tổng số lần gọi, số sau là số lần gọi "gốc" (không tính gọi đệ quy).
- `tottime`: thời gian chạy trong chính hàm đó, không tính thời gian của các hàm con nó gọi.
- `percall` (cột thứ nhất): `tottime / ncalls`.
- `cumtime`: thời gian tích lũy, tính cả các hàm con. Hàm nằm ngoài cùng như `<module>` luôn có `cumtime` gần bằng tổng thời gian.
- `percall` (cột thứ hai): `cumtime / số lần gọi gốc`.
- `filename:lineno(function)`: hàm nằm ở tệp nào, dòng nào.

Cách mình đọc: xem `cumtime` để biết nhánh nào tốn thời gian, sau đó xem `tottime` để biết thời gian thật sự nằm ở hàm nào. Hàm có `ncalls` rất lớn là dấu hiệu bị gọi lặp trong vòng lặp. Cần lưu ý là cProfile chỉ thấy lời gọi hàm, nó không tách được từng dòng `for` hay phép `in` bên trong một hàm, mấy cái đó bị tính chung vào `tottime` của hàm chứa nó. Ngoài ra cProfile làm chương trình chậm đi khá nhiều (bản 3.000 đơn chạy thường mất 0,33 giây, chạy với cProfile mất 2,05 giây), nên chỉ dùng để so phần nào nặng hơn phần nào, không dùng để lấy số đo chính xác.

5 dòng đầu của bảng cProfile (`python -m cProfile -s cumtime nghien_cuu.py`, 3.000 đơn):

```plaintext
         9062891 function calls (9062867 primitive calls) in 2.047 seconds

   Ordered by: cumulative time

   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
      4/1    0.000    0.000    2.047    2.047 {built-in method builtins.exec}
        1    0.000    0.000    2.047    2.047 nghien_cuu.py:1(<module>)
        1    0.106    0.106    2.032    2.032 bao_cao_ngay.py:4(daily_report)
     3000    1.083    0.000    1.924    0.001 {built-in method builtins.sum}
  9003000    0.841    0.000    0.841    0.000 bao_cao_ngay.py:26(<genexpr>)
```

Có khớp với phân tích ở mục 2 không:

Có khớp. Hai dòng đầu là `exec` và `<module>`, chỉ là lớp ngoài cùng, bỏ qua. Ba chỗ tốn thời gian nhất:

1. `bao_cao_ngay.py:4(daily_report)`: cumtime 2,032 giây, gần như toàn bộ thời gian chạy.
2. `builtins.sum`: bị gọi đúng 3.000 lần, tức mỗi đơn gọi một lần, chiếm 1,924 / 2,032 ≈ 95% thời gian của `daily_report`. Đây chính là dòng tính `average` trong vòng lặp đơn lớn.
3. `bao_cao_ngay.py:26(<genexpr>)`: biểu thức `x["amount"] for x in orders` ở dòng 26 bị gọi 9.003.000 lần ≈ 3.000 × 3.001, đúng n² như mình tính cho phần đơn lớn.

Phần khách chi nhiều nhất (O(n·k)) và đếm khách không hiện thành dòng riêng, vì chúng chỉ là vòng `for` và phép `in` nằm trong `daily_report`, cProfile gộp vào `tottime = 0,106` của `daily_report`. Muốn thấy riêng thì phải tách thành hàm, hoặc đo từng phần như bảng ở mục 2. Còn `sort` chỉ mất 0,001 giây, nên sắp xếp không phải nguyên nhân gây chậm, cái sai của nó là sửa list `orders`.

Tỉ lệ ở đây (phần đơn lớn ≈ 95%) cao hơn khi đo không có cProfile (≈ 75%), vì cProfile tính thêm chi phí cho mỗi lần gọi `<genexpr>`, mà phần này có tới 9 triệu lần gọi.

Nguồn đã đọc:

1. Python documentation, "The Python Profilers" (module `profile` và `cProfile`): https://docs.python.org/3/library/profile.html (ý nghĩa các cột `ncalls`, `tottime`, `cumtime`, `percall`, cách dùng `-s`).
2. Python documentation, "Sorting Techniques", mục Sort Stability: https://docs.python.org/3/howto/sorting.html (sort ổn định, `reverse=True` vẫn giữ thứ tự các phần tử bằng nhau).
3. Python documentation, module `timeit`: https://docs.python.org/3/library/timeit.html (dùng `repeat` và lấy giá trị nhỏ nhất).
4. Hỏi trợ lý AI (Claude) để hiểu cách đọc bảng cProfile và vì sao vòng `for` không hiện thành dòng riêng; mình đã chạy lại và tự kiểm tra trên máy.
