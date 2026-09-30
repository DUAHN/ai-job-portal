# So sánh điểm ngữ nghĩa: cách cũ và cách chia đoạn

Tài liệu do `ml/compare_semantic_scoring.py` tạo ra, chỉ gồm số liệu, không có nội dung CV.

- Thời điểm chạy: 2026-09-30 10:46 UTC
- Mô hình embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- Số tin: 260 (phần kiểm thử VietJobs, tối đa 20 tin mỗi nhóm nghề, 13 nhóm)
- Số CV tiếng Anh: tối đa 5 CV mỗi ngành từ tập kiểm thử Kaggle
- Thời gian sinh vector: cũ 8.6 giây, mới 33.4 giây

Tin "cùng ngành" là tin có nhóm nghề chứa ngành của CV (bảng ánh xạ trong `app/job_domains.py`). Chỉ so điểm ngữ nghĩa; điểm kỹ năng không đổi giữa hai cách.

Cách đọc: điểm cao hơn chưa chắc tốt hơn. Cần xem **khoảng cách** và **AUC**: AUC là xác suất một tin cùng ngành được điểm cao hơn một tin khác ngành (0,5 là đoán mò, 1 là luôn đúng). P@10 là tỉ lệ tin cùng ngành trong 10 tin điểm cao nhất, MRR là 1 chia cho vị trí của tin cùng ngành đầu tiên.

## CV tiếng Anh từ Kaggle (119 CV)

| Chỉ số | Cũ: nguyên văn bản | Mới: chia đoạn 80 từ | Chênh lệch |
|---|---:|---:|---:|
| Điểm TB tin cùng ngành | 38.5 | 53.5 | +15.0 |
| Điểm TB tin khác ngành | 33.9 | 48.0 | +14.1 |
| Khoảng cách | 4.6 | 5.5 | +0.9 |
| AUC | 0.616 | 0.639 | +0.023 |
| P@10 | 22.2% | 28.5% | +6.3 điểm % |
| MRR | 0.466 | 0.520 | +0.054 |

### Nhận xét

- Điểm trung bình thay đổi +14.6 điểm.
- Khoảng cách giữa tin cùng ngành và khác ngành thay đổi +0.9 điểm.
- AUC thay đổi +0.023.
- Cách mới phân biệt tin cùng ngành và khác ngành **tốt hơn**, phần tăng điểm không chỉ là do điểm bị nâng đều.

### Phân bố theo mức hiển thị

Tỉ lệ cặp CV và tin rơi vào từng mức, tính trên điểm ngữ nghĩa (giao diện dùng các mức này cho điểm tổng, gồm 60% điểm ngữ nghĩa). Nếu tin khác ngành cũng dồn lên mức cao thì nên nâng ngưỡng hiển thị.

| Mức điểm ngữ nghĩa | Cùng ngành, cũ | Cùng ngành, mới | Khác ngành, cũ | Khác ngành, mới |
|---|---:|---:|---:|---:|
| Từ 75 | 0.0% | 3.2% | 0.0% | 0.5% |
| 50 đến dưới 75 | 19.3% | 59.4% | 8.8% | 44.4% |
| 30 đến dưới 50 | 56.2% | 33.5% | 53.4% | 47.4% |
| Dưới 30 | 24.5% | 4.0% | 37.7% | 7.7% |

### Điểm tổng (có tính kỹ năng)

Điểm tổng = 60% điểm ngữ nghĩa + 40% điểm kỹ năng, riêng tin không nêu kỹ năng nào thì lấy trọn điểm ngữ nghĩa (27.7% số tin). Đây là điểm giao diện dùng để gắn nhãn.

| Chỉ số | Cũ: nguyên văn bản | Mới: chia đoạn 80 từ | Chênh lệch |
|---|---:|---:|---:|
| Điểm TB tin cùng ngành | 37.4 | 48.0 | +10.6 |
| Điểm TB tin khác ngành | 32.6 | 42.6 | +10.0 |
| Khoảng cách | 4.7 | 5.4 | +0.7 |
| AUC | 0.595 | 0.600 | +0.005 |
| P@10 | 16.6% | 18.7% | +2.0 điểm % |
| MRR | 0.395 | 0.442 | +0.047 |

| Mức điểm tổng | Cùng ngành, cũ | Cùng ngành, mới | Khác ngành, cũ | Khác ngành, mới |
|---|---:|---:|---:|---:|
| Từ 75 | 0.7% | 8.2% | 0.3% | 4.0% |
| 50 đến dưới 75 | 22.6% | 36.3% | 15.9% | 28.0% |
| 30 đến dưới 50 | 39.3% | 39.4% | 32.4% | 41.3% |
| Dưới 30 | 37.3% | 16.2% | 51.3% | 26.8% |

