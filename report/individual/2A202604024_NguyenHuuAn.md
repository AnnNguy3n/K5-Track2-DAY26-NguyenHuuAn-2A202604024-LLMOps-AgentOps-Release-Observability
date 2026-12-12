# Báo cáo cá nhân Day26 Release gate (NguyenHuuAn-2A202604024)

## 1. Thông tin

- Họ tên: Nguyen Huu An
- MSSV (trùng `student.yaml`): `2A202604024`
- Email:
- Link repository: [Bài lab Day26 trên GitHub](https://github.com/AnnNguy3n/K5-Track2-DAY26-NguyenHuuAn-2A202604024-LLMOps-AgentOps-Release-Observability)
- Dataset version: `ds-4a8a33571c` (bộ `main`, 20 ticket trong [report v1](../../submission/reports/eval-v1-417e8368.json))
- Hệ điều hành / Python: macOS 15.8.3, Python 3.12.16 trong `.venv`

### CP0. Kiểm tra ban đầu

Với MSSV `2A202604024`, hai lần gọi `select_for_student` đều trả về cùng 20 ticket, trong đó có 9 ticket cần tra cứu đơn hàng. MSSV cũng quyết định lỗi mà `make-fault` sẽ tạo ở CP5. Vì vậy, khi chạy lại bài, em cần giữ nguyên MSSV để đối chiếu đúng bộ ticket và tình huống lỗi.

Trong [mock_llm.py](../../src/lab/mock_llm.py), hàm `_u` dùng mã ticket và tên phép thử để tạo hạt giống cố định. Khi giữ nguyên bundle và bộ ticket, em có thể chạy lại để kiểm tra các metric dù mỗi lần chạy có `run_id` riêng.

Lệnh `python src/run.py status` trả về `Chưa có production`. Lần chạy `pytest -q` ban đầu có 9 test thất bại. Cả ba hàm `compute_digest`, `decide` và `decide_and_record` đều chưa được cài đặt nên mỗi hàm làm 3 test báo `NotImplementedError`.

### CP0. Kiểm tra kết nối

Lúc 21:03 ngày 12/12/2026 (GMT+7), em kiểm tra kết nối bằng các khóa trong `.env`. Hàm `auth_check()` của Langfuse trả về `True`. Khi em gọi `models.get` cho `gemini-3.5-flash`, Gemini trả về thông tin mô hình và liệt kê `generateContent` trong các thao tác được hỗ trợ. Ở bước này em chưa gửi yêu cầu sinh nội dung hay ghi trace.

## 2. CP1. Trace agent ADK

### Example 1. Kiểm tra lời chào

Trong [ảnh trace `c5add8690ca2346bf01e0061c5dd993b`](../../submission/evidence/cp1-trace-example1.png), em thấy `say_hello` nằm giữa hai lần gọi `call_llm`. Tool trả về lời chào “Hello Langfuse” và câu trả lời cuối của `hello_agent` khớp với lời chào đó.

### Example 2. Vì sao em dùng `run_async()`

Ở [ảnh trace `aca0b1bcda914aa136b145a298692ffc`](../../submission/evidence/cp1-trace-named.png), em thấy tên trace `hello-agent-request`, hai tag `google-adk`, `cookbook` và metadata `example = named-trace`. Khi đối chiếu qua API Langfuse, em thấy cả 5 span đều nhận được các thuộc tính này, kể cả span `say_hello`.

Em đặt vòng lặp `async for` trong khối `propagate_attributes` để khi `run_async()` tạo các span, ngữ cảnh OpenTelemetry chứa những thuộc tính trên vẫn còn hiệu lực. Khi dùng `run()`, ADK chạy tác vụ trong một luồng khác. Nếu luồng mới không nhận ngữ cảnh từ luồng gọi thì các span có thể mất tên trace, tag và metadata. Trong bản `google-adk 2.16.1` em dùng, `Runner.run()` đã gọi `contextvars.copy_context()` để chuyển ngữ cảnh. Vì vậy, em dùng `run_async()` theo yêu cầu của bài để giữ ngữ cảnh trực tiếp, không phụ thuộc vào cách từng phiên bản ADK chuyển ngữ cảnh giữa các luồng.

### Example 3. Truyền kết quả từ researcher sang writer

Trong trace `research-pipeline` có ID `fd94e70c3aa1b8e40c5ab2d52de4e043`, em thấy hai agent chạy lần lượt. Lượt gọi mô hình của [researcher](../../submission/evidence/cp1-trace-researcher.png) dùng 407 token và lượt gọi của [writer](../../submission/evidence/cp1-trace-pipeline.png) dùng 961 token theo tổng số token Langfuse ghi nhận.

Em đặt `output_key="research_facts"` để lưu hai ý của `researcher` vào session. Trong phần System của `writer`, chỗ `{research_facts}` đã được thay bằng hai ý đó. Câu tóm tắt giữ lại cả chức năng theo dõi ứng dụng LLM lẫn việc quản lý prompt, đánh giá đầu ra và theo dõi chi phí, độ trễ.

### Example 4. Gắn điểm phản hồi

Chương trình in `Scored trace_id: af80b2695c500b37b3ba11d5dc47c4a9`. Em đối chiếu ID này với [tab Scores của adk-request](../../submission/evidence/cp1-trace-score.png) và trường `subject.id` trong kết quả API. Cả ba đều trùng nhau. Điểm `user-feedback` có kiểu `NUMERIC`, giá trị `1` và nhận xét “The answer was helpful.” Em dùng cùng một ID khi mở span `adk-request` và khi gọi `create_score` sau khi agent trả lời.

## 3. CP2. Release unit và baseline

### Digest và version của v1

Sau khi chạy `python src/run.py init`, em kiểm tra [registry](../../release/registry.json) và thấy nhãn `production` trỏ tới v1 với digest `sha256:417e8368e80dc27a`.

Em đưa `model`, `params`, `prompt` và `tools` vào digest vì các trường này quyết định mô hình được gọi, cách sinh câu trả lời, hướng dẫn phân loại và cách tra cứu đơn hàng. Em bỏ qua `name`, `description` và `commit_message` vì đổi tên hoặc sửa lời mô tả không làm thay đổi cách xử lý ticket.

Trong [compute_digest](../../src/lab/bundle.py), em chỉ lấy những trường có mặt, sắp xếp các khóa JSON ở cả cấp ngoài và cấp lồng nhau, rồi lấy 16 ký tự hex đầu của SHA-256. Nhờ vậy, đổi thứ tự viết các khóa trong YAML vẫn cho cùng digest.

Em thử đổi `temperature` từ `0.2` lên `0.3` trong một bản sao tạm có cùng registry. Khi em chạy lại `eval --label production`, [CLI dừng với mã 1](../../submission/evidence/cp2-digest-mismatch.txt) vì digest mới là `sha256:f749318531a3be89`. Nếu cho phép ghi đè v1, lúc rollback em có thể lấy nhầm cấu hình đã sửa dù vẫn chọn đúng số phiên bản. Vì vậy, em cần đăng ký cấu hình mới thành phiên bản riêng và chỉ dời nhãn `production` khi phát hành.

### Kết quả baseline

Em chạy `python src/run.py eval --label production` trên bộ `ds-4a8a33571c`. [Report của lần chạy `eval-main-2ad969d1`](../../submission/reports/eval-v1-417e8368.json) có đủ 20 ticket đã chấm. Khi [lọc theo version `v1-417e8368` trên Langfuse](../../submission/evidence/cp2-langfuse-filter-v1.png), em thấy 20 trace tương ứng.

| Chỉ số | Kết quả v1 |
|---|---:|
| Score trung bình của ba trường | 78,33% (47/60) |
| `category` | 90% (18/20) |
| `priority` | 75% (15/20) |
| `escalate` | 70% (14/20) |
| JSON hợp lệ | 100% (20/20) |
| Lỗi khi tra cứu đơn hàng | 0% (0/9) |
| Độ trễ p95 mô phỏng | 1.070,8 ms |
| Chi phí trung bình mỗi ticket | 0,000064 USD |

### Hai trường hợp sai ở `escalate`

Khi so đầu ra với [nhãn chuẩn](../../data/tickets.jsonl), em thấy `escalate` có độ chính xác thấp nhất. Trong 6 ticket sai, v1 bỏ sót 2 trường hợp cần chuyển cấp và chuyển cấp thừa 4 trường hợp. Em chọn hai đơn giao trễ vì ở cả hai đơn, v1 đều xác định đúng loại sự cố và mức ưu tiên.

| Ticket và ảnh trace | Đầu ra của v1 | Đối chiếu với nhãn chuẩn |
|---|---|---|
| T046 · [`6ad62b86a21dce352fcca6e0f8168f21`](../../submission/evidence/cp2-trace-T046.png) | `giao_tre`, `P1`, `escalate=false` | Khách doanh nghiệp VIP báo đơn trễ 7 ngày. Nhãn chuẩn là `true`, nên v1 bỏ sót yêu cầu chuyển cấp. |
| T056 · [`2c1d82c65105094303743a71fdaecaee`](../../submission/evidence/cp2-trace-T056.png) | `giao_tre`, `P2`, `escalate=true` | Đơn trễ 3 ngày. Nhãn chuẩn là `false`, nên v1 chuyển cấp thừa. |

[Prompt v1](../../release/bundles/v1.yaml) chỉ nêu hai giá trị `true` và `false` của `escalate`. Em sẽ thử bổ sung điều kiện chuyển cấp ở v2 và kiểm tra lại cả hai chiều sai trên cùng bộ ticket.

## 4. CP3. Eval gate

Em dùng [report v1 của CP2](../../submission/reports/eval-v1-417e8368.json) làm baseline cho cả hai lần thử. Trong [hàm decide](../../src/lab/gate.py), em kiểm tra số mẫu, tỉ lệ đã chấm và các metric cần thiết của cả hai bên trước khi so chất lượng. Độ trễ p95 và chi phí mỗi ticket của baseline phải lớn hơn 0 vì đây là hai mẫu số khi tính tỉ lệ.

### Lần 1. Chỉ chấm 10 ticket của v1

```bash
python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-417e8368-limit10.json
python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-417e8368-limit10.json
```

Em dùng `--out` để giữ nguyên report 20 ticket ở CP2. [Report 10 ticket](../../submission/reports/eval-v1-417e8368-limit10.json) có score 80%, cao hơn mức 78,33% của baseline. Dù cả 10 ticket đều được chấm, [policy gate-v1](../../release/policy.yaml) yêu cầu ít nhất 15 mẫu. [Gate trả về INCONCLUSIVE](../../submission/evidence/cp3-gate-inconclusive.txt) với mã thoát `2`.

Hai lần đánh giá dùng cùng một bundle. Chỉ cần lấy ít ticket hơn, score đã thay đổi. Nếu cho PASS dựa vào mức 80% thì em có thể nhầm ảnh hưởng của việc chọn mẫu với sự cải thiện của mô hình. Ở đây em cần chạy đủ mẫu trước khi kết luận.

### Lần 2. Tăng temperature từ 0,2 lên 0,8

Em sao chép v1 thành [v1-temp.yaml](../../scratch/v1-temp.yaml) và chỉ thay đổi `params.temperature`. Digest của bản thử là `sha256:a33ffb63ffb9a93f`.

```bash
python src/run.py eval --bundle scratch/v1-temp.yaml --out submission/reports/eval-v1-temp-a33ffb63.json
python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp-a33ffb63.json
```

[Bản thử](../../submission/reports/eval-v1-temp-a33ffb63.json) và v1 đều được chấm đủ 20 ticket trên bộ `ds-4a8a33571c`. [Gate trả về FAIL](../../submission/evidence/cp3-gate-scratch.txt) với mã thoát `1`. Lần này em có đủ dữ liệu để xác định chính xác điều kiện bị vi phạm.

| Kiểm tra | Giá trị | Ngưỡng | Kết quả |
|---|---:|---:|---|
| `json_valid_rate` | 100% | ≥ 95% | Đạt |
| `tool_error_rate` | 0% | ≤ 5% | Đạt |
| `score_drop` | 5 điểm phần trăm | ≤ 2 điểm phần trăm | Không đạt |
| `p95_latency_ratio` | 1,0026 | ≤ 1,3 | Đạt |
| `cost_ratio` | 1,0000 | ≤ 2,0 | Đạt |

Khi đối chiếu từng ticket, em thấy bản thử sai thêm `priority` ở T017, `escalate` ở T042 và `category` ở T056. Số trường đúng giảm từ 47/60 xuống 44/60, nên score giảm từ 78,33% xuống 73,33%. Cả hai ngưỡng tuyệt đối về JSON và lỗi tool đều đạt. Nhờ so `score_drop` với chính bản đang chạy, em phát hiện được ba lỗi phân loại mới này.

## 5. CP4. Candidate và phát hành

### Từ bản thử A đến candidate v2

Ở CP2, v1 xếp đúng T046 vào P1 và T056 vào P2 nhưng lại bỏ sót T046 và chuyển cấp thừa T056. Khi xem [nhãn chuẩn của 60 ticket](../../data/tickets.jsonl), em thấy cả 18 ticket P1 đều cần chuyển cấp, còn 42 ticket P2 và P3 đều có `escalate=false`.

Để đo riêng tác động của điều kiện chuyển cấp, em giữ [phương án A](../../scratch/v2-escalate.yaml) trong `scratch/`. So với v1, prompt của A chỉ thêm một câu.

> Đặt escalate là true khi priority là P1, còn lại đặt false.

Ở bản A, `priority` vẫn sai 5 ticket. Em chọn [phương án D làm v2](../../release/bundles/v2.yaml), giữ câu trên và thêm quy tắc cho P1, P2, P3 cùng một ví dụ đơn giao trễ 3 ngày. Cả ba bản đều dùng `logix-mini`, cùng tham số và tool `lookup_order`.

### Kiểm tra trước khi phát hành

Em chạy `eval` cho A và D trên cùng 20 ticket của bộ `ds-4a8a33571c`, rồi so từng report với baseline ở CP2. Cả hai đều PASS. Khi chạy `python src/run.py ci --candidate release/bundles/v2.yaml` trên máy, em cũng thấy v2 (`sha256:4ea9d76f7d0b4d18`) đạt cả 5 điều kiện của `gate-v1`.

| Chỉ số | [v1](../../submission/reports/eval-v1-417e8368.json) | [Bản thử A](../../submission/reports/eval-v2-escalate-c9ec3a1b.json) | [v2 (D)](../../submission/reports/eval-v2-4ea9d76f-candidate.json) |
|---|---:|---:|---:|
| Score | 78,33% (47/60) | 85% (51/60) | 91,67% (55/60) |
| `category` | 18/20 | 18/20 | 18/20 |
| `priority` | 15/20 | 15/20 | 19/20 |
| `escalate` | 14/20 | 18/20 | 18/20 |
| JSON hợp lệ | 100% | 100% | 100% |
| Lỗi tra cứu | 0/9 | 0/9 | 0/9 |
| Độ trễ p95 mô phỏng | 1.070,8 ms | 1.078,8 ms | 1.103,6 ms |
| Chi phí mỗi ticket | 0,000064 USD | 0,000067 USD | 0,000076 USD |

Từ v1 sang A, chỉ có 4 giá trị `escalate` thay đổi. A chuyển cấp đúng T019 và T046, đồng thời bỏ hai lần chuyển cấp thừa ở T004 và T056. Từ A sang D, em thấy `priority` đúng thêm ở T048, T050, T052 và T055. Vì em thêm cả quy tắc ưu tiên và ví dụ trong cùng một lần, riêng phép so sánh A với D chưa tách được tác động của từng phần.

V2 vẫn sai `category` ở T015 và T047, chuyển cấp thừa T008 và T024. Ở T019, v2 trả về `priority=P2` và `escalate=true` dù nhãn chuẩn là P1 và `true`. [Mock LLM](../../src/lab/mock_llm.py) mô phỏng hai trường này riêng nên kết quả có thể mâu thuẫn với điều kiện trong prompt.

So với v1, v2 phân loại đúng thêm 8 trường trên 60 trường được chấm. Đổi lại, p95 tăng 32,8 ms (3,06%) và chi phí mỗi ticket tăng 0,000012 USD (18,75%). Cả hai mức tăng đều nằm trong giới hạn tương ứng là 30% và 100% của [policy](../../release/policy.yaml).

### Phát hành

Sau khi em mở lại [PR #1](https://github.com/AnnNguy3n/K5-Track2-DAY26-NguyenHuuAn-2A202604024-LLMOps-AgentOps-Release-Observability/pull/1), [workflow `eval-gate`](https://github.com/AnnNguy3n/K5-Track2-DAY26-NguyenHuuAn-2A202604024-LLMOps-AgentOps-Release-Observability/actions/runs/48988606051) chạy trên commit `e2ca6f4`. [Ảnh PR](../../submission/evidence/cp4-pr-green.png) cho thấy check `eval-gate / gate` đã đạt sau 9 giây.

Em chạy hai lệnh sau với cùng file `v2.yaml`.

```bash
python src/run.py release --candidate release/bundles/v2.yaml --judge-timeout 0.3
python src/run.py release --candidate release/bundles/v2.yaml
```

| Giờ ngày 12/12/2026 (GMT+7) | Release ID | Kết quả | Report |
|---|---|---|---|
| 22:00:44 | `rel-b2da15754b` | `INCONCLUSIVE`, `paused` | [Baseline](../../submission/reports/rel-b2da15754b-baseline.json), [candidate](../../submission/reports/rel-b2da15754b-candidate.json), [gate](../../submission/reports/rel-b2da15754b-gate.json) |
| 22:01:08 | `rel-2242c217e3` | `PASS`, `promoted` | [Baseline](../../submission/reports/rel-2242c217e3-baseline.json), [candidate](../../submission/reports/rel-2242c217e3-candidate.json), [gate](../../submission/reports/rel-2242c217e3-gate.json) |

Lần đầu, cả hai bản đều có 20 ticket nhưng mỗi bản mới chấm được 14 ticket. Dù candidate đạt 92,86% trên phần đã chấm, độ phủ 70% vẫn thấp hơn mức 90% mà policy yêu cầu. [Registry](../../release/registry.json) đã có v2 nhưng `production` vẫn trỏ đến v1.

Lần sau, cả hai bản đều được chấm đủ 20 ticket. V2 đạt 91,67% và qua cả 5 kiểm tra. Trong [audit log](../../release/audit_log.jsonl), hai dòng đều có `candidate_version=2` và cùng digest. Chỉ ở lần thứ hai, `production_version_after` mới đổi từ 1 sang 2.

### So sánh T046 trên Langfuse

Trong lần phát hành, trace của candidate mang version `cand-4ea9d76f`. Sau khi dời nhãn, em chạy `python src/run.py eval --label production --out submission/reports/eval-v2-4ea9d76f-production.json` để kiểm tra [bản đang chạy](../../submission/reports/eval-v2-4ea9d76f-production.json). Em so T046 của lần này với T046 trong baseline của `rel-2242c217e3`.

| Version và ảnh metadata | Trace ID và ảnh đầu ra | `escalate` | `field_accuracy` |
|---|---|---|---:|
| [`v1-417e8368`](../../submission/evidence/cp4-trace-T046-v1-metadata.png) | [`2eb6a0cb0712b145bdf7343c016dfe21`](../../submission/evidence/cp4-trace-T046-v1.png) | `false` | 0,67 |
| [`v2-4ea9d76f`](../../submission/evidence/cp4-trace-T046-v2-metadata.png) | [`5e0f1ea31fc630e0a88018223338490d`](../../submission/evidence/cp4-trace-T046-v2.png) | `true` | 1,00 |

Cả hai bản đều gọi `lookup_order` và phân loại đơn trễ 7 ngày của khách VIP là `giao_tre`, `P1`. V2 chuyển cấp đúng ticket mà v1 bỏ sót ở CP2, nên cả ba trường đều khớp nhãn chuẩn.

## 6. CP5. Báo cáo sự cố hotfix

### Diễn biến

| Thời điểm (GMT+7) | Sự kiện | Mã hoặc bằng chứng |
|---|---|---|
| 12/12/2026 22:25:48 | Em chạy `python src/run.py make-fault` từ production v2 để tạo bản hotfix. | Chưa phát hành |
| 12/12/2026 22:33:33 | [GitHub Actions](https://github.com/AnnNguy3n/K5-Track2-DAY26-NguyenHuuAn-2A202604024-LLMOps-AgentOps-Release-Observability/actions/runs/48992115066/job/150688832211) chạy qua bước test nhưng dừng ở bước eval gate. Em giữ nguyên [PR #2](https://github.com/AnnNguy3n/K5-Track2-DAY26-NguyenHuuAn-2A202604024-LLMOps-AgentOps-Release-Observability/pull/2), không merge. | [Ảnh check đỏ](../../submission/evidence/cp5-pr-red.png) |
| 12/12/2026 22:36:20 | Gate trả về `FAIL`. Hệ thống ghi `blocked` và giữ nhãn production ở v2. | [`rel-8fcc55a7ef`](../../release/audit_log.jsonl) |
| 12/12/2026 22:42:58 | Gate vẫn trả về `FAIL`. Em dùng override cho `INC-2605`, hệ thống ghi `override-promoted` và chuyển production sang v3. | [`rel-ba25f824db`](../../submission/reports/rel-ba25f824db-gate.json) |
| 12/12/2026 22:43:01 | Lượt eval production ghi nhận p95 và chi phí mỗi ticket đều vượt ngưỡng. | [`eval-main-2f2505ad`](../../submission/reports/eval-v3-hotfix-977f9977-production.json) |
| 12/12/2026 22:43:14 | Em đưa production về v2. Audit ghi `rolled-back` cho cùng ticket. | [`rel-4d3a292c04`](../../submission/evidence/cp5-rollback.txt) |

### Thay đổi trong hotfix

Em chạy `python src/run.py diff --a release/bundles/v2.yaml --b release/bundles/v3-hotfix.yaml`. Trong bốn trường dùng để tính digest, chỉ có `model` đổi từ `logix-mini` sang `logix-pro`. Prompt, tham số và tool đều giữ nguyên. Digest của hotfix là `sha256:977f99771a7e258d`.

Khi chạy `python src/run.py ci --candidate release/bundles/v3-hotfix.yaml` trên máy, em thấy score tăng từ 91,67% lên 98,33%. Tuy vậy, gate trả về `FAIL` với mã thoát `1` vì độ trễ p95 và chi phí mỗi ticket đều vượt giới hạn so với v2.

### Vì sao hotfix bị chặn

Để lưu [hotfix](../../release/bundles/v3-hotfix.yaml) trong bài nộp, em chạy lại `make-fault` trên nhánh `main` và dùng `cmp` kiểm tra file trùng từng byte với bản ở commit `093accb` của PR #2. Sau đó em chạy `python src/run.py release --candidate release/bundles/v3-hotfix.yaml`. Cả [baseline v2](../../submission/reports/rel-8fcc55a7ef-baseline.json) và [candidate v3](../../submission/reports/rel-8fcc55a7ef-candidate.json) đều được chấm đủ 20 ticket. [Report gate](../../submission/reports/rel-8fcc55a7ef-gate.json) ghi hai điều kiện không đạt.

| Chỉ số | v2 | Hotfix | Tỉ lệ hotfix/v2 | Giới hạn |
|---|---:|---:|---:|---:|
| Độ trễ p95 mô phỏng | 1.103,6 ms | 1.939,6 ms | 1,7575 | ≤ 1,3 |
| Chi phí mỗi ticket | 0,000076 USD | 0,001272 USD | 16,7368 | ≤ 2,0 |

Em [lọc theo version `cand-977f9977`](../../submission/evidence/cp5-langfuse-filter-hotfix.png) trên Langfuse, rồi chọn hai ticket có đầu ra và số token giống nhau giữa v2 và v3. Em lấy độ trễ từ trường `latency_ms_simulated` trong metadata vì gate dùng thời gian mô phỏng của model.

| Ticket và ảnh metadata | Trace ID và ảnh đầu ra của hotfix | Độ trễ v2 → v3 (ms) | Chi phí v2 → v3 (USD) |
|---|---|---:|---:|
| [T056, có gọi `lookup_order`](../../submission/evidence/cp5-trace-T056-metadata.png) | [`56b5c101290c04483f3164a66db97c77`](../../submission/evidence/cp5-trace-T056.png) | 1.103,6 → 1.939,6 | 0,00007635 → 0,0012725 |
| [T004, không gọi tool](../../submission/evidence/cp5-trace-T004-metadata.png) | [`958c00817d309f62efea2fdb3c886ba0`](../../submission/evidence/cp5-trace-T004.png) | 935,8 → 1.775,4 | 0,0000774 → 0,00129 |

T056 nằm ở vị trí thứ 19 khi em xếp 20 ticket theo độ trễ tăng dần, đúng vị trí p95 ở cả hai bản. Với cùng 265 token đầu vào và 61 token đầu ra, [cấu hình mô phỏng](../../src/lab/mock_llm.py) của `logix-pro` tăng thời gian cơ bản từ 350 lên 950 ms, cộng thêm 0,2 ms mỗi token vào và 3 ms mỗi token ra. Tổng phần tăng là `600 + 265 × 0,2 + 61 × 3 = 836 ms`, khớp với chênh lệch ở T056. T004 không gọi tool mà vẫn chậm thêm 839,6 ms. Chi phí cũng tăng vì giá mỗi triệu token vào và ra lần lượt đổi từ 0,15 và 0,60 USD lên 2,50 và 10 USD.

Nếu chỉ dùng ngưỡng tuyệt đối của [policy](../../release/policy.yaml), em sẽ để lọt hotfix này. Cả 20/20 đầu ra đều là JSON hợp lệ, vượt mức 95%, và cả 9 lượt gọi tool đều thành công, nên tỉ lệ lỗi 0% thấp hơn mức 5%. Score còn tăng 6,67 điểm phần trăm. Chính hai phép so sánh độ trễ và chi phí với v2 đã phát hiện tác động của việc đổi model.

### Tác động sau khi override

Trong tình huống Sales cần phát hành gấp, em dùng `--override emergency-promotion-v1` với ticket `INC-2605`. Em ghi rõ trong audit là tạm chấp nhận độ trễ và chi phí cao để kiểm tra v3 trên 20 ticket, rồi quay về v2 nếu vượt ngưỡng. Khi so lại [baseline](../../submission/reports/rel-ba25f824db-baseline.json) và [candidate](../../submission/reports/rel-ba25f824db-candidate.json), hai chỉ số vẫn vượt giới hạn như lần bị chặn.

Em chạy `python src/run.py eval --label production --out submission/reports/eval-v3-hotfix-977f9977-production.json` và đối chiếu đủ 20 trace trên Langfuse. Với T056, [trace `21eed5682a1ab5b25da1d061858a0e7b`](../../submission/evidence/cp5-production-T056-metadata.png) ghi version `v3-977f9977`, run `eval-main-2f2505ad` và độ trễ 1.939,6 ms. Như vậy, độ trễ cao ở lần thử candidate vẫn xuất hiện khi chạy qua nhãn production.

So với [production v2](../../submission/reports/eval-v2-4ea9d76f-production.json) trên cùng bộ ticket, p95 tăng 836 ms. Cộng trường `cost_usd` của từng ticket, em thấy tổng chi phí mô phỏng tăng từ 0,0015264 USD lên 0,02544 USD. Gate tính tỉ lệ 16,7368 từ chi phí trung bình mỗi ticket đã làm tròn trong hai report.

### Rollback

Em dùng lại mã sự cố và chỉ định v2 đã có trong registry.

```bash
.venv/bin/python src/run.py rollback --to-version 2 --reason 'p95 gấp 1,76 lần và chi phí mỗi ticket gấp 16,74 lần v2, vượt ngưỡng 1,3 và 2,0.' --ticket INC-2605
```

Em dùng `time.perf_counter()` để đo từ lúc gọi lệnh đến khi tiến trình kết thúc. [Log rollback](../../submission/evidence/cp5-rollback.txt) ghi **0,964460 giây** trên máy em, gồm cả lúc khởi động CLI và cập nhật nhãn trên Langfuse. Khoảng 16 giây giữa hai dòng audit còn gồm thời gian chạy eval và kiểm tra trace.

[Lịch sử nhãn](../../release/registry.json) ghi hai lần chuyển từ v2 sang v3 rồi về v2. Em kiểm tra lại bằng `python src/run.py status` và đọc nhãn production trên Langfuse. Cả hai đều trỏ tới v2, digest `sha256:4ea9d76f7d0b4d18`. Cách này nhanh vì bundle v2 vẫn còn nguyên trong registry. [Hàm rollback](../../src/lab/release.py) chỉ cần đổi nhãn và ghi audit, bỏ qua bước chạy lại eval, build và triển khai lại ứng dụng.

### Kiểm soát override và phòng ngừa

Hiện tại, code kiểm tra tên override có trong policy và yêu cầu lý do cùng mã ticket khác rỗng. Một người vẫn có thể tự điền cả hai. Em đề xuất yêu cầu người trực vận hành duyệt trên ticket, ghi rõ digest được phép lên, thời hạn và phiên bản sẽ quay về. Với sự cố này, em sẽ giới hạn ở một lượt thử 20 ticket và tự động đưa nhãn về v2 nếu p95 vượt 1,3 lần hoặc chi phí mỗi ticket vượt 2 lần v2.

Khi PR đổi `model`, em sẽ đưa giá token và kết quả so sánh p95, chi phí với production vào phần review cùng với score. Nếu chỉ nhìn mức tăng từ 91,67% lên 98,33%, người duyệt dễ bỏ qua chi phí của việc đổi sang `logix-pro`.

## 7. Bonus (bỏ trống nếu không làm)

- B1. Canary: test bạn tự viết kiểm tra điều gì; vì sao hash ổn định theo session_id vẫn chưa đủ:
- B2. Drift: PSI, mức cảnh báo, metric production trên dữ liệu cao điểm thay đổi thế nào, ngưỡng cảnh báo đề xuất:

## 8. Khó khăn và cách xử lý

Lúc 21:05:56 ngày 12/12/2026 (GMT+7), Gemini trả về `429 RESOURCE_EXHAUSTED` khi Example 4 bắt đầu gọi mô hình. [Log của span bị lỗi](../../submission/evidence/cp1-gemini-429.txt) ghi giới hạn 5 yêu cầu mỗi phút. Hai ví dụ đầu mỗi ví dụ gọi mô hình hai lần, còn pipeline gọi thêm hai lần. Khi chạy lại, em tạm dừng 65 giây trước Example 3 để giãn các lượt gọi. Lần này cả bốn ví dụ chạy hết và Langfuse nhận được điểm lúc 21:12:30. Khoảng nghỉ chỉ áp dụng cho lần chạy lại, nên khi chạy liên tục vẫn có thể gặp lỗi 429.

Em đặt `GEMINI_MODEL=gemini-3.5-flash` theo cấu hình của bài. Trong [ảnh lượt gọi của writer](../../submission/evidence/cp1-trace-pipeline.png), trường `model` ở phần Additional Input ghi `gemini-3.5-flash`, còn phiên bản trong phản hồi là `gemini-3.6-flash`.

## 9. Tự đánh giá

- Điểm tự chấm theo `RUBRIC.md` (C1–C6, bonus):
- Điều bạn học được nhiều nhất:

## 10. Tài liệu tham khảo

- Ở CP0, em dùng OpenAI Codex để rà soát repo, lập kế hoạch.
- Ở CP1, em dùng OpenAI Codex để gợi ý code và xử lý lỗi giới hạn lượt gọi.
- Ở CP2, em dùng OpenAI Codex để gợi ý viết hàm digest và test.
- Ở CP3, em dùng OpenAI Codex để gợi ý viết gate và test.
- Ở CP4, em dùng OpenAI Codex để gợi ý code và test cùng các phương án prompt.
- Ở CP5, em dùng OpenAI Codex để hỏi về sự cố.