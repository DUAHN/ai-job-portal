# So sánh điểm ngữ nghĩa: cách cũ và cách chia đoạn

Tài liệu do `ml/compare_semantic_scoring.py` tạo ra, chỉ gồm số liệu, không có nội dung CV.

- Thời điểm chạy: 2026-12-28 07:15 UTC
- Mô hình embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- Số tin: 260 (phần kiểm thử VietJobs, tối đa 20 tin mỗi nhóm nghề, 13 nhóm)
- Số CV tiếng Anh: tối đa 5 CV mỗi ngành từ tập kiểm thử ResumeAtlas
- Thời gian sinh vector: cũ 10.5 giây, mới 38.5 giây

Tin "cùng ngành" là tin có nhóm nghề chứa ngành của CV (bảng ánh xạ trong `app/job_domains.py`). Chỉ so điểm ngữ nghĩa; điểm kỹ năng không đổi giữa hai cách.

Cách đọc: điểm cao hơn chưa chắc tốt hơn. Cần xem **khoảng cách** và **AUC**: AUC là xác suất một tin cùng ngành được điểm cao hơn một tin khác ngành (0,5 là đoán mò, 1 là luôn đúng). P@10 là tỉ lệ tin cùng ngành trong 10 tin điểm cao nhất, MRR là 1 chia cho vị trí của tin cùng ngành đầu tiên.

## CV tiếng Anh từ ResumeAtlas (215 CV)

| Chỉ số | Cũ: nguyên văn bản | Mới: chia đoạn 80 từ | Chênh lệch |
|---|---:|---:|---:|
| Điểm TB tin cùng ngành | 36.5 | 47.7 | +11.1 |
| Điểm TB tin khác ngành | 31.4 | 41.0 | +9.6 |
| Khoảng cách | 5.1 | 6.7 | +1.5 |
| AUC | 0.659 | 0.693 | +0.034 |
| P@10 | 26.3% | 35.8% | +9.5 điểm % |
| MRR | 0.486 | 0.602 | +0.116 |

### Nhận xét

- Điểm trung bình thay đổi +10.4 điểm.
- Khoảng cách giữa tin cùng ngành và khác ngành thay đổi +1.5 điểm.
- AUC thay đổi +0.034.
- Cách mới phân biệt tin cùng ngành và khác ngành **tốt hơn**, phần tăng điểm không chỉ là do điểm bị nâng đều.

### Phân bố theo mức hiển thị

Tỉ lệ cặp CV và tin rơi vào từng mức, tính trên điểm ngữ nghĩa (giao diện dùng các mức này cho điểm tổng, gồm 80% điểm ngữ nghĩa). Nếu tin khác ngành cũng dồn lên mức cao thì nên nâng ngưỡng hiển thị.

| Mức điểm ngữ nghĩa | Cùng ngành, cũ | Cùng ngành, mới | Khác ngành, cũ | Khác ngành, mới |
|---|---:|---:|---:|---:|
| Từ 75 | 0.0% | 0.1% | 0.0% | 0.0% |
| 50 đến dưới 75 | 8.5% | 43.2% | 3.4% | 21.8% |
| 30 đến dưới 50 | 65.0% | 50.8% | 51.7% | 61.7% |
| Dưới 30 | 26.5% | 6.0% | 44.9% | 16.5% |

### Điểm tổng (có tính kỹ năng)

Điểm tổng = 80% điểm ngữ nghĩa + 20% điểm kỹ năng, riêng tin không nêu kỹ năng nào thì lấy trọn điểm ngữ nghĩa (27.7% số tin). Đây là điểm giao diện dùng để gắn nhãn.

| Chỉ số | Cũ: nguyên văn bản | Mới: chia đoạn 80 từ | Chênh lệch |
|---|---:|---:|---:|
| Điểm TB tin cùng ngành | 35.1 | 44.5 | +9.4 |
| Điểm TB tin khác ngành | 30.6 | 38.8 | +8.2 |
| Khoảng cách | 4.5 | 5.7 | +1.2 |
| AUC | 0.634 | 0.657 | +0.023 |
| P@10 | 20.4% | 24.3% | +3.9 điểm % |
| MRR | 0.412 | 0.501 | +0.088 |