Riêng tin khác ngành không nêu kỹ năng:

| Mức điểm tổng | Cũ | Mới |
|---|---:|---:|
| Từ 75 | 0.0% | 0.4% |
| 50 đến dưới 75 | 7.1% | 39.4% |
| 30 đến dưới 50 | 52.7% | 51.3% |
| Dưới 30 | 40.2% | 8.9% |

#### Ngưỡng tương đương

Ngưỡng mới mà tỉ lệ cặp đạt được bằng tỉ lệ đạt ngưỡng hiện tại với cách cũ. Dùng các ngưỡng này thì số tin được gắn mỗi nhãn giữ như trước khi đổi cách tính.

| Ngưỡng hiện tại | Tỉ lệ cặp đạt, cũ | Tỉ lệ cặp đạt, mới | Ngưỡng mới tương đương |
|---:|---:|---:|---:|
| 75 | 0.4% | 4.3% | 83.1 |
| 50 | 16.8% | 33.0% | 61.6 |
| 30 | 49.8% | 74.1% | 40.7 |

### Theo ngành của CV (điểm ngữ nghĩa)

| Ngành CV | Số CV | AUC cũ | AUC mới | Khoảng cách cũ | Khoảng cách mới |
|---|---:|---:|---:|---:|---:|
| Kế toán | 5 | 0.766 | 0.902 | 9.4 | 18.5 |
| Luật | 5 | 0.604 | 0.628 | 3.3 | 4.4 |
| Nông nghiệp | 5 | 0.597 | 0.675 | 3.8 | 5.6 |
| May mặc, thời trang | 5 | 0.383 | 0.461 | -4.5 | -1.7 |
| Nghệ thuật | 5 | 0.508 | 0.487 | 0.1 | -1.4 |
| Ô tô | 5 | 0.477 | 0.519 | -0.8 | 0.3 |
| Hàng không | 5 | 0.498 | 0.410 | 0.0 | -2.7 |
| Ngân hàng | 5 | 0.603 | 0.719 | 3.9 | 9.0 |
| Dịch vụ thuê ngoài (BPO) | 4 | 0.554 | 0.524 | 2.0 | 0.8 |
| Phát triển kinh doanh | 5 | 0.589 | 0.578 | 3.7 | 3.2 |
| Đầu bếp, ẩm thực | 5 | 0.658 | 0.661 | 5.5 | 6.6 |
| Xây dựng | 5 | 0.594 | 0.697 | 3.6 | 7.1 |
| Tư vấn | 5 | 0.616 | 0.584 | 4.2 | 2.9 |
| Thiết kế | 5 | 0.770 | 0.645 | 11.3 | 5.4 |
| Truyền thông số | 5 | 0.623 | 0.664 | 5.3 | 6.6 |
| Kỹ thuật | 5 | 0.551 | 0.609 | 2.6 | 4.6 |
| Tài chính | 5 | 0.791 | 0.834 | 12.0 | 14.7 |
| Thể hình, thể thao | 5 | 0.542 | 0.560 | 1.7 | 2.1 |
| Y tế, chăm sóc sức khỏe | 5 | 0.636 | 0.660 | 4.7 | 5.7 |
| Nhân sự | 5 | 0.691 | 0.658 | 6.7 | 6.4 |
| Công nghệ thông tin | 5 | 0.605 | 0.702 | 3.9 | 8.0 |
| Quan hệ công chúng | 5 | 0.581 | 0.730 | 3.6 | 8.9 |
| Bán hàng | 5 | 0.672 | 0.641 | 6.8 | 5.4 |
| Giáo dục | 5 | 0.866 | 0.755 | 17.8 | 10.9 |

## CV tiếng Việt tự thu (48 CV)

| Chỉ số | Cũ: nguyên văn bản | Mới: chia đoạn 80 từ | Chênh lệch |
|---|---:|---:|---:|
| Điểm TB tin cùng ngành | 36.3 | 47.8 | +11.5 |
| Điểm TB tin khác ngành | 28.8 | 38.7 | +9.9 |
| Khoảng cách | 7.5 | 9.1 | +1.6 |
| AUC | 0.699 | 0.738 | +0.039 |
| P@10 | 31.0% | 39.6% | +8.5 điểm % |
| MRR | 0.540 | 0.629 | +0.090 |

### Nhận xét

- Điểm trung bình thay đổi +10.7 điểm.
- Khoảng cách giữa tin cùng ngành và khác ngành thay đổi +1.6 điểm.
- AUC thay đổi +0.039.
- Cách mới phân biệt tin cùng ngành và khác ngành **tốt hơn**, phần tăng điểm không chỉ là do điểm bị nâng đều.

