# Báo cáo cá nhân Day26. Release gate cho LogiX-VN

## 1. Thông tin

- Nguyen Huu An, MSSV `2A202604024`, [repo cá nhân](https://github.com/AnnNguy3n/K5-Track2-DAY26-NguyenHuuAn-2A202604024-LLMOps-AgentOps-Release-Observability)
- Email được giữ riêng theo [quy định của bài](../../RULES.md).
- macOS 15.8.3, Python 3.12.16 trong `.venv`. Các mốc giờ bên dưới thuộc ngày 12/12/2026 (GMT+7).

**CP0.** MSSV của em xác định bộ `main` phiên bản `ds-4a8a33571c` gồm 20 ticket, 9 trường hợp cần tra cứu, và lỗi hotfix ở CP5. [Mock LLM](../../src/lab/mock_llm.py) dùng mã ticket và tên phép thử để tạo kết quả cố định. Giữ nguyên MSSV, bundle và tham số đánh giá thì chạy lại vẫn khớp số liệu dù `run_id` thay đổi.

Ban đầu chưa có production và 9 test báo `NotImplementedError` ở ba hàm của CP2 đến CP4. Lúc 21:03, Langfuse trả về `auth_check() = True` và Gemini liệt kê `generateContent` cho `gemini-3.5-flash`.

## 2. CP1. Trace agent ADK

| Ví dụ và trace ID | Kết quả em kiểm tra trên Langfuse |
|---|---|
| [`c5add8690ca2346bf01e0061c5dd993b`](../../submission/evidence/cp1-trace-example1.png) | `hello_agent` gọi `say_hello` giữa hai span `call_llm` rồi trả lời đúng “Hello Langfuse”. |
| [`aca0b1bcda914aa136b145a298692ffc`](../../submission/evidence/cp1-trace-named.png) | Cả 5 span của `hello-agent-request`, kể cả tool, nhận tag `google-adk`, `cookbook` và metadata `example = named-trace`. |
| `fd94e70c3aa1b8e40c5ab2d52de4e043` | Trong `research-pipeline`, [researcher](../../submission/evidence/cp1-trace-researcher.png) dùng 407 token, lưu hai ý vào `research_facts` của session. [Writer](../../submission/evidence/cp1-trace-pipeline.png) dùng 961 token, nhận cả hai qua `{research_facts}` rồi tóm tắt trong một câu. |
| [`af80b2695c500b37b3ba11d5dc47c4a9`](../../submission/evidence/cp1-trace-score.png) | Em dùng chung ID cho `adk-request` và `create_score`. ID in ra khớp `subject.id` trên API. Điểm `user-feedback` là `1`, kiểu `NUMERIC`, nhận xét “The answer was helpful.” |

Ở ví dụ 2, em duyệt `run_async()` ngay trong `propagate_attributes` nên ngữ cảnh OpenTelemetry còn hiệu lực khi tạo span. `run()` chạy ở luồng khác, có thể mất thuộc tính nếu ngữ cảnh không được chuyển sang. ADK 2.16.1 em dùng đã gọi `contextvars.copy_context()` trong `run()`. Dùng `run_async()` giúp em tránh phụ thuộc vào bước sao chép này.

## 3. CP2. Release unit và baseline

[Registry](../../release/registry.json) ghi [v1](../../release/bundles/v1.yaml) với digest `sha256:417e8368e80dc27a`. Em đưa `model`, `params`, `prompt` và `tools` vào [compute_digest](../../src/lab/bundle.py) vì chúng quyết định cách xử lý ticket. `name`, `description` và `commit_message` chỉ mô tả bundle. Em sắp xếp khóa JSON ở mọi cấp rồi lấy 16 ký tự hex đầu của SHA-256.

Trong bản sao tạm, em đổi `temperature` từ 0,2 lên 0,3. Digest thành `sha256:f749318531a3be89` nên [`eval --label production` dừng với mã 1](../../submission/evidence/cp2-digest-mismatch.txt). Nếu ghi đè v1, rollback về đúng số phiên bản vẫn có thể lấy nhầm cấu hình. Vì thế em đăng ký bản mới rồi dời nhãn production.

[Lần chạy `eval-main-2ad969d1`](../../submission/reports/eval-v1-417e8368.json) có [20 trace `v1-417e8368`](../../submission/evidence/cp2-langfuse-filter-v1.png). V1 đạt 78,33%, đúng 18/20 `category`, 15/20 `priority` và 14/20 `escalate`. Bảng ở mục 5 ghi đủ các chỉ số. So với [nhãn chuẩn](../../data/tickets.jsonl), `escalate` yếu nhất với 2 lần bỏ sót và 4 lần chuyển cấp thừa.

| Ticket và trace ID | Đầu ra v1 | Lỗi |
|---|---|---|
| T046 [`6ad62b86a21dce352fcca6e0f8168f21`](../../submission/evidence/cp2-trace-T046.png) | `giao_tre`, `P1`, `false` | Khách VIP báo đơn trễ 7 ngày, cần chuyển cấp. |
| T056 [`2c1d82c65105094303743a71fdaecaee`](../../submission/evidence/cp2-trace-T056.png) | `giao_tre`, `P2`, `true` | Đơn trễ 3 ngày, không cần chuyển cấp. |

## 4. CP3. Eval gate

[Hàm decide](../../src/lab/gate.py) kiểm tra đủ metric, số mẫu và độ phủ chấm của cả hai bản. P95 và chi phí baseline phải dương để tính tỉ lệ. Em dùng v1 ở CP2 làm mốc và chỉ định `--out` để giữ nguyên report gốc.

```bash
python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-417e8368-limit10.json
python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-417e8368-limit10.json
python src/run.py eval --bundle scratch/v1-temp.yaml --out submission/reports/eval-v1-temp-a33ffb63.json
python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp-a33ffb63.json
```

- [`INCONCLUSIVE`, mã 2](../../submission/evidence/cp3-gate-inconclusive.txt). [10 ticket](../../submission/reports/eval-v1-417e8368-limit10.json) đạt 80% nhưng [gate-v1](../../release/policy.yaml) cần ít nhất 15 mẫu. Cùng v1 mà đổi số mẫu đã làm score thay đổi. Cho `PASS` lúc này dễ nhầm chênh lệch do chọn mẫu với cải thiện thật.
- [`FAIL`, mã 1](../../submission/evidence/cp3-gate-scratch.txt). [Bản thử](../../scratch/v1-temp.yaml) chỉ tăng `temperature` lên 0,8. [Cả 20 ticket](../../submission/reports/eval-v1-temp-a33ffb63.json) đã được chấm. JSON hợp lệ 100% ≥ 95%, lỗi tool 0% ≤ 5%, tỉ lệ p95 1,0026 ≤ 1,3 và tỉ lệ chi phí 1 ≤ 2. Riêng `score_drop` là 5 điểm phần trăm, vượt mức 2.

So với v1, bản thử sai thêm `priority` ở T017, `escalate` ở T042 và `category` ở T056. Score giảm từ 47/60 xuống 44/60 (73,33%). Cả hai bản đều đạt ngưỡng JSON và lỗi tool. Nhờ so score với production, em phát hiện ba lỗi mới này.

## 5. CP4. Candidate và phát hành

Trong 60 ticket gốc, cả 18 ticket P1 đều cần chuyển cấp, còn 42 ticket P2 và P3 đều không cần. [Bản thử A](../../scratch/v2-escalate.yaml) chỉ thêm câu “Đặt escalate là true khi priority là P1, còn lại đặt false.” Em chọn [phương án D làm v2](../../release/bundles/v2.yaml), bổ sung quy tắc P1, P2, P3 và ví dụ đơn trễ 3 ngày. Cả ba bản giữ `logix-mini`, tham số và `lookup_order`.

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

Cả A và D đều `PASS`. A sửa đúng `escalate` ở T019, T046, T004 và T056. D sửa thêm `priority` ở T048, T050, T052 và T055. Vì em thêm quy tắc và ví dụ cùng lúc nên chưa tách được tác động của từng phần. V2 vẫn sai `category` ở T015 và T047, chuyển cấp thừa T008 và T024. T019 có `priority=P2` nhưng `escalate=true` vì mô hình giả lập xử lý hai trường riêng.

So với v1, v2 trả lời đúng thêm 8 trường trên tổng số 60. P95 tăng 32,8 ms (3,06%), chi phí tăng 0,000012 USD/ticket (18,75%), dưới giới hạn tương ứng 30% và 100%.

### Hai lần phát hành cùng digest `sha256:4ea9d76f7d0b4d18`

[PR #1](https://github.com/AnnNguy3n/K5-Track2-DAY26-NguyenHuuAn-2A202604024-LLMOps-AgentOps-Release-Observability/pull/1) đã merge sau khi [`eval-gate`](https://github.com/AnnNguy3n/K5-Track2-DAY26-NguyenHuuAn-2A202604024-LLMOps-AgentOps-Release-Observability/actions/runs/48988606051) chạy trên `e2ca6f4` và [báo xanh](../../submission/evidence/cp4-pr-green.png). [Audit](../../release/audit_log.jsonl) ghi hai lần chạy `release --candidate release/bundles/v2.yaml`.

| Giờ | Release ID | Kết quả | Report |
|---|---|---|---|
| 22:00:44 | `rel-b2da15754b` | `--judge-timeout 0.3`, cả hai chỉ chấm 14/20 (70% < 90%). `INCONCLUSIVE`, `paused`, giữ v1. | [Baseline](../../submission/reports/rel-b2da15754b-baseline.json), [candidate](../../submission/reports/rel-b2da15754b-candidate.json), [gate](../../submission/reports/rel-b2da15754b-gate.json) |
| 22:01:08 | `rel-2242c217e3` | Bỏ timeout, cả hai chấm đủ 20/20. V2 đạt 5/5 điều kiện, `PASS`, `promoted`. | [Baseline](../../submission/reports/rel-2242c217e3-baseline.json), [candidate](../../submission/reports/rel-2242c217e3-candidate.json), [gate](../../submission/reports/rel-2242c217e3-gate.json) |

Em so T046 của baseline lần hai với [production v2](../../submission/reports/eval-v2-4ea9d76f-production.json). Cả hai gọi `lookup_order` và trả về `giao_tre`, `P1`. Sau khi phát hành, version chuyển từ `cand-4ea9d76f` sang `v2-4ea9d76f`. V2 đã chuyển cấp đúng.

| Version và ảnh metadata | Trace ID và ảnh đầu ra | `escalate` | `field_accuracy` |
|---|---|---|---:|
| [`v1-417e8368`](../../submission/evidence/cp4-trace-T046-v1-metadata.png) | [`2eb6a0cb0712b145bdf7343c016dfe21`](../../submission/evidence/cp4-trace-T046-v1.png) | `false` | 0,67 |
| [`v2-4ea9d76f`](../../submission/evidence/cp4-trace-T046-v2-metadata.png) | [`5e0f1ea31fc630e0a88018223338490d`](../../submission/evidence/cp4-trace-T046-v2.png) | `true` | 1,00 |

## 6. CP5. Báo cáo sự cố hotfix

### Diễn biến

| Giờ | Sự kiện | Mã hoặc bằng chứng |
|---|---|---|
| 22:25:48 | Em chạy `make-fault` từ v2. [Hotfix](../../release/bundles/v3-hotfix.yaml) tạo lại trên `main` trùng từng byte với bản ở `093accb`. | `sha256:977f99771a7e258d` |
| 22:33:33 | [GitHub Actions](https://github.com/AnnNguy3n/K5-Track2-DAY26-NguyenHuuAn-2A202604024-LLMOps-AgentOps-Release-Observability/actions/runs/48992115066/job/150688832211) qua bước test nhưng [`eval-gate` đỏ](../../submission/evidence/cp5-pr-red.png). Em để [PR #2](https://github.com/AnnNguy3n/K5-Track2-DAY26-NguyenHuuAn-2A202604024-LLMOps-AgentOps-Release-Observability/pull/2) mở, không merge. | `093accb` |
| 22:36:20 | `FAIL`, `blocked`, giữ v2. | [`rel-8fcc55a7ef`](../../submission/reports/rel-8fcc55a7ef-gate.json), [baseline](../../submission/reports/rel-8fcc55a7ef-baseline.json), [candidate](../../submission/reports/rel-8fcc55a7ef-candidate.json) |
| 22:42:58 | Gate vẫn `FAIL`. Override cho `INC-2605` ghi `override-promoted`, chuyển sang v3. | [`rel-ba25f824db`](../../submission/reports/rel-ba25f824db-gate.json), [baseline](../../submission/reports/rel-ba25f824db-baseline.json), [candidate](../../submission/reports/rel-ba25f824db-candidate.json) |
| 22:43:01 | `eval --label production` xác nhận p95 và chi phí vượt ngưỡng. | [`eval-main-2f2505ad`](../../submission/reports/eval-v3-hotfix-977f9977-production.json) |
| 22:43:14 | `rolled-back`, production về v2. | [`rel-4d3a292c04`](../../submission/evidence/cp5-rollback.txt) |

### Nguyên nhân và tác động

Em chạy `python src/run.py diff --a release/bundles/v2.yaml --b release/bundles/v3-hotfix.yaml`. Chỉ `model` đổi từ `logix-mini` sang `logix-pro`. Khi [lọc `cand-977f9977`](../../submission/evidence/cp5-langfuse-filter-hotfix.png), em chọn hai ticket có cùng đầu ra và số token giữa hai bản. Độ trễ dưới đây lấy từ `latency_ms_simulated`.

| Ticket và ảnh metadata | Trace ID và ảnh đầu ra của hotfix | Độ trễ v2 → v3 (ms) | Chi phí v2 → v3 (USD) |
|---|---|---:|---:|
| [T056, có gọi `lookup_order`](../../submission/evidence/cp5-trace-T056-metadata.png) | [`56b5c101290c04483f3164a66db97c77`](../../submission/evidence/cp5-trace-T056.png) | 1.103,6 → 1.939,6 | 0,00007635 → 0,0012725 |
| [T004, không gọi tool](../../submission/evidence/cp5-trace-T004-metadata.png) | [`958c00817d309f62efea2fdb3c886ba0`](../../submission/evidence/cp5-trace-T004.png) | 935,8 → 1.775,4 | 0,0000774 → 0,00129 |

T056 đứng thứ 19/20 theo độ trễ tăng dần ở cả hai bản, đúng vị trí p95. Với 265 token vào và 61 token ra, phần tăng theo [cấu hình model](../../src/lab/mock_llm.py) là `600 + 265 × 0,2 + 61 × 3 = 836 ms`. T004 không gọi tool vẫn tăng 839,6 ms. Giá mỗi triệu token vào và ra tăng từ 0,15 và 0,60 USD lên 2,50 và 10 USD.

| Chỉ số | v2 | Hotfix | Tỉ lệ hotfix/v2 | Giới hạn |
|---|---:|---:|---:|---:|
| Độ trễ p95 mô phỏng | 1.103,6 ms | 1.939,6 ms | 1,7575 | ≤ 1,3 |
| Chi phí mỗi ticket | 0,000076 USD | 0,001272 USD | 16,7368 | ≤ 2,0 |

Nếu chỉ xét ngưỡng tuyệt đối, hotfix sẽ lọt vì JSON hợp lệ 20/20 (≥ 95%) và lỗi tool 0/9 (≤ 5%). Score còn tăng từ 91,67% lên 98,33%. Hai tỉ lệ so với v2 mới cho thấy tác động của việc đổi model.

### Override và rollback

Theo tình huống Sales cần lên gấp, em dùng `emergency-promotion-v1` với `INC-2605`, tạm chấp nhận chi phí và độ trễ cao để thử 20 ticket rồi quay về v2 nếu vượt ngưỡng. Trong 20 trace production, [T056 `21eed5682a1ab5b25da1d061858a0e7b`](../../submission/evidence/cp5-production-T056-metadata.png) ghi `v3-977f9977` và 1.939,6 ms. Tổng `cost_usd` mô phỏng tăng từ 0,0015264 lên 0,02544 USD. Gate tính tỉ lệ từ chi phí trung bình đã làm tròn.

```bash
.venv/bin/python src/run.py rollback --to-version 2 --reason 'p95 gấp 1,76 lần và chi phí mỗi ticket gấp 16,74 lần v2, vượt ngưỡng 1,3 và 2,0.' --ticket INC-2605
```

Em đo bằng `time.perf_counter()` từ khi gọi CLI đến lúc lệnh kết thúc, mất **0,964460 giây** trên máy em. Khoảng 16 giây giữa hai dòng audit còn gồm eval và kiểm tra trace. [Hàm rollback](../../src/lab/release.py) dùng v2 đã đăng ký, lý do và ticket để dời nhãn, ghi audit. Vì không cần chạy lại eval, build hay triển khai lại code nên thao tác này nhanh. Em kiểm tra `status` và Langfuse, cả hai đều trỏ về v2.

Hiện code chỉ kiểm tra tên override theo policy, lý do và ticket khác rỗng. Em đề xuất hiển thị giá token và p95 ngay trên PR đổi model, yêu cầu người trực duyệt digest, thời hạn và bản dự phòng. Với `INC-2605`, em sẽ giới hạn thử nghiệm ở 20 ticket và tự động về v2 nếu p95 vượt 1,3 lần hoặc chi phí vượt 2 lần.

## 7. Bonus

## 8. Khó khăn và cách xử lý

Lúc 21:05:56, Example 4 gặp [`429 RESOURCE_EXHAUSTED`](../../submission/evidence/cp1-gemini-429.txt). Gemini giới hạn 5 yêu cầu/phút trong khi ba ví dụ đầu gọi tổng cộng 6 lần. Khi chạy lại, em nghỉ 65 giây trước Example 3. Cả bốn ví dụ chạy hết và Langfuse nhận điểm lúc 21:12:30. Chạy liên tục vẫn có thể gặp lỗi này. [Trace writer](../../submission/evidence/cp1-trace-pipeline.png) ghi yêu cầu `gemini-3.5-flash` và phản hồi `gemini-3.6-flash`.

## 9. Tự đánh giá

Em tự chấm theo [RUBRIC](../../RUBRIC.md) dựa trên 65 test đạt (10 digest, 36 gate, 19 release) và các minh chứng ở trên. Điểm C2 đến C4 còn phụ thuộc test ẩn.

| C1 | C2 | C3 | C4 | C5 | C6 | Tổng dự kiến | Bonus |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10/10 | 15/15 | 25/25 | 20/20 | 20/20 | 10/10 | 100/100 | 0/10 |

Ở C6, em tự chấm 10/10. Repo và báo cáo đúng tên, đủ các tệp theo [hướng dẫn nộp bài](../../SUBMISSION.md). Em đã kiểm tra các ảnh trace và ghi lại cách xử lý lỗi quota ở mục 8. Kết quả chạy lại 15 lượt đánh giá, tính lại 4 kết quả gate và đối chiếu 290 trace trên Langfuse đều khớp với 19 tệp JSON.

Điều em rút ra rõ nhất là cần xem cả số mẫu và chi phí trước khi phát hành. V2 đạt 92,86% trên 14 ticket nhưng độ phủ mới đạt 70%, chưa đủ để phát hành. V3 đạt 98,33% trên 20 ticket mà chi phí mỗi ticket lại gấp 16,74 lần v2.

## 10. Tài liệu tham khảo

Em dùng [CHECKPOINTS](../../CHECKPOINTS.md), [quy định nộp bài](../../SUBMISSION.md), policy và mã nguồn đã dẫn ở từng mục. Em dùng OpenAI Codex để rà soát repo, lập kế hoạch và xử lý lỗi quota ở CP0, CP1. Từ CP2 đến CP5, công cụ hỗ trợ em viết code và test, rồi review lại báo cáo.
