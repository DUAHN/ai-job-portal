# Kết quả mô hình nhóm nghề cho tin tuyển dụng

File này do script `backend/ml/train_job_classifier.py` tự tạo. Không sửa tay; chạy lại script để cập nhật.

- Ngày chạy: 2026-09-29 14:33 UTC
- Mô hình embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- Python 3.14.4, scikit-learn 1.9.1
- Lấy tối đa 1500 tin mỗi nhóm nghề, hạt giống 42. Hệ số C chọn trong {0.1, 1, 10, 100} bằng kiểm định chéo 5 phần trên tập huấn luyện, theo macro F1.

## 1. Dữ liệu

| Mục | Số lượng |
|---|---:|
| Tổng số tin trong VietJobs | 48092 |
| Loại vì không nhận ra nhóm nghề | 0 |
| Loại vì quá ngắn (dưới 20 từ) | 0 |
| Loại vì trùng nội dung | 11052 |
| Còn lại | 37040 |
| Tập huấn luyện | 14720 |
| Tập kiểm thử | 3680 |

| Nhóm nghề | Huấn luyện | Kiểm thử |
|---|---:|---:|
| Công nghệ thông tin, kỹ thuật số | 1200 | 300 |
| Điện, điện tử, viễn thông | 644 | 161 |
| Thiết kế, nghệ thuật, giải trí, báo chí | 1200 | 300 |
| Marketing, truyền thông, quảng cáo | 1200 | 300 |
| Tài chính, kế toán, ngân hàng, bảo hiểm | 1200 | 300 |
| Kinh doanh, bán hàng, chăm sóc khách hàng | 1200 | 300 |
| Sản xuất, lao động phổ thông, cơ khí | 1200 | 300 |
| Du lịch, nhà hàng khách sạn, dịch vụ | 1200 | 300 |
| Nhân sự, hành chính, pháp lý, tư vấn | 1200 | 300 |
| Xây dựng, kiến trúc, bất động sản | 1200 | 300 |
| Giáo dục, đào tạo, nghiên cứu | 805 | 201 |
| Y tế, dược phẩm, công nghệ sinh học | 509 | 127 |
| Nông nghiệp, năng lượng, môi trường | 258 | 64 |
| Logistics, vận tải, chuỗi cung ứng | 1200 | 300 |
| Ngôn ngữ, biên phiên dịch | 281 | 71 |
| Nghề khác | 223 | 56 |

## 2. So sánh các cấu hình

| Cấu hình | C | Macro F1 (CV 5 phần) | Accuracy | Macro F1 | Top-2 | Thời gian huấn luyện |
|---|---:|---:|---:|---:|---:|---:|
| TF-IDF + Logistic Regression | 1 | 0.634 | 65.0% | 0.648 | 83.1% | 163 giây |
| TF-IDF + SVM tuyến tính | 0.1 | 0.624 | 64.6% | 0.629 | 83.6% | 454 giây |
| Embedding + Logistic Regression | 10 | 0.586 | 61.7% | 0.603 | 77.0% | 14 giây |
| Embedding + SVM tuyến tính (chọn) | 1 | 0.595 | 63.2% | 0.608 | 79.8% | 202 giây |

Chỉ cấu hình embedding được đưa vào hệ thống vì mô hình đa ngôn ngữ đọc được cả tin tiếng Anh; hai cấu hình TF-IDF chỉ làm mốc so sánh. Trong hai cấu hình embedding, chọn cấu hình có macro F1 kiểm định chéo cao hơn.

## 3. Chỉ số từng nhóm nghề (mô hình được chọn, tập kiểm thử)

| Nhóm nghề | Precision | Recall | F1 | Số tin |
|---|---:|---:|---:|---:|
| Công nghệ thông tin, kỹ thuật số | 0.719 | 0.760 | 0.739 | 300 |
| Điện, điện tử, viễn thông | 0.552 | 0.559 | 0.556 | 161 |
| Thiết kế, nghệ thuật, giải trí, báo chí | 0.532 | 0.527 | 0.529 | 300 |
| Marketing, truyền thông, quảng cáo | 0.686 | 0.590 | 0.634 | 300 |
| Tài chính, kế toán, ngân hàng, bảo hiểm | 0.809 | 0.833 | 0.821 | 300 |
| Kinh doanh, bán hàng, chăm sóc khách hàng | 0.366 | 0.370 | 0.368 | 300 |
| Sản xuất, lao động phổ thông, cơ khí | 0.549 | 0.470 | 0.506 | 300 |
| Du lịch, nhà hàng khách sạn, dịch vụ | 0.585 | 0.640 | 0.611 | 300 |
| Nhân sự, hành chính, pháp lý, tư vấn | 0.627 | 0.660 | 0.643 | 300 |
| Xây dựng, kiến trúc, bất động sản | 0.562 | 0.600 | 0.581 | 300 |
| Giáo dục, đào tạo, nghiên cứu | 0.773 | 0.811 | 0.791 | 201 |
| Y tế, dược phẩm, công nghệ sinh học | 0.754 | 0.701 | 0.727 | 127 |
| Nông nghiệp, năng lượng, môi trường | 0.754 | 0.719 | 0.736 | 64 |
| Logistics, vận tải, chuỗi cung ứng | 0.722 | 0.830 | 0.772 | 300 |
| Ngôn ngữ, biên phiên dịch | 0.693 | 0.732 | 0.712 | 71 |
| Nghề khác | 0.000 | 0.000 | 0.000 | 56 |

Các cặp nhầm lẫn nhiều nhất:

