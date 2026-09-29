# Kết quả phân loại nhóm ngành trên tin tuyển dụng

File này do script `backend/ml/evaluate_job_classification.py` tự tạo. Không sửa tay; chạy lại script để cập nhật.

## Cấu hình

| Mục | Giá trị |
| --- | --- |
| Thời điểm chạy | 2026-09-29 20:39 |
| Mô hình | `embedding-logreg-v1` |
| Dữ liệu | VietJobs (tin tuyển dụng tiếng Việt từ TopCV) |
| Tổng số tin trong file | 48092 |
| Lấy mẫu | tối đa 100 tin mỗi nhóm, hạt giống 42 |
| Số tin được đánh giá | 1300 |
| Số tin phân loại được (đủ 20 từ) | 1300 |

## Kết quả tổng hợp

| Chỉ số | Giá trị |
| --- | ---: |
| Top-1 đúng | 39.8% |
| Top-2 đúng | 54.9% |
| Tỉ lệ tin có độ tin cậy từ 0.5 | 36.3% |
| Top-1 đúng trong nhóm tin đó | 55.1% |

Một dự đoán được tính là đúng nếu ngành dự đoán nằm trong tập ngành chấp nhận của nhóm nghề (bảng cuối). Top-2 đúng là chỉ số sát với cách bộ lọc so hai ngành cao nhất của tin với hai ngành cao nhất của CV.

## Kết quả từng nhóm nghề

| Nhóm nghề VietJobs | Số tin | Top-1 đúng | Top-2 đúng | Mô hình hay đoán |
| --- | ---: | ---: | ---: | --- |
| Công nghệ thông tin, kỹ thuật số | 100 | 25.0% | 41.0% | Công nghệ thông tin (25), Thiết kế (20), Tư vấn (16) |
| Điện, điện tử, viễn thông | 100 | 42.0% | 58.0% | Kỹ thuật (42), Xây dựng (18), Truyền thông số (9) |
| Thiết kế, nghệ thuật, giải trí, báo chí | 100 | 72.0% | 83.0% | Thiết kế (40), Truyền thông số (27), Kỹ thuật (12) |
| Marketing, truyền thông, quảng cáo | 100 | 47.0% | 73.0% | Truyền thông số (39), Thiết kế (20), Bán hàng (10) |
| Tài chính, kế toán, ngân hàng, bảo hiểm | 100 | 67.0% | 74.0% | Kế toán (37), Tài chính (25), Dịch vụ thuê ngoài (BPO) (9) |
| Kinh doanh, bán hàng, chăm sóc khách hàng | 100 | 50.0% | 68.0% | Bán hàng (27), Dịch vụ thuê ngoài (BPO) (12), Phát triển kinh doanh (11) |
| Sản xuất, lao động phổ thông, cơ khí | 100 | 25.0% | 45.0% | Bán hàng (21), Kỹ thuật (16), May mặc, thời trang (8) |
| Du lịch, nhà hàng khách sạn, dịch vụ | 100 | 15.0% | 19.0% | Bán hàng (22), Dịch vụ thuê ngoài (BPO) (16), Nghệ thuật (10) |
| Nhân sự, hành chính, pháp lý, tư vấn | 100 | 23.0% | 39.0% | Nhân sự (22), Bán hàng (14), Dịch vụ thuê ngoài (BPO) (13) |
| Xây dựng, kiến trúc, bất động sản | 100 | 39.0% | 56.0% | Xây dựng (39), Thiết kế (14), Kỹ thuật (13) |
| Giáo dục, đào tạo, nghiên cứu | 100 | 23.0% | 39.0% | Nghệ thuật (34), Giáo dục (23), Dịch vụ thuê ngoài (BPO) (10) |
| Y tế, dược phẩm, công nghệ sinh học | 100 | 49.0% | 64.0% | Y tế, chăm sóc sức khỏe (49), Nghệ thuật (12), Bán hàng (9) |
| Nông nghiệp, năng lượng, môi trường | 100 | 41.0% | 55.0% | Nông nghiệp (41), Xây dựng (33), Tư vấn (6) |

## Ánh xạ nhóm nghề sang ngành của mô hình

| Nhóm nghề VietJobs | Số tin trong file | Ngành chấp nhận |
| --- | ---: | --- |
| Công nghệ thông tin, kỹ thuật số | 1906 | Công nghệ thông tin |
| Điện, điện tử, viễn thông | 1236 | Kỹ thuật |
| Thiết kế, nghệ thuật, giải trí, báo chí | 3465 | Thiết kế, Nghệ thuật, Truyền thông số |
| Marketing, truyền thông, quảng cáo | 5950 | Truyền thông số, Quan hệ công chúng |
| Tài chính, kế toán, ngân hàng, bảo hiểm | 5530 | Tài chính, Kế toán, Ngân hàng |
| Kinh doanh, bán hàng, chăm sóc khách hàng | 8276 | Bán hàng, Phát triển kinh doanh, Dịch vụ thuê ngoài (BPO) |
| Sản xuất, lao động phổ thông, cơ khí | 6407 | Kỹ thuật, Ô tô, May mặc, thời trang |
| Du lịch, nhà hàng khách sạn, dịch vụ | 4243 | Đầu bếp, ẩm thực, Hàng không, Thể hình, thể thao |
| Nhân sự, hành chính, pháp lý, tư vấn | 3276 | Nhân sự, Luật, Tư vấn |
| Xây dựng, kiến trúc, bất động sản | 2811 | Xây dựng |
| Giáo dục, đào tạo, nghiên cứu | 1165 | Giáo dục |
| Y tế, dược phẩm, công nghệ sinh học | 963 | Y tế, chăm sóc sức khỏe |
| Nông nghiệp, năng lượng, môi trường | 322 | Nông nghiệp |
| Logistics, vận tải, chuỗi cung ứng | 1813 | không đánh giá |
| Ngôn ngữ, biên phiên dịch | 384 | không đánh giá |
| Nghề khác | 345 | không đánh giá |

## Giới hạn

- Nhóm nghề của VietJobs rộng hơn ngành của mô hình, nên tập ngành chấp nhận là ánh xạ do người làm đề án chọn; ánh xạ khác sẽ cho con số khác.
- Mỗi tin trong VietJobs chỉ có một nhóm nghề, trong khi nhiều tin thực tế thuộc hai nhóm (ví dụ kinh doanh phần mềm).
- Mô hình học từ CV tiếng Anh; tin tuyển dụng tiếng Việt khác cả về ngôn ngữ lẫn văn phong.
