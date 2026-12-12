# Báo cáo cá nhân Day26 Release gate (NguyenHuuAn-2A202604024)

## 1. Thông tin

- Họ tên: Nguyen Huu An
- MSSV (trùng `student.yaml`): `2A202604024`
- Email:
- Link repository: [Bài lab Day26 trên GitHub](https://github.com/AnnNguy3n/K5-Track2-DAY26-NguyenHuuAn-2A202604024-LLMOps-AgentOps-Release-Observability)
- Dataset version: `ds-4a8a33571c` (bộ `main`, kiểm tra bằng `select_for_student` ở CP0)
- Hệ điều hành / Python: macOS 15.8.3, Python 3.12.16 trong `.venv`

### CP0. Kiểm tra ban đầu

Với MSSV `2A202604024`, hai lần gọi `select_for_student` đều trả về cùng 20 ticket, trong đó có 9 ticket cần tra cứu đơn hàng. MSSV cũng quyết định lỗi mà `make-fault` sẽ tạo ở CP5. Vì vậy, khi chạy lại bài, em cần giữ nguyên MSSV để đối chiếu đúng bộ ticket và tình huống lỗi.

Trong [mock_llm.py](../../src/lab/mock_llm.py), hàm `_u` dùng mã ticket và tên phép thử để tạo hạt giống cố định. Khi giữ nguyên bundle và bộ ticket, em có thể chạy lại để kiểm tra các metric dù mỗi lần chạy có `run_id` riêng.

Lệnh `python src/run.py status` trả về `Chưa có production`. Lần chạy `pytest -q` ban đầu có 9 test thất bại. Cả ba hàm `compute_digest`, `decide` và `decide_and_record` đều chưa được cài đặt nên mỗi hàm làm 3 test báo `NotImplementedError`.

### CP0. Kiểm tra kết nối

Lúc 21:03 ngày 12/12/2026 (GMT+7), em kiểm tra kết nối bằng các khóa trong `.env`. Hàm `auth_check()` của Langfuse trả về `True`. Khi em gọi `models.get` cho `gemini-3.5-flash`, Gemini trả về thông tin mô hình và liệt kê `generateContent` trong các thao tác được hỗ trợ. Ở bước này em chưa gửi yêu cầu sinh nội dung hay ghi trace.

## 2. CP1. Trace agent ADK

- Trace Example 1 (span tool), Example 2 (tên/tag/metadata), Example 3 (span từng agent), Example 4 (score), mỗi trace ghi trace id + ảnh hoặc link:
- Vì sao Example 2 phải dùng `run_async()`:

## 3. CP2. Release unit và baseline

- Digest của v1:
- Trường nào nằm trong digest, trường nào không, vì sao:
- Metric baseline v1 (score và từng field, json_valid, tool_error, p95, cost):
- Field yếu nhất và 2 trace minh họa (trace id + ticket id + output sai ở đâu):
- Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký, và vì sao như vậy là đúng:

## 4. CP3. Eval gate

- Lần INCONCLUSIVE: lệnh, kết quả, lý do:
- Lần thử với bundle `scratch/`: lệnh, kết quả, check nào hỏng/đạt:
- INCONCLUSIVE khác FAIL thế nào, vì sao không được coi là PASS:
- Vì sao `score_drop` so với baseline:

## 5. CP4. Candidate và phát hành

- Bạn sửa gì trong `v2.yaml`, nhắm vào điểm yếu nào ở CP2:
- Metric v1 → v2 (bảng):

| Metric | v1 | v2 |
|---|---|---|
| score | | |
| category / priority / escalate | | |
| p95 latency | | |
| cost / item | | |

- Đánh đổi cost/latency so với giới hạn trong policy:
- Release `paused` (judge-timeout) và `promoted`: release id, đường dẫn evidence:
- Link PR có check `eval-gate` xanh:
- So sánh trace v1 và v2 trên cùng một ticket (trace id):

## 6. CP5. Báo cáo sự cố hotfix

- **Timeline** (giờ, sự kiện, release id): hotfix → gate chặn → override → phát hiện regression → rollback:
- **Thay đổi trong hotfix** (`diff` với v2):
- **Nguyên nhân gốc** và chuỗi bằng chứng: trường bị đổi → biểu hiện trong trace (≥ 2 trace id) → check gate hỏng (giá trị so với ngưỡng):
- **Nếu policy chỉ có ngưỡng tuyệt đối**, lỗi này có bị bắt không? (dẫn số):
- **Override:** reason, ticket. Override nên được kiểm soát thế nào:
- **Rollback:** lệnh, thời gian thực hiện, vì sao nhanh hơn rollback code:
- **Phòng ngừa:** bạn sẽ đổi gì trong policy/quy trình:
- Link PR có check `eval-gate` đỏ:

## 7. Bonus (bỏ trống nếu không làm)

- B1. Canary: test bạn tự viết kiểm tra điều gì; vì sao hash ổn định theo session_id vẫn chưa đủ:
- B2. Drift: PSI, mức cảnh báo, metric production trên dữ liệu cao điểm thay đổi thế nào, ngưỡng cảnh báo đề xuất:

## 8. Khó khăn và cách xử lý

- Lỗi đã gặp (log đã che key), nguyên nhân, cách xử lý:

## 9. Tự đánh giá

- Điểm tự chấm theo `RUBRIC.md` (C1–C6, bonus):
- Điều bạn học được nhiều nhất:

## 10. Tài liệu tham khảo

- Em dùng [hướng dẫn checkpoint](../../CHECKPOINTS.md), [quy định làm bài](../../RULES.md), [rubric](../../RUBRIC.md) và [hướng dẫn nộp bài](../../SUBMISSION.md) trong repo.
- Ở CP0, em dùng OpenAI Codex để rà soát repo, lập kế hoạch.