| Mức điểm tổng | Cùng ngành, cũ | Cùng ngành, mới | Khác ngành, cũ | Khác ngành, mới |
|---|---:|---:|---:|---:|
| Từ 75 | 0.0% | 0.0% | 0.0% | 0.1% |
| 50 đến dưới 75 | 9.3% | 31.1% | 5.3% | 18.3% |
| 30 đến dưới 50 | 57.8% | 59.0% | 44.2% | 57.4% |
| Dưới 30 | 32.9% | 9.9% | 50.5% | 24.3% |

Riêng tin khác ngành không nêu kỹ năng:

| Mức điểm tổng | Cũ | Mới |
|---|---:|---:|
| Từ 75 | 0.0% | 0.0% |
| 50 đến dưới 75 | 2.9% | 18.7% |
| 30 đến dưới 50 | 51.4% | 63.2% |
| Dưới 30 | 45.6% | 18.1% |

#### Ngưỡng tương đương

Ngưỡng mới mà tỉ lệ cặp đạt được bằng tỉ lệ đạt ngưỡng hiện tại với cách cũ. Dùng các ngưỡng này thì số tin được gắn mỗi nhãn giữ như trước khi đổi cách tính.

| Ngưỡng hiện tại | Tỉ lệ cặp đạt, cũ | Tỉ lệ cặp đạt, mới | Ngưỡng mới tương đương |
|---:|---:|---:|---:|
| 75 | 0.0% | 0.1% | không xác định |
| 50 | 5.7% | 19.4% | 59.4 |
| 30 | 51.0% | 76.9% | 38.4 |

### Theo ngành của CV (điểm ngữ nghĩa)

| Ngành CV | Số CV | AUC cũ | AUC mới | Khoảng cách cũ | Khoảng cách mới |
|---|---:|---:|---:|---:|---:|
| Kế toán | 5 | 0.795 | 0.821 | 10.5 | 12.7 |
| Luật | 5 | 0.615 | 0.648 | 2.8 | 4.7 |
| Nông nghiệp | 5 | 0.757 | 0.729 | 9.3 | 9.1 |
| May mặc, thời trang | 5 | 0.522 | 0.541 | 0.8 | 1.3 |
| Kiến trúc | 5 | 0.644 | 0.675 | 5.6 | 5.3 |
| Nghệ thuật | 5 | 0.472 | 0.493 | -0.2 | -0.4 |
| Ô tô | 5 | 0.553 | 0.652 | 2.2 | 5.5 |
| Hàng không | 5 | 0.570 | 0.455 | 2.1 | -1.6 |
| Ngân hàng | 5 | 0.667 | 0.780 | 5.4 | 10.7 |
| Blockchain | 5 | 0.771 | 0.770 | 7.6 | 7.2 |
| Dịch vụ thuê ngoài (BPO) | 5 | 0.624 | 0.548 | 4.0 | 1.5 |
| Xây dựng | 5 | 0.691 | 0.773 | 5.7 | 9.3 |
| Phân tích nghiệp vụ | 5 | 0.561 | 0.580 | 1.3 | 2.4 |
| Kỹ sư dân dụng | 5 | 0.733 | 0.755 | 7.3 | 8.8 |
| Tư vấn | 5 | 0.537 | 0.556 | 1.2 | 1.5 |
| Khoa học dữ liệu | 5 | 0.672 | 0.703 | 4.4 | 5.7 |
| Cơ sở dữ liệu | 5 | 0.737 | 0.753 | 7.4 | 9.0 |
| Thiết kế | 5 | 0.683 | 0.695 | 6.0 | 5.8 |
| DevOps | 5 | 0.729 | 0.823 | 7.3 | 12.6 |
| Truyền thông số | 5 | 0.546 | 0.637 | 2.4 | 5.2 |
| Lập trình .NET | 5 | 0.808 | 0.854 | 9.3 | 12.2 |
| Giáo dục | 5 | 0.834 | 0.802 | 15.4 | 12.8 |
| Kỹ thuật điện | 5 | 0.685 | 0.732 | 6.9 | 8.9 |
| Lập trình ETL | 5 | 0.746 | 0.787 | 6.9 | 10.1 |
| Tài chính | 5 | 0.672 | 0.800 | 6.1 | 11.2 |
| Ẩm thực, đồ uống | 5 | 0.663 | 0.658 | 5.1 | 5.4 |
| Y tế, sức khỏe, thể hình | 5 | 0.594 | 0.623 | 2.9 | 2.7 |
| Nhân sự | 5 | 0.652 | 0.677 | 4.4 | 5.9 |
| Công nghệ thông tin | 5 | 0.582 | 0.640 | 2.4 | 4.5 |
| Lập trình Java | 5 | 0.811 | 0.855 | 10.4 | 13.8 |
| Quản lý | 5 | 0.628 | 0.621 | 3.7 | 4.1 |
| Kỹ sư cơ khí | 5 | 0.657 | 0.676 | 5.0 | 6.1 |
| Kỹ sư an ninh mạng | 5 | 0.649 | 0.767 | 4.6 | 9.6 |
| Quản lý vận hành | 5 | 0.563 | 0.596 | 1.2 | 3.2 |
| Quản lý dự án (PMO) | 5 | 0.581 | 0.578 | 1.8 | 2.6 |
| Quan hệ công chúng | 5 | 0.468 | 0.564 | -0.6 | 2.1 |
| Lập trình Python | 5 | 0.742 | 0.836 | 7.5 | 11.8 |
| Lập trình React | 5 | 0.777 | 0.844 | 8.5 | 11.3 |
| Bán hàng | 5 | 0.658 | 0.578 | 5.4 | 2.7 |
| Lập trình SAP | 5 | 0.642 | 0.695 | 3.9 | 5.8 |
| Lập trình SQL | 5 | 0.736 | 0.780 | 6.8 | 8.9 |
| Kiểm thử phần mềm | 5 | 0.596 | 0.620 | 2.6 | 4.3 |
| Thiết kế web | 5 | 0.718 | 0.822 | 7.4 | 9.9 |

