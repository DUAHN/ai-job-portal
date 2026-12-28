# Trọng số điểm ngữ nghĩa và điểm kỹ năng

Tài liệu do `ml/learn_score_weights.py` tạo ra, chỉ gồm số liệu, không có nội dung CV.

- Thời điểm chạy: 2026-12-28 07:14 UTC
- Mô hình embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2#chunks-80x8`
- Số tin: 260; số CV: 263 (130 để chọn trọng số, 133 để kiểm tra)
- Trọng số ngữ nghĩa thử từ 10% đến 80%, bước 5%

Điểm tổng = trọng số ngữ nghĩa * điểm ngữ nghĩa + trọng số kỹ năng * điểm kỹ năng (tin không nêu kỹ năng nào thì lấy trọn điểm ngữ nghĩa). Tin "cùng ngành" là tin có nhóm nghề chứa ngành của CV. AUC là xác suất một tin cùng ngành được điểm cao hơn một tin khác ngành (0,5 là đoán mò, 1 là luôn đúng).

## Kết luận

- Trọng số học được trên nửa chọn: **80% ngữ nghĩa / 20% kỹ năng**.
- Trên nửa kiểm tra, AUC 0.682 so với 0.631 của tỉ lệ mặc định 60%/40% (chênh +0.051, cần ít nhất +0.002).
- **Áp dụng 80% ngữ nghĩa / 20% kỹ năng** (ghi vào `backend/models/score_weights.json`).

## Nửa chọn trọng số

| Trọng số ngữ nghĩa | Trọng số kỹ năng | AUC | MRR | P@10 |
|---:|---:|---:|---:|---:|
| 10% | 90% | 0.581 | 0.455 | 19.2% |
| 15% | 85% | 0.581 | 0.455 | 19.2% |
| 20% | 80% | 0.583 | 0.455 | 19.2% |
| 25% | 75% | 0.584 | 0.454 | 19.2% |
| 30% | 70% | 0.586 | 0.454 | 19.2% |
| 35% | 65% | 0.589 | 0.455 | 19.2% |
| 40% | 60% | 0.592 | 0.456 | 19.2% |
| 45% | 55% | 0.596 | 0.456 | 19.2% |
| 50% | 50% | 0.601 | 0.457 | 19.5% |
| 55% | 45% | 0.608 | 0.464 | 19.7% |
| 60% | 40% | 0.616 | 0.465 | 20.2% |
| 65% | 35% | 0.625 | 0.477 | 21.0% |
| 70% | 30% | 0.636 | 0.492 | 22.5% |
| 75% | 25% | 0.647 | 0.504 | 24.4% |
| 80% | 20% | 0.658 | 0.524 | 26.5% |

## Nửa kiểm tra

| Trọng số ngữ nghĩa | Trọng số kỹ năng | AUC | MRR | P@10 |
|---:|---:|---:|---:|---:|
| 10% | 90% | 0.590 | 0.447 | 18.4% |
| 15% | 85% | 0.591 | 0.447 | 18.5% |
| 20% | 80% | 0.592 | 0.447 | 18.6% |
| 25% | 75% | 0.594 | 0.447 | 18.6% |
| 30% | 70% | 0.597 | 0.447 | 18.6% |
| 35% | 65% | 0.600 | 0.448 | 18.7% |
| 40% | 60% | 0.604 | 0.449 | 18.8% |
| 45% | 55% | 0.608 | 0.450 | 18.9% |
| 50% | 50% | 0.614 | 0.457 | 19.4% |
| 55% | 45% | 0.622 | 0.459 | 19.5% |
| 60% | 40% | 0.631 | 0.470 | 20.1% |
| 65% | 35% | 0.642 | 0.478 | 21.7% |
| 70% | 30% | 0.655 | 0.491 | 23.2% |
| 75% | 25% | 0.668 | 0.509 | 24.8% |
| 80% | 20% | 0.682 | 0.543 | 27.2% |

### Nửa kiểm tra: CV tiếng Anh từ ResumeAtlas (105 CV)

| Trọng số ngữ nghĩa | AUC | MRR | P@10 |
|---:|---:|---:|---:|
| 60% (mặc định) | 0.616 | 0.443 | 17.6% |
| 80% (học được) | 0.670 | 0.507 | 24.5% |

### Nửa kiểm tra: CV tiếng Việt tự thu (28 CV)

| Trọng số ngữ nghĩa | AUC | MRR | P@10 |
|---:|---:|---:|---:|
| 60% (mặc định) | 0.688 | 0.570 | 29.3% |
| 80% (học được) | 0.726 | 0.681 | 37.5% |

## Giới hạn

- Nhãn "cùng ngành" là nhãn thô (nhóm nghề của tin so với ngành của CV), không phải đánh giá của người tuyển dụng, nên trọng số học được tối ưu cho việc phân biệt ngành chứ không phải cho mức phù hợp chi tiết trong cùng ngành.
- Văn bản CV trong tập dữ liệu đã được gộp dòng, phần trích xuất có thể nhận ít kỹ năng hơn khi đọc CV gốc, nên điểm kỹ năng ở đây có thể thấp hơn thực tế.
- Điểm tổng đổi nên các ngưỡng 80/60/40 (`SCORE_LEVELS`, `SCORE_THRESHOLDS`) có thể cần xem lại bằng `ml.compare_semantic_scoring`.