### Phân bố theo mức hiển thị

Tỉ lệ cặp CV và tin rơi vào từng mức, tính trên điểm ngữ nghĩa (giao diện dùng các mức này cho điểm tổng, gồm 60% điểm ngữ nghĩa). Nếu tin khác ngành cũng dồn lên mức cao thì nên nâng ngưỡng hiển thị.

| Mức điểm ngữ nghĩa | Cùng ngành, cũ | Cùng ngành, mới | Khác ngành, cũ | Khác ngành, mới |
|---|---:|---:|---:|---:|
| Từ 75 | 0.1% | 1.1% | 0.0% | 0.1% |
| 50 đến dưới 75 | 14.5% | 47.7% | 3.9% | 18.7% |
| 30 đến dưới 50 | 54.9% | 38.3% | 40.7% | 56.6% |
| Dưới 30 | 30.5% | 13.0% | 55.4% | 24.7% |

### Điểm tổng (có tính kỹ năng)

Điểm tổng = 60% điểm ngữ nghĩa + 40% điểm kỹ năng, riêng tin không nêu kỹ năng nào thì lấy trọn điểm ngữ nghĩa (27.7% số tin). Đây là điểm giao diện dùng để gắn nhãn.

| Chỉ số | Cũ: nguyên văn bản | Mới: chia đoạn 80 từ | Chênh lệch |
|---|---:|---:|---:|
| Điểm TB tin cùng ngành | 29.4 | 37.6 | +8.2 |
| Điểm TB tin khác ngành | 22.5 | 29.5 | +7.0 |
| Khoảng cách | 6.9 | 8.1 | +1.2 |
| AUC | 0.669 | 0.681 | +0.012 |
| P@10 | 25.6% | 29.8% | +4.2 điểm % |
| MRR | 0.513 | 0.626 | +0.112 |

| Mức điểm tổng | Cùng ngành, cũ | Cùng ngành, mới | Khác ngành, cũ | Khác ngành, mới |
|---|---:|---:|---:|---:|
| Từ 75 | 0.3% | 1.9% | 0.0% | 0.1% |
| 50 đến dưới 75 | 10.5% | 20.2% | 3.6% | 8.0% |
| 30 đến dưới 50 | 30.4% | 43.7% | 17.6% | 33.1% |
| Dưới 30 | 58.8% | 34.2% | 78.9% | 58.7% |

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
| 75 | 0.0% | 0.3% | 82.8 |
| 50 | 4.2% | 9.3% | 59.0 |
| 30 | 22.8% | 43.3% | 38.4 |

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
| Phát triển kinh doanh | 2 | 0.655 | 0.596 | 4.5 | 2.6 |
| Đầu bếp, ẩm thực | 2 | 0.687 | 0.712 | 5.9 | 7.9 |
| Xây dựng | 2 | 0.791 | 0.825 | 10.2 | 13.3 |
| Tư vấn | 2 | 0.609 | 0.568 | 3.3 | 1.9 |
| Thiết kế | 2 | 0.698 | 0.797 | 7.7 | 10.6 |
| Truyền thông số | 2 | 0.721 | 0.728 | 11.1 | 10.6 |
| Kỹ thuật | 2 | 0.774 | 0.787 | 10.1 | 11.2 |
| Tài chính | 2 | 0.847 | 0.892 | 11.1 | 14.1 |
| Thể hình, thể thao | 2 | 0.480 | 0.456 | -0.9 | -1.0 |
| Y tế, chăm sóc sức khỏe | 2 | 0.890 | 0.913 | 16.3 | 15.6 |
| Nhân sự | 2 | 0.651 | 0.613 | 5.0 | 4.8 |
| Công nghệ thông tin | 2 | 0.685 | 0.735 | 7.3 | 8.4 |
| Quan hệ công chúng | 2 | 0.751 | 0.815 | 8.6 | 10.8 |
| Bán hàng | 2 | 0.721 | 0.649 | 7.7 | 5.3 |
| Giáo dục | 2 | 0.908 | 0.904 | 23.3 | 20.9 |

## Giới hạn

- Văn bản CV trong tập dữ liệu đã được gộp dòng khi chuẩn bị, nên phần trích xuất có thể nhận ít kỹ năng hơn khi đọc CV gốc; điểm kỹ năng ở đây có thể thấp hơn thực tế.
- Số CV mỗi ngành nhỏ, nên chỉ nên dựa vào các con số tổng, không kết luận theo từng ngành.