## CV tiếng Việt tự thu (48 CV)

| Chỉ số | Cũ: nguyên văn bản | Mới: chia đoạn 80 từ | Chênh lệch |
|---|---:|---:|---:|
| Điểm TB tin cùng ngành | 36.2 | 47.7 | +11.5 |
| Điểm TB tin khác ngành | 28.7 | 38.6 | +9.9 |
| Khoảng cách | 7.4 | 9.1 | +1.7 |
| AUC | 0.697 | 0.740 | +0.043 |
| P@10 | 30.8% | 40.0% | +9.2 điểm % |
| MRR | 0.520 | 0.633 | +0.113 |

### Nhận xét

- Điểm trung bình thay đổi +10.7 điểm.
- Khoảng cách giữa tin cùng ngành và khác ngành thay đổi +1.7 điểm.
- AUC thay đổi +0.043.
- Cách mới phân biệt tin cùng ngành và khác ngành **tốt hơn**, phần tăng điểm không chỉ là do điểm bị nâng đều.

### Phân bố theo mức hiển thị

Tỉ lệ cặp CV và tin rơi vào từng mức, tính trên điểm ngữ nghĩa (giao diện dùng các mức này cho điểm tổng, gồm 80% điểm ngữ nghĩa). Nếu tin khác ngành cũng dồn lên mức cao thì nên nâng ngưỡng hiển thị.

| Mức điểm ngữ nghĩa | Cùng ngành, cũ | Cùng ngành, mới | Khác ngành, cũ | Khác ngành, mới |
|---|---:|---:|---:|---:|
| Từ 75 | 0.1% | 1.0% | 0.0% | 0.1% |
| 50 đến dưới 75 | 13.9% | 46.4% | 3.9% | 18.7% |
| 30 đến dưới 50 | 54.9% | 40.0% | 40.6% | 56.5% |
| Dưới 30 | 31.1% | 12.6% | 55.4% | 24.7% |

### Điểm tổng (có tính kỹ năng)

Điểm tổng = 80% điểm ngữ nghĩa + 20% điểm kỹ năng, riêng tin không nêu kỹ năng nào thì lấy trọn điểm ngữ nghĩa (27.7% số tin). Đây là điểm giao diện dùng để gắn nhãn.

| Chỉ số | Cũ: nguyên văn bản | Mới: chia đoạn 80 từ | Chênh lệch |
|---|---:|---:|---:|
| Điểm TB tin cùng ngành | 32.8 | 42.7 | +9.9 |
| Điểm TB tin khác ngành | 25.6 | 34.1 | +8.4 |
| Khoảng cách | 7.2 | 8.6 | +1.5 |
| AUC | 0.697 | 0.728 | +0.031 |
| P@10 | 31.0% | 38.3% | +7.3 điểm % |
| MRR | 0.578 | 0.682 | +0.105 |

