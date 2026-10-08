# Bộ lọc theo xác suất cộng dồn cho CV chưa rõ ngành

Tài liệu do `ml/evaluate_cumulative_filter.py` tạo ra, chỉ gồm số liệu, không có nội dung CV.

- Thời điểm chạy: 2026-10-08 12:05 UTC
- Mô hình ngành: `embedding-svm-v1`
- Ngưỡng CV rõ ngành: 0.5; CV rõ ngành lấy 2 ngành đầu
- Yêu cầu giữ đúng ngành chung tối thiểu: 95.0%
- Đo trên ngành của CV (ngành đúng có nằm trong tập ngành giữ lại không), chưa đo trên tin tuyển dụng thật.

Cách đọc: **Giữ đúng chung** là xác suất tin đúng ngành không bị loại oan (không lọc cũng tính là giữ). **Phần nhãn giữ lại** càng thấp thì lọc càng mạnh. Tính trên các CV có độ tin cậy dưới ngưỡng.

## CV tiếng Anh (ResumeAtlas, tập kiểm thử)

814 CV chưa rõ ngành trên tổng 2315 CV.

Mốc so sánh:

| Cách | Được lọc | Giữ đúng chung | Phần nhãn giữ lại |
|---|---:|---:|---:|
| Không lọc (như trước khi có quy tắc này) | 0.0% | 100.0% | 100.0% |
| Luôn lọc bằng 2 ngành đầu | 100.0% | 68.6% | 14.6% |

Các cặp tham số:

| Xác suất cộng dồn | Tối đa ngành | Được lọc | Giữ đúng ngành (khi lọc) | Giữ đúng chung | Phần nhãn giữ lại |
|---:|---:|---:|---:|---:|---:|
| 0.6 | 3 | 54.9% | 83.7% | 91.0% | 54.4% |
| 0.6 | 4 | 71.5% | 84.0% | 88.6% | 41.9% |
| 0.6 | 5 | 85.3% | 83.7% | 86.1% | 32.4% |
| 0.6 | 6 | 92.4% | 84.0% | 85.3% | 27.8% |
| 0.6 | 8 | 98.9% | 83.7% | 83.9% | 24.1% |
| 0.7 | 3 | 29.7% | 85.1% | 95.6% | 75.3% |
| 0.7 | 4 | 45.9% | 87.2% | 94.1% | 63.3% |
| 0.7 | 5 | 62.2% | 87.5% | 92.3% | 52.0% |
| 0.7 | 6 | 73.8% | 87.7% | 90.9% | 44.1% |
| 0.7 | 8 | 90.8% | 87.4% | 88.6% | 34.2% |
| 0.8 | 3 | 11.3% | 85.9% | 98.4% | 90.6% |
| 0.8 | 4 | 21.0% | 86.5% | 97.2% | 83.3% |
| 0.8 | 5 | 31.6% | 87.5% | 96.1% | 75.9% |
| 0.8 (đề xuất) | 6 | 41.6% | 88.8% | 95.3% | 69.4% |
| 0.8 | 8 | 62.7% | 90.8% | 94.2% | 57.0% |
| 0.9 | 3 | 2.0% | 87.5% | 99.8% | 98.3% |
| 0.9 | 4 | 4.3% | 91.4% | 99.6% | 96.6% |
| 0.9 | 5 | 6.3% | 92.2% | 99.5% | 95.2% |
| 0.9 | 6 | 11.1% | 91.1% | 99.0% | 92.3% |
| 0.9 | 8 | 23.2% | 92.6% | 98.3% | 85.2% |

## CV tiếng Việt tự thu

10 CV chưa rõ ngành trên tổng 48 CV.

Mốc so sánh:

| Cách | Được lọc | Giữ đúng chung | Phần nhãn giữ lại |
|---|---:|---:|---:|
| Không lọc (như trước khi có quy tắc này) | 0.0% | 100.0% | 100.0% |
| Luôn lọc bằng 2 ngành đầu | 100.0% | 60.0% | 15.3% |

Các cặp tham số:

| Xác suất cộng dồn | Tối đa ngành | Được lọc | Giữ đúng ngành (khi lọc) | Giữ đúng chung | Phần nhãn giữ lại |
|---:|---:|---:|---:|---:|---:|
| 0.6 | 3 | 80.0% | 62.5% | 70.0% | 35.1% |
| 0.6 | 4 | 100.0% | 60.0% | 60.0% | 23.3% |
| 0.6 | 5 | 100.0% | 60.0% | 60.0% | 23.3% |
| 0.6 | 6 | 100.0% | 60.0% | 60.0% | 23.3% |
| 0.6 | 8 | 100.0% | 60.0% | 60.0% | 23.3% |
| 0.7 (đề xuất) | 3 | 40.0% | 100.0% | 100.0% | 65.1% |
| 0.7 | 4 | 80.0% | 75.0% | 80.0% | 40.9% |
| 0.7 | 5 | 100.0% | 70.0% | 70.0% | 30.2% |
| 0.7 | 6 | 100.0% | 70.0% | 70.0% | 30.2% |
| 0.7 | 8 | 100.0% | 70.0% | 70.0% | 30.2% |
| 0.8 | 3 | 20.0% | 100.0% | 100.0% | 82.3% |
| 0.8 | 4 | 20.0% | 100.0% | 100.0% | 82.3% |
| 0.8 | 5 | 70.0% | 85.7% | 90.0% | 51.9% |
| 0.8 | 6 | 70.0% | 85.7% | 90.0% | 51.9% |
| 0.8 | 8 | 100.0% | 70.0% | 70.0% | 37.7% |
| 0.9 | 3 | 0.0% | 100.0% | 100.0% | 100.0% |
| 0.9 | 4 | 10.0% | 100.0% | 100.0% | 91.2% |
| 0.9 | 5 | 20.0% | 100.0% | 100.0% | 83.0% |
| 0.9 | 6 | 30.0% | 66.7% | 90.0% | 77.7% |
| 0.9 | 8 | 60.0% | 83.3% | 90.0% | 61.4% |

## Đề xuất

Cặp **0.8 và tối đa 6 ngành** lọc 41.6% CV chưa rõ ngành, giữ đúng ngành 95.3% và chỉ giữ lại 69.4% nhãn ngành (nhóm đầu tiên của báo cáo).
Cặp này cần tối đa trên 5 ngành, nên phải tăng `TOP_LABEL_COUNT` trong `app/industry_classifier.py` rồi phân loại lại các CV đã có.

Đặt bằng biến môi trường `INDUSTRY_FILTER_CUMULATIVE_PROB` và `INDUSTRY_FILTER_MAX_LABELS` (hoặc sửa mặc định trong `app/config.py`).

## Giới hạn

- Tập CV tiếng Việt nhỏ nên các tỉ lệ dao động mạnh; chỉ dùng để đối chiếu.
- Ngành đúng là nhãn của CV, còn bộ lọc thật so với ngành của tin do mô hình nhóm nghề đoán, nên tỉ lệ giữ đúng ngành thực tế có thể thấp hơn.
