# Kết quả phân loại nhóm ngành trên tin tuyển dụng

File này do script `backend/ml/evaluate_job_classification.py` tự tạo. Không sửa tay; chạy lại script để cập nhật.

## Cấu hình

| Mục | Giá trị |
| --- | --- |
| Thời điểm chạy | 2026-10-01 21:27 |
| Mô hình | `embedding-svm-v1` |
| Dữ liệu | VietJobs (tin tuyển dụng tiếng Việt từ TopCV) |
| Tổng số tin trong file | 48092 |
| Lấy mẫu | tối đa 100 tin mỗi nhóm, hạt giống 42 |
| Số tin được đánh giá | 1300 |
| Số tin phân loại được (đủ 20 từ) | 1300 |

## Kết quả tổng hợp

| Chỉ số | Giá trị |
| --- | ---: |
| Top-1 đúng | 39.8% |
| Top-2 đúng | 49.9% |
| Tỉ lệ tin có độ tin cậy từ 0.5 | 35.0% |
| Top-1 đúng trong nhóm tin đó | 58.9% |

Một dự đoán được tính là đúng nếu ngành dự đoán nằm trong tập ngành chấp nhận của nhóm nghề (bảng cuối). Top-2 đúng là chỉ số sát với cách bộ lọc so hai ngành cao nhất của tin với hai ngành cao nhất của CV.

## Kết quả từng nhóm nghề

| Nhóm nghề VietJobs | Số tin | Top-1 đúng | Top-2 đúng | Mô hình hay đoán |
| --- | ---: | ---: | ---: | --- |
| Công nghệ thông tin, kỹ thuật số | 100 | 45.0% | 54.0% | Công nghệ thông tin (18), Phân tích nghiệp vụ (13), Thiết kế (9) |
| Điện, điện tử, viễn thông | 100 | 39.0% | 47.0% | Kỹ thuật điện (30), Công nghệ thông tin (13), Kỹ sư cơ khí (9) |
| Thiết kế, nghệ thuật, giải trí, báo chí | 100 | 43.0% | 53.0% | Truyền thông số (34), Kiến trúc (14), Kỹ sư cơ khí (9) |
| Marketing, truyền thông, quảng cáo | 100 | 62.0% | 73.0% | Truyền thông số (60), Bán hàng (9), Thiết kế (8) |
| Tài chính, kế toán, ngân hàng, bảo hiểm | 100 | 67.0% | 74.0% | Kế toán (51), Tài chính (11), Bán hàng (7) |
| Kinh doanh, bán hàng, chăm sóc khách hàng | 100 | 36.0% | 55.0% | Bán hàng (35), Luật (15), Truyền thông số (11) |
| Sản xuất, lao động phổ thông, cơ khí | 100 | 36.0% | 47.0% | Bán hàng (20), May mặc, thời trang (15), Ô tô (11) |
| Du lịch, nhà hàng khách sạn, dịch vụ | 100 | 7.0% | 11.0% | Bán hàng (22), May mặc, thời trang (17), Truyền thông số (11) |
| Nhân sự, hành chính, pháp lý, tư vấn | 100 | 54.0% | 78.0% | Nhân sự (27), Luật (12), Bán hàng (11) |
| Xây dựng, kiến trúc, bất động sản | 100 | 40.0% | 52.0% | Kỹ sư dân dụng (23), Bán hàng (12), Kiến trúc (9) |
| Giáo dục, đào tạo, nghiên cứu | 100 | 43.0% | 56.0% | Giáo dục (43), Luật (14), Bán hàng (10) |
| Y tế, dược phẩm, công nghệ sinh học | 100 | 1.0% | 2.0% | Bán hàng (48), Luật (19), Kiểm thử phần mềm (12) |
| Nông nghiệp, năng lượng, môi trường | 100 | 44.0% | 47.0% | Nông nghiệp (44), Nhân sự (13), Xây dựng (12) |

## Ánh xạ nhóm nghề sang ngành của mô hình

| Nhóm nghề VietJobs | Số tin trong file | Ngành chấp nhận |
| --- | ---: | --- |
| Công nghệ thông tin, kỹ thuật số | 1906 | Blockchain, Khoa học dữ liệu, Cơ sở dữ liệu, DevOps, Lập trình .NET, Lập trình ETL, Công nghệ thông tin, Lập trình Java, Kỹ sư an ninh mạng, Lập trình Python, Lập trình React, Lập trình SAP, Lập trình SQL, Kiểm thử phần mềm, Thiết kế web |
| Điện, điện tử, viễn thông | 1236 | Kỹ thuật điện, Kỹ sư cơ khí |
| Thiết kế, nghệ thuật, giải trí, báo chí | 3465 | Nghệ thuật, Thiết kế, Truyền thông số, Quan hệ công chúng |
| Marketing, truyền thông, quảng cáo | 5950 | Truyền thông số, Quan hệ công chúng |
| Tài chính, kế toán, ngân hàng, bảo hiểm | 5530 | Kế toán, Ngân hàng, Tài chính |
| Kinh doanh, bán hàng, chăm sóc khách hàng | 8276 | Dịch vụ thuê ngoài (BPO), Bán hàng |
| Sản xuất, lao động phổ thông, cơ khí | 6407 | May mặc, thời trang, Ô tô, Kỹ thuật điện, Kỹ sư cơ khí |
| Du lịch, nhà hàng khách sạn, dịch vụ | 4243 | Hàng không, Ẩm thực, đồ uống |
| Nhân sự, hành chính, pháp lý, tư vấn | 3276 | Luật, Phân tích nghiệp vụ, Tư vấn, Nhân sự, Quản lý, Quản lý vận hành, Quản lý dự án (PMO) |
| Xây dựng, kiến trúc, bất động sản | 2811 | Kiến trúc, Xây dựng, Kỹ sư dân dụng |
| Giáo dục, đào tạo, nghiên cứu | 1165 | Giáo dục |
| Y tế, dược phẩm, công nghệ sinh học | 963 | Y tế, sức khỏe, thể hình |
| Nông nghiệp, năng lượng, môi trường | 322 | Nông nghiệp |
| Logistics, vận tải, chuỗi cung ứng | 1813 | không đánh giá |
| Ngôn ngữ, biên phiên dịch | 384 | không đánh giá |
| Nghề khác | 345 | không đánh giá |

## Giới hạn

- Nhóm nghề của VietJobs rộng hơn ngành của mô hình, nên tập ngành chấp nhận là ánh xạ do người làm đề án chọn; ánh xạ khác sẽ cho con số khác.
- Mỗi tin trong VietJobs chỉ có một nhóm nghề, trong khi nhiều tin thực tế thuộc hai nhóm (ví dụ kinh doanh phần mềm).
- Mô hình học từ CV tiếng Anh; tin tuyển dụng tiếng Việt khác cả về ngôn ngữ lẫn văn phong.