| Nhóm thật | Mô hình đoán | Số tin |
|---|---|---:|
| Marketing, truyền thông, quảng cáo | Thiết kế, nghệ thuật, giải trí, báo chí | 53 |
| Thiết kế, nghệ thuật, giải trí, báo chí | Xây dựng, kiến trúc, bất động sản | 52 |
| Kinh doanh, bán hàng, chăm sóc khách hàng | Du lịch, nhà hàng khách sạn, dịch vụ | 49 |
| Du lịch, nhà hàng khách sạn, dịch vụ | Kinh doanh, bán hàng, chăm sóc khách hàng | 42 |
| Xây dựng, kiến trúc, bất động sản | Thiết kế, nghệ thuật, giải trí, báo chí | 35 |
| Sản xuất, lao động phổ thông, cơ khí | Logistics, vận tải, chuỗi cung ứng | 30 |
| Thiết kế, nghệ thuật, giải trí, báo chí | Marketing, truyền thông, quảng cáo | 27 |
| Nhân sự, hành chính, pháp lý, tư vấn | Tài chính, kế toán, ngân hàng, bảo hiểm | 25 |
| Thiết kế, nghệ thuật, giải trí, báo chí | Sản xuất, lao động phổ thông, cơ khí | 24 |
| Xây dựng, kiến trúc, bất động sản | Kinh doanh, bán hàng, chăm sóc khách hàng | 24 |

## 4. So sánh bộ lọc cũ và mới trên tập kiểm thử

| Chỉ số | Bộ lọc cũ (mô hình CV đoán tin) | Bộ lọc mới (mô hình nhóm nghề) |
|---|---:|---:|
| Số tin được đo | 3253 | 3253 |
| Giữ đúng: tin còn lại cho CV cùng lĩnh vực | 57.1% | 84.5% |
| Loại đúng: tin bị loại với CV lĩnh vực không liên quan | 88.8% | 81.0% |
| Tin luôn được giữ vì một nhóm nghề đoán ra không có ngành CV tương ứng | 0.0% | 8.2% |

Giữ đúng càng cao thì bộ lọc càng ít loại oan tin phù hợp. Loại đúng càng cao thì bộ lọc càng bớt được tin khác ngành. Bộ lọc tốt cần cả hai.

| Nhóm nghề | Giữ đúng (cũ) | Giữ đúng (mới) |
|---|---:|---:|
| Công nghệ thông tin, kỹ thuật số | 44.0% | 85.3% |
| Điện, điện tử, viễn thông | 67.1% | 86.3% |
| Thiết kế, nghệ thuật, giải trí, báo chí | 77.7% | 84.3% |
| Marketing, truyền thông, quảng cáo | 71.3% | 88.7% |
| Tài chính, kế toán, ngân hàng, bảo hiểm | 85.7% | 91.3% |
| Kinh doanh, bán hàng, chăm sóc khách hàng | 64.3% | 78.7% |
| Sản xuất, lao động phổ thông, cơ khí | 53.7% | 81.0% |
| Du lịch, nhà hàng khách sạn, dịch vụ | 22.3% | 82.7% |
| Nhân sự, hành chính, pháp lý, tư vấn | 38.7% | 82.7% |
| Xây dựng, kiến trúc, bất động sản | 53.3% | 82.0% |
| Giáo dục, đào tạo, nghiên cứu | 51.7% | 90.0% |
| Y tế, dược phẩm, công nghệ sinh học | 62.2% | 83.5% |
| Nông nghiệp, năng lượng, môi trường | 54.7% | 84.4% |

## 5. Ánh xạ nhóm nghề sang ngành của CV

| Nhóm nghề | Ngành CV tương ứng |
|---|---|
| Công nghệ thông tin, kỹ thuật số | Công nghệ thông tin |
| Điện, điện tử, viễn thông | Kỹ thuật |
| Thiết kế, nghệ thuật, giải trí, báo chí | Thiết kế, Nghệ thuật, Truyền thông số |
| Marketing, truyền thông, quảng cáo | Truyền thông số, Quan hệ công chúng |
| Tài chính, kế toán, ngân hàng, bảo hiểm | Tài chính, Kế toán, Ngân hàng |
| Kinh doanh, bán hàng, chăm sóc khách hàng | Bán hàng, Phát triển kinh doanh, Dịch vụ thuê ngoài (BPO) |
| Sản xuất, lao động phổ thông, cơ khí | Kỹ thuật, Ô tô, May mặc, thời trang |
| Du lịch, nhà hàng khách sạn, dịch vụ | Đầu bếp, ẩm thực, Hàng không, Thể hình, thể thao |
| Nhân sự, hành chính, pháp lý, tư vấn | Nhân sự, Luật, Tư vấn |
| Xây dựng, kiến trúc, bất động sản | Xây dựng |
| Giáo dục, đào tạo, nghiên cứu | Giáo dục |
| Y tế, dược phẩm, công nghệ sinh học | Y tế, chăm sóc sức khỏe |
| Nông nghiệp, năng lượng, môi trường | Nông nghiệp |
| Logistics, vận tải, chuỗi cung ứng | không có, tin luôn được giữ |
| Ngôn ngữ, biên phiên dịch | không có, tin luôn được giữ |
| Nghề khác | không có, tin luôn được giữ |

## Giới hạn

- Nhãn nhóm nghề do TopCV và nhóm tác giả VietJobs gán; mỗi tin chỉ có một nhóm.
- Chỉ số giữ đúng và loại đúng giả định CV có ngành nằm trong tập ngành của nhóm nghề; CV thật chỉ có hai ngành cao nhất nên con số thực tế có thể thấp hơn.
- Ánh xạ nhóm nghề sang ngành CV do người làm đề án chọn.