| Mức điểm tổng | Cùng ngành, cũ | Cùng ngành, mới | Khác ngành, cũ | Khác ngành, mới |
|---|---:|---:|---:|---:|
| Từ 75 | 0.2% | 0.9% | 0.0% | 0.0% |
| 50 đến dưới 75 | 8.6% | 28.0% | 1.6% | 9.0% |
| 30 đến dưới 50 | 49.8% | 51.4% | 31.4% | 53.5% |
| Dưới 30 | 41.4% | 19.7% | 67.0% | 37.5% |

Riêng tin khác ngành không nêu kỹ năng:

| Mức điểm tổng | Cũ | Mới |
|---|---:|---:|
| Từ 75 | 0.0% | 0.1% |
| 50 đến dưới 75 | 4.0% | 16.3% |
| 30 đến dưới 50 | 37.2% | 55.6% |
| Dưới 30 | 58.8% | 28.0% |

#### Ngưỡng tương đương

Ngưỡng mới mà tỉ lệ cặp đạt được bằng tỉ lệ đạt ngưỡng hiện tại với cách cũ. Dùng các ngưỡng này thì số tin được gắn mỗi nhãn giữ như trước khi đổi cách tính.

| Ngưỡng hiện tại | Tỉ lệ cặp đạt, cũ | Tỉ lệ cặp đạt, mới | Ngưỡng mới tương đương |
|---:|---:|---:|---:|
| 75 | 0.0% | 0.1% | 77.6 |
| 50 | 2.3% | 10.7% | 60.3 |
| 30 | 35.2% | 64.0% | 39.2 |

### Theo ngành của CV (điểm ngữ nghĩa)

| Ngành CV | Số CV | AUC cũ | AUC mới | Khoảng cách cũ | Khoảng cách mới |
|---|---:|---:|---:|---:|---:|
| Kế toán | 2 | 0.748 | 0.921 | 7.7 | 18.0 |
| Luật | 2 | 0.700 | 0.715 | 7.4 | 7.0 |
| Nông nghiệp | 2 | 0.662 | 0.748 | 7.2 | 10.6 |
| May mặc, thời trang | 2 | 0.613 | 0.731 | 3.5 | 7.0 |
| Nghệ thuật | 2 | 0.595 | 0.757 | 3.1 | 7.8 |
| Ô tô | 2 | 0.633 | 0.760 | 4.5 | 9.5 |
| Hàng không | 2 | 0.591 | 0.581 | 2.6 | 2.3 |
| Ngân hàng | 2 | 0.657 | 0.877 | 5.6 | 14.3 |
| Dịch vụ thuê ngoài (BPO) | 2 | 0.700 | 0.636 | 7.9 | 5.0 |
| Xây dựng | 2 | 0.791 | 0.825 | 10.2 | 13.3 |
| Tư vấn | 2 | 0.609 | 0.568 | 3.3 | 1.9 |
| Thiết kế | 2 | 0.698 | 0.797 | 7.7 | 10.6 |
| Truyền thông số | 2 | 0.721 | 0.728 | 11.1 | 10.6 |
| Giáo dục | 2 | 0.908 | 0.904 | 23.3 | 20.9 |
| Tài chính | 2 | 0.847 | 0.892 | 11.1 | 14.1 |
| Ẩm thực, đồ uống | 2 | 0.687 | 0.712 | 5.9 | 7.9 |
| Y tế, sức khỏe, thể hình | 4 | 0.751 | 0.793 | 9.5 | 10.0 |
| Nhân sự | 2 | 0.651 | 0.613 | 5.0 | 4.8 |
| Công nghệ thông tin | 2 | 0.685 | 0.735 | 7.3 | 8.4 |
| Kỹ sư cơ khí | 2 | 0.774 | 0.787 | 10.1 | 11.2 |
| Quan hệ công chúng | 2 | 0.584 | 0.649 | 3.1 | 5.2 |
| Bán hàng | 4 | 0.688 | 0.623 | 6.1 | 4.0 |

## Giới hạn

- Văn bản CV trong tập dữ liệu đã được gộp dòng khi chuẩn bị, nên phần trích xuất có thể nhận ít kỹ năng hơn khi đọc CV gốc; điểm kỹ năng ở đây có thể thấp hơn thực tế.
- Số CV mỗi ngành nhỏ, nên chỉ nên dựa vào các con số tổng, không kết luận theo từng ngành.
